import copy, json, pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))

from engine import sample, PARTS
from transient import mosfet_switch_demo, transient, transient_netlist, _mosfet_model
from detector_modes import sample_pi, sample_vlf, pi_simulate, vlf_simulate
from engineering_tools import calculate
from breadboard import auto_layout, check_layout
from design_advisor import suggestions
from spice_runner import status, run_ngspice

class DetectorModeTests(unittest.TestCase):
    def test_pi_near_far(self):
        near=pi_simulate({**sample_pi(),"distance_cm":2})
        far=pi_simulate({**sample_pi(),"distance_cm":15})
        self.assertTrue(near["detected"])
        self.assertFalse(far["detected"])
        self.assertGreater(near["peak_signal_mV"],far["peak_signal_mV"])
    def test_pi_plastic(self):
        r=pi_simulate({**sample_pi(),"material":"plastic","distance_cm":.2})
        self.assertFalse(r["detected"])
        self.assertEqual(r["peak_signal_mV"],0)
    def test_pi_step_convergence(self):
        a=pi_simulate({**sample_pi(),"step_us":.5})
        b=pi_simulate({**sample_pi(),"step_us":.25})
        self.assertEqual(a["detected"],b["detected"])
        self.assertAlmostEqual(a["peak_signal_mV"],b["peak_signal_mV"],delta=2.0)
    def test_vlf_near_far(self):
        near=vlf_simulate({**sample_vlf(),"distance_cm":2})
        far=vlf_simulate({**sample_vlf(),"distance_cm":15})
        self.assertTrue(near["detected"])
        self.assertFalse(far["detected"])
        self.assertGreater(abs(near["phase_shift_deg"]),abs(far["phase_shift_deg"]))
    def test_vlf_plastic(self):
        r=vlf_simulate({**sample_vlf(),"material":"plastic","distance_cm":.2})
        self.assertFalse(r["detected"])
        self.assertAlmostEqual(r["phase_shift_deg"],0,places=8)

class EngineeringTests(unittest.TestCase):
    def test_ohm(self):
        r=calculate({"mode":"ohm","voltage_V":9,"resistance_ohm":1000})
        self.assertAlmostEqual(r["current_mA"],9)
    def test_led_resistor(self):
        r=calculate({"mode":"led","supply_V":9,"led_Vf":1.9,"current_mA":10})
        self.assertAlmostEqual(r["resistance_ohm"],710)
        self.assertEqual(r["nearest_e24_ohm"],680)
    def test_lc(self):
        r=calculate({"mode":"lc","inductance_uH":100,"capacitance_nF":3.3})
        self.assertTrue(270000<r["frequency_Hz"]<280000)
    def test_rc(self):
        r=calculate({"mode":"rc","resistance_ohm":10000,"capacitance_uF":47})
        self.assertAlmostEqual(r["tau_ms"],470)
    def test_flat_coil(self):
        r=calculate({"mode":"coil","geometry":"flat","turns":120,"inner_diameter_cm":1.5,"outer_diameter_cm":12,"wire_diameter_mm":.3,"capacitance_nF":3.3})
        self.assertGreater(r["inductance_uH"],0)
        self.assertGreater(r["wire_length_m"],0)
        self.assertGreater(r["resonance_Hz"],0)
    def test_solenoid_coil(self):
        r=calculate({"mode":"coil","geometry":"solenoid","turns":120,"diameter_cm":1.0,"length_cm":3.0,"wire_diameter_mm":.3})
        self.assertGreater(r["inductance_uH"],0)
        self.assertGreater(r["copper_resistance_ohm"],0)

class MosfetTests(unittest.TestCase):
    def test_library_metadata(self):
        self.assertTrue(PARTS["mosfet"]["supported"])
        self.assertIn("transient",PARTS["mosfet"]["modes"])
    def test_switching_demo(self):
        p=mosfet_switch_demo()
        r=transient(p)
        self.assertEqual(r["mode"],"transient")
        self.assertEqual(r["devices"]["Q1"]["region"],"کلیدزنی")
        self.assertGreater(r["devices"]["Q1"]["vGS_max"],4.5)
        self.assertGreater(r["stats"]["RLOAD"]["current_mA"],1)
    def test_spice_mosfet_export(self):
        deck=transient_netlist(mosfet_switch_demo())
        self.assertIn(".model MM4 NMOS",deck)
        self.assertIn("M4",deck)
    def test_pmos_polarity(self):
        currents,_,region=_mosfet_model("pmosfet",30.0,0.0,0.0,5.0,2.5)
        self.assertLess(currents[0],0.0)
        self.assertEqual(region,"saturation")
    def test_open_gate_advice(self):
        p=mosfet_switch_demo()
        p["wires"]=[w for w in p["wires"] if not (w["a"]=="VP1" and w["b"]=="Q1" and w["pb"]==0)]
        a=suggestions(p)
        self.assertTrue(any(x["code"]=="mosfet_gate_open" for x in a["suggestions"]))

class BreadboardTests(unittest.TestCase):
    def test_auto_layout(self):
        p=sample();p["breadboard"]=auto_layout(p)
        r=check_layout(p)
        self.assertIn("issues",r)
        self.assertTrue(r["ok"])
    def test_accidental_strip_short(self):
        p={"parts":[
            {"id":"R1","type":"resistor"},{"id":"R2","type":"resistor"}],
            "wires":[],"breadboard":{"R1":{"col":7,"row":5},"R2":{"col":9,"row":5}}}
        r=check_layout(p)
        self.assertTrue(any(x["code"]=="strip_short" for x in r["issues"]))
    def test_out_of_bounds(self):
        p={"parts":[{"id":"R1","type":"resistor"}],"wires":[],"breadboard":{"R1":{"col":0,"row":0}}}
        r=check_layout(p)
        self.assertFalse(r["ok"])

class SpiceBridgeTests(unittest.TestCase):
    def test_status_shape(self):
        s=status()
        self.assertIn("available",s)
        self.assertIn("message",s)
    def test_empty_netlist_rejected(self):
        with self.assertRaises(ValueError):
            run_ngspice("")

if __name__=="__main__":
    unittest.main()
