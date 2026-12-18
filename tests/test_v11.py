import io, json, os, sys, unittest, zipfile
ROOT=os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:sys.path.insert(0,ROOT)
import engine
from package_library import package_config, audit_package
from package_audit import audit_project
from datasheet_library import DATASHEETS, datasheets_by_type, catalog
from kicad_export import preflight_drc, render_kicad_board, render_kicad_dru, export_kicad_bundle

class V11DatasheetTests(unittest.TestCase):
    def test_expanded_catalog_has_persian_metadata(self):
        self.assertEqual(len(engine.PARTS),60)
        for key in ("diode4007","lm358n","lm393p","regulator7805"):
            self.assertIn(key,engine.PARTS)
            self.assertTrue(engine.PARTS[key]["name_fa"])
            self.assertEqual(len(engine.PARTS[key]["pins"]),len(engine.PARTS[key]["pins_fa"]))

    def test_eight_official_datasheet_records(self):
        self.assertEqual(len(DATASHEETS),8)
        for row in DATASHEETS.values():
            self.assertTrue(row["datasheet_url"].startswith("https://"))
            self.assertTrue(row["manufacturer"])
            self.assertTrue(row["mpn"])

    def test_manufacturer_catalog_links_cover_component_families(self):
        portals=catalog()["manufacturer_catalogs_by_type"]
        self.assertEqual(len(portals),51)
        for row in portals.values():
            self.assertTrue(row["url"].startswith("https://"))
            self.assertTrue(row["manufacturer"])

    def test_exact_package_mappings(self):
        project={"name":"pinmap","parts":[
            {"id":"D1","type":"diode4007","value":1.1,"x":1,"y":1,"px":0,"pz":0,"package_id":"1N4007_VISHAY_DO41"},
            {"id":"U1","type":"lm358n","value":1,"x":2,"y":1,"px":0,"pz":0,"package_id":"LM358N_TI_PDIP8"},
            {"id":"U2","type":"lm393p","value":1,"x":3,"y":1,"px":0,"pz":0,"package_id":"LM393P_TI_PDIP8"},
            {"id":"U3","type":"regulator7805","value":5,"x":4,"y":1,"px":0,"pz":0,"package_id":"LM7805_TI_TO220"}],
            "wires":[],"target":{"material":"copper","diameter":3,"distance":2,"offset":0,"tilt":0},"frequency":10000}
        result=audit_project(project)
        self.assertEqual(result["verified_profiles"],4)
        d1=next(x for x in result["parts"] if x["ref"]=="D1")
        self.assertEqual(d1["pin_rows"][0]["logical_index"],1) # physical cathode -> logical K
        u3=next(x for x in result["parts"] if x["ref"]=="U3")
        self.assertEqual(u3["auxiliary_contacts"][0]["logical_index"],1) # tab -> ground

    def test_nonmodeled_ic_is_not_simulated_as_an_ideal_block(self):
        p={"parts":[{"id":"U1","type":"lm358n","value":1,"x":1,"y":1,"px":0,"pz":0}],
           "wires":[],"target":{"material":"copper","diameter":3,"distance":2,"offset":0,"tilt":0},"frequency":10000}
        with self.assertRaises(ValueError):engine.normalized(p)

    def test_ti_dip8_package_dimensions_match_document(self):
        cfg=package_config()
        lm358=cfg["lm358n"]["options"][0]
        lm393=cfg["lm393p"]["options"][0]
        self.assertAlmostEqual(lm358["body_w"],9.81,places=2)
        self.assertAlmostEqual(lm358["body_h"],6.35,places=2)
        self.assertAlmostEqual(lm393["body_w"],9.81,places=2)
        self.assertAlmostEqual(lm393["body_h"],6.35,places=2)

    def test_irlz44n_tab_maps_to_drain(self):
        p={"name":"IRLZ44N tab audit","parts":[
            {"id":"Q1","type":"mosfet","value":1,"x":1,"y":1,"px":0,"pz":0,"package_id":"IRLZ44N_INFINEON_TO220AB"}],
           "wires":[],"target":{"material":"copper","diameter":3,"distance":2,"offset":0,"tilt":0},"frequency":10000}
        report=audit_project(p)
        q=report["parts"][0]
        self.assertTrue(q["tab_verified"])
        self.assertEqual(q["auxiliary_contacts"][0]["logical_index"],1)
        self.assertEqual(report["unverified_profiles"],0)

    def test_lm393_open_collector_outputs_warn_without_resistor(self):
        p={"name":"LM393 pull-up check","parts":[
            {"id":"U1","type":"lm393p","value":1,"x":1,"y":1,"px":0,"pz":0,"package_id":"LM393P_TI_PDIP8"},
            {"id":"LED1","type":"led","value":1.9,"x":2,"y":1,"px":0,"pz":0}],
           "wires":[{"a":"U1","pa":0,"b":"LED1","pb":0}],
           "target":{"material":"copper","diameter":3,"distance":2,"offset":0,"tilt":0},"frequency":10000}
        report=audit_project(p)
        codes=[x["code"] for x in report["issues"]]
        self.assertIn("lm393_pullup_check",codes)

class V11KicadTests(unittest.TestCase):
    def setUp(self):
        self.project={"name":"KiCad handoff test","parts":[
            {"id":"BAT1","type":"battery","label":"BAT1","value":9,"x":100,"y":100,"px":-2,"pz":0,"angle":0,"package_id":"TERMINAL_2PIN_P508"},
            {"id":"R1","type":"resistor","label":"R1","value":470,"x":300,"y":100,"px":0,"pz":0,"angle":0,"package_id":"AXIAL_GENERIC_P762"},
            {"id":"LED1","type":"led","label":"LED1","value":1.9,"x":500,"y":100,"px":2,"pz":0,"angle":0,"package_id":"LED_5MM_GENERIC_P254"}],
            "wires":[{"a":"BAT1","pa":0,"b":"R1","pb":0},{"a":"R1","pa":1,"b":"LED1","pb":0},{"a":"LED1","pa":1,"b":"BAT1","pb":1}],
            "frequency":10000,"target":{"material":"copper","diameter":3,"distance":2,"offset":0,"tilt":0}}
        import pcb_design
        self.design=pcb_design.design(self.project,{"width_mm":100,"height_mm":80,"track_width_mm":0.5,"clearance_mm":0.3})

    def test_drc_blocks_generic_footprints_for_fabrication(self):
        d=preflight_drc(self.design,self.project)
        self.assertFalse(d["fabrication_release_eligible"])
        self.assertIn("unverified_footprints",[x["code"] for x in d["issues"]])

    def test_drc_detects_track_width_violation(self):
        design=json.loads(json.dumps(self.design))
        design["routes"][0]["width_mm"]=0.1
        d=preflight_drc(design,self.project)
        self.assertIn("track_width",[x["code"] for x in d["issues"]])

    def test_kicad_board_sexpression_is_balanced(self):
        board=render_kicad_board(self.design,self.project)
        self.assertTrue(board.startswith("(kicad_pcb"))
        self.assertEqual(board.count("("),board.count(")"))
        self.assertIn('(layer "Edge.Cuts")',board)
        self.assertIn('(pad "1" thru_hole',board)
        self.assertIn('(net 0 "")',board)

    def test_kicad_rules_include_fab_constraints(self):
        rules=render_kicad_dru()
        for token in ("track_width","clearance","annular_width","hole_clearance","hole_to_hole","edge_clearance","Track-to-pad","A.Type == 'Pad'","B.Type == 'Track'"):
            self.assertIn(token,rules)

    def test_handoff_bundle_contains_native_board_and_drc(self):
        drc=preflight_drc(self.design,self.project)
        blob=export_kicad_bundle(self.design,self.project,drc)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names=z.namelist()
            self.assertIn("Behzad_Metal_Lab.kicad_pcb",names)
            self.assertIn("Behzad_Metal_Lab.kicad_dru",names)
            self.assertIn("DRC_PRECHECK_FA.json",names)
            self.assertIn("README_KICAD_FA.txt",names)

    def test_reference_detector_kicad_example_is_included(self):
        path=os.path.join(ROOT,"examples","16-Reference-Detector-KiCad-Draft","Reference_Detector.kicad_pcb")
        self.assertTrue(os.path.exists(path))
        board=__import__("pathlib").Path(path).read_text(encoding="utf-8")
        self.assertTrue(board.startswith("(kicad_pcb"))
        self.assertEqual(board.count("("),board.count(")"))

if __name__=="__main__":unittest.main()
