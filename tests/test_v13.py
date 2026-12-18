import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pcb_engineering import analyze_routes
from engineering_tools import calculate
from kicad_cli import run_native_drc, find_kicad_cli


class PCBTraceEngineeringTests(unittest.TestCase):
    def test_trace_resistance_drop_and_capacity(self):
        design = {"track_width_mm": 0.7, "routes": [
            {"net": "N1", "layer": 0, "width_mm": 0.7, "points": [[0, 0], [100, 0]]}
        ]}
        report = analyze_routes(design, {"N1": 0.25}, 1, 25, 10, {"N1": 9})
        row = report["nets"][0]
        self.assertAlmostEqual(row["length_mm"], 100.0)
        self.assertGreater(row["resistance_ohm"], 0)
        self.assertGreater(row["voltage_drop_V"], 0)
        self.assertGreater(row["ampacity_at_limit_A"], 0.25)
        self.assertTrue(report["passed"])

    def test_overlapping_autorouter_branches_are_not_double_counted(self):
        design = {"track_width_mm": 0.5, "routes": [
            {"net": "N1", "layer": 0, "width_mm": 0.5, "points": [[0, 0], [50, 0]]},
            {"net": "N1", "layer": 0, "width_mm": 0.5, "points": [[25, 0], [75, 0]]},
        ]}
        report = analyze_routes(design, {"N1": 0.1})
        self.assertAlmostEqual(report["nets"][0]["length_mm"], 75.0)

    def test_high_current_blocks_trace(self):
        design = {"track_width_mm": 0.25, "routes": [
            {"net": "N_PWR", "layer": 0, "width_mm": 0.25, "points": [[0, 0], [100, 0]]}
        ]}
        report = analyze_routes(design, {"N_PWR": 5.0}, 1, 25, 10)
        self.assertFalse(report["passed"])
        self.assertIn("trace_overcurrent", [x["code"] for x in report["issues"]])

    def test_blank_current_is_not_assumed_zero(self):
        design = {"routes": [{"net": "N1", "layer": 0, "width_mm": 0.5, "points": [[0, 0], [20, 0]]}]}
        report = analyze_routes(design, {})
        self.assertIsNone(report["nets"][0]["current_A"])
        self.assertIn("current_unassigned", [x["code"] for x in report["issues"]])

    def test_no_routes_is_blocking(self):
        report = analyze_routes({"routes": []})
        self.assertFalse(report["passed"])
        self.assertIn("no_routed_tracks", [x["code"] for x in report["issues"]])

    def test_invalid_copper_weight_rejected(self):
        with self.assertRaises(ValueError):
            analyze_routes({"routes": []}, copper_oz=8)


class ComponentThermalTests(unittest.TestCase):
    def test_component_temperature_estimate(self):
        r = calculate({"mode": "thermal", "voltage_V": 0.7, "current_A": 0.05,
                       "theta_JA_C_per_W": 200, "ambient_C": 25,
                       "max_junction_C": 150, "rated_power_W": 0.5})
        self.assertAlmostEqual(r["dissipated_power_W"], 0.035)
        self.assertAlmostEqual(r["estimated_junction_C"], 32.0)
        self.assertTrue(r["passed"])

    def test_component_overtemperature_blocks(self):
        r = calculate({"mode": "thermal", "voltage_V": 10, "current_A": 0.2,
                       "theta_JA_C_per_W": 80, "ambient_C": 35,
                       "max_junction_C": 125, "rated_power_W": 3})
        self.assertFalse(r["passed"])
        self.assertIn("junction_overtemperature", [x["code"] for x in r["issues"]])

    def test_thermal_requires_ambient_below_junction_limit(self):
        with self.assertRaises(ValueError):
            calculate({"mode": "thermal", "voltage_V": 1, "current_A": 0.1,
                       "theta_JA_C_per_W": 100, "ambient_C": 150,
                       "max_junction_C": 150, "rated_power_W": 1})


@unittest.skipIf(os.name == "nt", "shell-script fake CLI is used by this test")
class NativeKiCadCliTests(unittest.TestCase):
    def _fake_cli(self, folder, exit_code, report):
        script = pathlib.Path(folder) / "fake-kicad-cli"
        payload = json.dumps(report)
        script.write_text("#!/bin/sh\nOUT=''\nwhile [ $# -gt 0 ]; do\n if [ \"$1\" = '--output' ]; then shift; OUT=\"$1\"; fi\n shift\ndone\nprintf '%s' '" + payload.replace("'", "'\\''") + "' > \"$OUT\"\nexit " + str(exit_code) + "\n", encoding="utf-8")
        script.chmod(0o755)
        return str(script)

    def test_native_drc_clean_report(self):
        with tempfile.TemporaryDirectory() as td:
            exe = self._fake_cli(td, 0, {"violations": [], "unconnected_items": []})
            result = run_native_drc("(kicad_pcb)", "(version 1)", executable=exe)
            self.assertTrue(result["available"])
            self.assertTrue(result["executed"])
            self.assertTrue(result["passed"])
            self.assertEqual(result["violation_count"], 0)

    def test_native_drc_violation_report(self):
        with tempfile.TemporaryDirectory() as td:
            exe = self._fake_cli(td, 5, {"violations": [{"type": "clearance"}], "unconnected_items": []})
            result = run_native_drc("(kicad_pcb)", executable=exe)
            self.assertTrue(result["executed"])
            self.assertFalse(result["passed"])
            self.assertEqual(result["violation_count"], 1)

    def test_missing_native_cli_is_explicit(self):
        result = run_native_drc("(kicad_pcb)", executable="/not/a/real/kicad-cli")
        self.assertFalse(result["available"])
        self.assertFalse(result["executed"])


if __name__ == "__main__":
    unittest.main()
