import sys, pathlib, unittest, zipfile, io
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from engine import sample
from transient import reference_detector
from coil_physics import coil_design, mutual_inductance_coaxial, vlf_multi, pi_advanced
from pcb_design import design, export_bundle

class CoilPhysicsTests(unittest.TestCase):
    def test_flat_coil_physics(self):
        r=coil_design(dict(geometry='flat',turns=120,inner_diameter_cm=1.5,outer_diameter_cm=12,
                           wire_diameter_mm=.3,frequency_Hz=20000,current_A=.1,capacitance_nF=3.3))
        self.assertGreater(r['inductance_uH'],0)
        self.assertGreater(r['resistance_dc_ohm'],0)
        self.assertGreater(r['quality_factor_Q'],0)
        self.assertAlmostEqual(r['footprint_diameter_cm'],12,places=4)
        self.assertGreater(r['resonance_Hz'],0)

    def test_solenoid_coil_physics(self):
        r=coil_design(dict(geometry='solenoid',turns=120,diameter_cm=1,length_cm=3,wire_diameter_mm=.3))
        self.assertGreater(r['inductance_uH'],0)
        self.assertGreater(r['wire_length_m'],0)
        self.assertGreater(r['field_center_mT'],0)

    def test_wire_pack_warning(self):
        r=coil_design(dict(geometry='flat',turns=500,inner_diameter_cm=1,outer_diameter_cm=2,wire_diameter_mm=.5))
        self.assertTrue(any('سازگار نیست' in x for x in r['warnings']))

    def test_mutual_inductance_positive_and_reciprocal(self):
        a=mutual_inductance_coaxial(.075,.012,.02,30,1)
        b=mutual_inductance_coaxial(.012,.075,.02,1,30)
        self.assertGreater(a,0)
        self.assertAlmostEqual(a,b,places=12)

class VLFMultiTests(unittest.TestCase):
    def run_material(self, material):
        return vlf_multi(dict(material=material,frequencies_Hz=[5000,10000,20000,40000,80000],
                              coil_L_uH=250,coil_R_ohm=2.2,coil_radius_cm=7.5,coil_turns=30,
                              diameter_cm=3,thickness_mm=.5,distance_cm=2))

    def test_ferrous_class(self):
        self.assertEqual(self.run_material('steel')['classification_code'],'ferrous')
        self.assertEqual(self.run_material('iron')['classification_code'],'ferrous')

    def test_nonferrous_class(self):
        self.assertEqual(self.run_material('copper')['classification_code'],'nonferrous')
        self.assertEqual(self.run_material('aluminum')['classification_code'],'nonferrous')

    def test_plastic_class(self):
        r=self.run_material('plastic')
        self.assertEqual(r['classification_code'],'nonconductive')
        self.assertTrue(all(abs(x)<1e-10 for x in r['phase_vector_deg']))

    def test_invalid_frequency_count(self):
        with self.assertRaises(ValueError): vlf_multi({'frequencies_Hz':[1000]})

class PIAdvancedTests(unittest.TestCase):
    def test_near_far(self):
        near=pi_advanced(dict(distance_cm=2,threshold_mV=.8))
        far=pi_advanced(dict(distance_cm=15,threshold_mV=.8))
        self.assertTrue(near['detected'])
        self.assertFalse(far['detected'])
        self.assertGreater(near['target_component_rms_mV'],far['target_component_rms_mV'])

    def test_plastic_no_detection(self):
        r=pi_advanced(dict(material='plastic',distance_cm=.2))
        self.assertFalse(r['detected'])
        self.assertEqual(r['target_peak_A'],0)

    def test_noise_averaging(self):
        a=pi_advanced(dict(noise_rms_mV=4,averages=1))
        b=pi_advanced(dict(noise_rms_mV=4,averages=16))
        self.assertGreater(a['noise_effective_mV'],b['noise_effective_mV'])

    def test_step_convergence(self):
        a=pi_advanced(dict(step_us=.5))
        b=pi_advanced(dict(step_us=.25))
        self.assertEqual(a['detected'],b['detected'])
        self.assertAlmostEqual(a['peak_induced_mV'],b['peak_induced_mV'],delta=.1)

class PCBTests(unittest.TestCase):
    def test_reference_layout_routes(self):
        p=sample();d=design(p,{'width_mm':160,'height_mm':120})
        self.assertEqual(len(d['placements']),len(p['parts']))
        self.assertEqual(len(d['unrouted_nets']),0)
        self.assertGreater(len(d['routes']),0)
        self.assertTrue(d['routing_complete'])
        self.assertFalse(d['manufacturing_ready'])

    def test_gerber_bundle(self):
        p=sample();d=design(p,{'width_mm':160,'height_mm':120});blob=export_bundle(d,p)
        z=zipfile.ZipFile(io.BytesIO(blob))
        names=set(z.namelist())
        self.assertTrue({'top_copper.gtl','bottom_copper.gbl','board_outline.gko','drill.drl','BOM.csv','placement.csv','README_FA.txt'}.issubset(names))
        self.assertIn('M02*',z.read('top_copper.gtl').decode())
        self.assertIn('M30',z.read('drill.drl').decode())

    def test_reference_detector_pcb_routes(self):
        p=reference_detector();d=design(p,{'width_mm':160,'height_mm':120})
        self.assertEqual(len(p['parts']),20)
        self.assertEqual(len(d['unrouted_nets']),0)
        self.assertTrue(d['routing_complete'])
        self.assertFalse(any(x['level']=='block' for x in d['issues']))
        self.assertTrue(any(x['code']=='package_pinout_unverified' for x in d['issues']))

    def test_too_small_board_rejected(self):
        with self.assertRaises(ValueError): design(sample(),{'width_mm':40,'height_mm':30})

if __name__=='__main__': unittest.main()
