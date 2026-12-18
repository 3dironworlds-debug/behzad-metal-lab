import sys, pathlib, io, zipfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from engine import PARTS, sample
from transient import reference_detector
from package_library import package_config, package_for
from package_audit import audit_project
from pcb_design import design, export_bundle
from detector_study import study

class DatasheetPackageTests(unittest.TestCase):
    def test_bc547b_physical_pin_mapping(self):
        p = reference_detector()
        report = audit_project(p)
        t1 = next(x for x in report['parts'] if x['ref'] == 'T1')
        rows = t1['pin_rows']
        self.assertEqual([(x['physical_pin'], x['physical_name_fa'], x['logical_index']) for x in rows],
                         [(1, 'کلکتور', 1), (2, 'بیس', 0), (3, 'امیتر', 2)])
        self.assertTrue(t1['verified'] and t1['pinout_verified'])

    def test_1n4148_package_geometry(self):
        profile = package_for({'id':'D1','type':'diode','package_id':'1N4148_VISHAY_DO35'})
        self.assertEqual(profile['package_name'], 'DO-35 / DO-204AH')
        self.assertAlmostEqual(profile['body_w'], 3.4)
        self.assertAlmostEqual(profile['body_h'], 1.75)
        self.assertEqual(profile['cathode_band_logical_pin'], 1)
        self.assertEqual(profile['physical_to_logical'], [1,0])
        self.assertEqual(profile['pin_number_kind'], 'footprint_terminal')
        audit = audit_project({'parts':[{'id':'D1','type':'diode','package_id':'1N4148_VISHAY_DO35'}], 'wires':[]})
        self.assertEqual([x['logical_index'] for x in audit['parts'][0]['pin_rows']], [1,0])

    def test_ne555_dip8_pin_map(self):
        project = {'parts':[{'id':'U1','type':'timer555'}], 'wires':[]}
        r = audit_project(project)
        u = r['parts'][0]
        self.assertTrue(u['pinout_verified'])
        self.assertEqual([x['logical_index'] for x in u['pin_rows']], list(range(8)))

    def test_irlz44n_tab_is_physical_drain_contact(self):
        project = {'parts':[{'id':'Q1','type':'mosfet','package_id':'IRLZ44N_INFINEON_TO220AB'}], 'wires':[]}
        r = audit_project(project)
        q = r['parts'][0]
        self.assertEqual(q['auxiliary_contacts'], [{'physical_pin':4,'physical_name_fa':'زبانه فلزی / درین','logical_index':1,'logical_name_fa':'درین (D)'}])

    def test_unverified_generic_package_is_warning_not_verified(self):
        project = {'parts':[{'id':'QP1','type':'pnp'}], 'wires':[]}
        r = audit_project(project)
        self.assertFalse(r['parts'][0]['pinout_verified'])
        self.assertTrue(any(x['code']=='package_pinout_unverified' for x in r['issues']))

    def test_incompatible_package_is_rejected(self):
        project = {'parts':[{'id':'Q1','type':'bjt','package_id':'NE555P_TI_PDIP8'}], 'wires':[]}
        with self.assertRaises(ValueError): audit_project(project)

    def test_pcb_pad_net_uses_logical_mapping(self):
        project = reference_detector()
        d = design(project, {'width_mm':180,'height_mm':140})
        t1pads = sorted([x for x in d['pads'] if x['ref']=='T1'], key=lambda x:x['physical_pin'])
        self.assertEqual([x['pin'] for x in t1pads], [1,0,2])
        self.assertEqual([x['pin_name'] for x in t1pads], ['کلکتور (C)','بیس (B)','امیتر (E)'])

    def test_pcb_bundle_exports_pin_map_fa(self):
        project = reference_detector()
        d = design(project, {'width_mm':180,'height_mm':140})
        z = zipfile.ZipFile(io.BytesIO(export_bundle(d, project)))
        self.assertIn('PINMAP_FA.csv', z.namelist())
        text = z.read('PINMAP_FA.csv').decode('utf-8-sig')
        self.assertIn('شماره پایه/ترمینال فیزیکی', text)
        self.assertIn('کلکتور', text)
        self.assertIn('بیس', text)

    def test_all_known_profiles_have_valid_geometry(self):
        cfg = package_config()
        self.assertIn('bjt', cfg)
        self.assertIn('timer555', cfg)
        for typ, data in cfg.items():
            for opt in data['options']:
                self.assertGreater(opt['body_w'], 0)
                self.assertGreater(opt['body_h'], 0)
                self.assertGreater(opt['body_height_mm'], 0)

class ReferenceDetectorStudyTests(unittest.TestCase):
    def run_study(self, distance, **extra):
        return study({'material':'copper','diameter_cm':3,'distance_cm':distance,'thickness_mm':.5,
                      'step_us':.5,'duration_ms':.6,'frequency_threshold_Hz':250, **extra})

    def test_near_target_activates_reference_detector_output(self):
        r = self.run_study(.2)
        self.assertTrue(r['model_signal_above_threshold'])
        self.assertTrue(r['actual_led_on'])
        self.assertGreater(r['target']['target_equivalent']['k'], .5)

    def test_far_target_does_not_activate_reference_detector(self):
        r = self.run_study(15)
        self.assertFalse(r['model_signal_above_threshold'])
        self.assertFalse(r['actual_led_on'])
        self.assertFalse(r['actual_buzzer_on'])

    def test_frequency_signature_and_real_led_are_reported_separately(self):
        r = self.run_study(2)
        self.assertTrue(r['model_signal_above_threshold'])
        self.assertFalse(r['actual_led_on'])
        self.assertTrue(any('خروجی LED' in x for x in r['warnings']))

    def test_target_thickness_changes_equivalent_ring(self):
        thin = self.run_study(.5, thickness_mm=.1)
        thick = self.run_study(.5, thickness_mm=1.5)
        self.assertNotEqual(thin['target']['target_equivalent']['R_ohm'], thick['target']['target_equivalent']['R_ohm'])

    def test_iron_material_supported(self):
        r = study({'material':'iron','diameter_cm':3,'distance_cm':2,'thickness_mm':.5,'step_us':.5,'duration_ms':.6})
        self.assertIsNotNone(r['target']['target_equivalent'])
        self.assertTrue(any('آهن و فولاد' in x for x in r['warnings']))

if __name__ == '__main__': unittest.main()
