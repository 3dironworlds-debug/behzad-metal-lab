import copy, math, pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import engine, em_volume as em
@unittest.skipUnless(em.np is not None,'optional NumPy engine not installed')
class VolumeTests(unittest.TestCase):
 def setUp(self):
  self.p={'project':engine.sample(),'soil':{'profile':'forest','depth_cm':.5,'height_cm':.2},'diameter_cm':8,'thickness_mm':1,'material':'copper','turns':20,'mesh':1}
 def runp(self,**kw):return em.run({**self.p,**kw})
 def row(self,**kw):return self.runp(**kw)['rows'][0]
 def test_current_conservation_and_power(self):
  r=self.row();self.assertLess(r['relative_residual'],1e-8);self.assertLess(r['current_continuity_A_per_A'],1e-9);self.assertLess(r['power_balance_relative'],1e-8);self.assertGreater(r['total_delta_Z_ohm'][0],0)
 def test_cycle_basis(self):
  np=em.np;edges=[(0,1),(1,2),(2,0),(2,3),(4,5),(5,6),(6,4)];C=em.cycle_basis(7,edges);B=np.zeros((7,len(edges)))
  for i,(u,v) in enumerate(edges):B[u,i]=-1;B[v,i]=1
  self.assertEqual(C.shape,(7,2));self.assertTrue(np.all(B@C==0));self.assertEqual(np.linalg.matrix_rank(C),2)
 def test_air_plastic_zero(self):
  r=self.row(soil={'profile':'air','depth_cm':5,'height_cm':2},material='plastic');self.assertEqual(r['ground_Z_ohm'],[0.,0.]);self.assertEqual(r['target_delta_Z_ohm'],[0.,0.]);self.assertFalse(r['receiver']['software_alarm'])
 def test_circuit_near_and_deep(self):
  r=self.row();self.assertTrue(r['circuit']['target']['led_on']);self.assertTrue(r['circuit']['target']['buzzer_on']);self.assertFalse(r['circuit']['baseline']['led_on']);r=self.row(soil={'profile':'forest','depth_cm':29.9,'height_cm':.2},diameter_cm=3);self.assertFalse(r['circuit']['target']['led_on'])
 def test_power_off(self):
  next(x for x in self.p['project']['parts'] if x['type']=='switch')['value']=0;r=self.row();self.assertFalse(r['circuit']['target']['led_on']);self.assertFalse(r['circuit']['target']['buzzer_on']);self.assertGreater(r['receiver']['target_rms_uV'],0)
 def test_open_led(self):
  p=self.p['project'];p['wires']=[w for w in p['wires'] if not (w['a']=='LED1' and w['pa']==1) and not (w['b']=='LED1' and w['pb']==1)];r=self.row();self.assertTrue(r['circuit']['available']);self.assertFalse(r['circuit']['target']['led_on']);self.assertTrue(r['circuit']['target']['buzzer_on'])
 def test_plastic_and_reference_balance(self):
  r=self.row(material='plastic');self.assertEqual(r['target_delta_Z_ohm'],[0.,0.]);self.assertFalse(r['receiver']['software_alarm']);self.assertAlmostEqual(abs(complex(*r['receiver']['balanced_peak_V'])),0,places=11)
 def test_noise_and_saturation(self):
  a=self.row();b=self.row(environment_noise_uV=100);self.assertGreater(a['receiver']['snr_dB'],b['receiver']['snr_dB']);self.assertTrue(a['receiver']['gain_stage_clipped']);self.assertFalse(a['receiver']['software_alarm'])
 def test_independent_current_scaling(self):
  a=self.runp(current_A=.1);b=self.runp(current_A=.2);self.assertAlmostEqual(b['target_rings'][0]['current_A'],2*a['target_rings'][0]['current_A']);self.assertEqual(a['rows'][0]['target_delta_Z_ohm'],b['rows'][0]['target_delta_Z_ohm'])
 def test_conductivity_rocks_and_layers(self):
  soil={'layers':[{'profile':'sand','thickness_cm':15},{'profile':'river','thickness_cm':15}],'depth_cm':.5,'height_cm':.2};a=self.runp(soil=soil);b=self.runp(soil=soil,rocks=[{'profile':'basalt','depth_cm':10,'radius_cm':8,'sigma':2}]);self.assertGreater(b['mesh']['rock_cells'][0],0);self.assertNotEqual(a['rows'][0]['ground_Z_ohm'],b['rows'][0]['ground_Z_ohm']);self.assertEqual(len(b['points']),168)
 def test_frequency_changes_response(self):
  r=self.runp(mode='spectrum',frequencies_Hz=[5000,20000]);self.assertEqual(len(r['rows']),2);self.assertNotEqual(r['rows'][0]['target_delta_Z_ohm'],r['rows'][1]['target_delta_Z_ohm'])
 def test_receiver_geometry_and_reciprocity(self):
  a=self.row(geometry='mono');b=self.row(geometry='dd');self.assertNotEqual(a['rx_target_V_per_A'],b['rx_target_V_per_A']);np=em.np;tx,rx=em.geometry('dd',(0,0,.03),.05,20,.05,20,.03,.08,.00025);self.assertAlmostEqual(float(em.mutual_matrix(tx,rx).sum()),float(em.mutual_matrix(rx,tx).sum()),places=12)
 def test_3d_map_and_depth(self):
  r=self.runp(mode='map',map_count=3);self.assertEqual(len(r['rows']),9);self.assertGreater(r['rows'][4]['receiver']['target_rms_uV'],r['rows'][0]['receiver']['target_rms_uV']);r=self.runp(mode='volume',mesh=0);self.assertEqual(len(r['slices']),3);self.assertEqual(sum(len(s['rows']) for s in r['slices']),27);self.assertGreater(r['slices'][0]['rows'][4]['receiver']['target_rms_uV'],r['slices'][-1]['rows'][4]['receiver']['target_rms_uV'])
 def test_convergence_reports_complex_difference(self):
  r=self.runp(mode='convergence');self.assertEqual(len(r['levels']),3);self.assertGreater(r['changes']['target_delta_Z_ohm']['absolute'],0)
 def test_invalid_depth_and_rocks(self):
  with self.assertRaises(ValueError):self.row(soil={'profile':'forest','depth_cm':29.99,'height_cm':.2})
  with self.assertRaises(ValueError):self.row(rocks=[{'profile':'basalt','depth_cm':1,'radius_cm':10}])
 def test_no_project_mutation(self):
  a=copy.deepcopy(self.p);self.runp();self.assertEqual(a,self.p)
 def test_transient_not_falsely_coupled(self):
  from transient import pulse_demo
  self.p['project']=pulse_demo();r=self.row();self.assertFalse(r['circuit']['available'])
class CalibrationTests(unittest.TestCase):
 def test_holdout(self):
  r=em.validate_calibration({'train':[{'model':x,'measured':2*x+1} for x in range(3)],'test':[{'model':3,'measured':8},{'model':4,'measured':10}]});self.assertAlmostEqual(r['train_rmse'],0);self.assertAlmostEqual(r['test_rmse'],1)
if __name__=='__main__':unittest.main()
