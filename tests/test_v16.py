import copy, math, pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine import sample
from soil_lab import settings,response,experiment
from scientific_lab import layers_settings,layered_response,scan,compare,calibrate
from field_fem import solve,eddy,H_at,loop_segments
class ScientificTests(unittest.TestCase):
 def setUp(self):
  self.p={'project':sample(),'soil':{'profile':'forest','depth_cm':.5,'height_cm':.2,'layers':[{'profile':'forest','thickness_cm':30}]},'diameter_cm':8,'thickness_mm':1,'material':'copper','count':7}
  self.co=next(x for x in self.p['project']['parts'] if x['type']=='coil')
 def test_single_layer_matches_v15(self):
  a=settings({k:v for k,v in self.p['soil'].items() if k!='layers'});b=settings(self.p['soil'])
  for f in (1000,100000,500000):
   x,y=response(self.co,f,a),layered_response(self.co,f,b)
   for k in ('delta_R_ohm','delta_L_uH','target_factor','target_phase_deg'):self.assertAlmostEqual(x[k],y[k],places=9)
 def test_identical_split_invariance(self):
  a=settings(self.p['soil']);b=copy.deepcopy(a);b['layers']=[{'profile':'forest','thickness_cm':7},{'profile':'forest','thickness_cm':23}]
  for k in ('delta_R_ohm','delta_L_uH','target_factor'):self.assertAlmostEqual(layered_response(self.co,100000,a)[k],layered_response(self.co,100000,b)[k],places=9)
 def test_order_changes_response(self):
  a=settings(self.p['soil']);a['layers']=[{'profile':'iron','thickness_cm':15},{'profile':'sand','thickness_cm':15}];b=copy.deepcopy(a);b['layers'].reverse()
  self.assertGreater(layered_response(self.co,100000,a)['delta_L_uH'],layered_response(self.co,100000,b)['delta_L_uH'])
 def test_air_layers_identity(self):
  a=settings(self.p['soil']);a['layers']=[{'profile':'air','thickness_cm':10},{'profile':'air','thickness_cm':20}];r=layered_response(self.co,100000,a);self.assertEqual(r['delta_R_ohm'],0);self.assertAlmostEqual(r['delta_L_uH'],0);self.assertAlmostEqual(r['target_factor'],1)
 def test_bad_layers(self):
  with self.assertRaises(ValueError):layers_settings({'layers':[{'thickness_cm':20}]})
  with self.assertRaises(ValueError):layers_settings({'layers':[{'thickness_cm':30,'sigma':-1}]})
 def test_scan_symmetry_and_alarms(self):
  r=scan(self.p);a=r['rows'];self.assertEqual(len(a),7);self.assertAlmostEqual(a[0]['target_delta_mV'],a[-1]['target_delta_mV']);self.assertTrue(a[3]['led_on']);self.assertTrue(a[3]['buzzer_on']);self.assertFalse(a[0]['hardware_alarm']);self.assertFalse(a[3]['ground_alarm'])
 def test_power_off_independent_software_alarm(self):
  next(x for x in self.p['project']['parts'] if x['type']=='switch')['value']=0;r=scan(self.p);self.assertTrue(r['rows'][3]['software_alarm']);self.assertFalse(any(x['hardware_alarm'] for x in r['rows']))
 def test_plastic_and_ground_balance(self):
  self.p['material']='plastic';r=scan(self.p);self.assertTrue(all(x['target_delta_mV']==0 and not x['software_alarm'] for x in r['rows']));self.p['balance_height_cm']=15;r=scan(self.p);self.assertTrue(any(abs(x['ground_residual_mV'])>0 for x in r['rows']))
 def test_depth_sampling(self):
  self.p['scan_type']='depth';r=scan(self.p);self.assertAlmostEqual(r['rows'][-1]['depth_cm'],29.95);self.assertFalse(r['rows'][-1]['hardware_alarm']);self.assertIsNotNone(r['maximum_sampled_hardware_depth_cm'])
 def test_compare_plastic_zero_vlf_and_pi(self):
  self.p['material']='plastic';r=compare(self.p);self.assertEqual(len(r['vlf']),5);self.assertTrue(all(x['delta_R_mOhm']==x['delta_X_mOhm']==0 for x in r['vlf']));self.assertEqual(r['pi']['target_peak_A'],0)
 def test_calibration(self):
  r=calibrate({'rows':[{'model':x,'measured':2*x+3} for x in range(5)]});self.assertAlmostEqual(r['gain'],2);self.assertAlmostEqual(r['offset'],3);self.assertAlmostEqual(r['rmse'],0)
 def test_fem_air_and_linearity(self):
  p=copy.deepcopy(self.p);p['soil']['layers']=[{'profile':'air','thickness_cm':30}];p['mesh']=8;r=solve(p);self.assertTrue(r['converged']);self.assertEqual(r['iterations'],0);self.assertTrue(all(abs(x['B_uT']-x['B_air_uT'])<1e-10 for x in r['points']));p['current_A']=.2;self.assertAlmostEqual(solve(p)['peak_uT'],2*r['peak_uT'])
 def test_biot_savart_axis(self):
  a=.05;z=.1;N=3;h=H_at(0,0,z,loop_segments(a,0,0,0,N));expected=N*a*a/(2*(a*a+z*z)**1.5);self.assertAlmostEqual(h[2]/expected,1,places=4);self.assertAlmostEqual(h[0],0,places=10)
 def test_fem_magnetic_rock(self):
  self.p['soil']['layers']=[{'profile':'iron','thickness_cm':30}];self.p['mesh']=12;self.p['rocks']=[{'profile':'basalt','depth_cm':15,'radius_cm':8,'chi':.5}];r=solve(self.p);self.assertTrue(r['converged']);self.assertGreater(r['mesh']['rock_tetrahedra'][0],0);self.assertTrue(any(abs(x['B_uT']-x['B_air_uT'])>1e-6 for x in r['points']));self.assertEqual(r['mesh']['tetrahedra'],6*12**3)
 def test_eddy(self):
  a=eddy(self.p);self.assertGreater(a['current_A'],0);self.assertEqual(len(a['points']),24);self.p['material']='plastic';self.assertEqual(eddy(self.p)['current_A'],0)
 def test_transient_single_point_with_layers(self):
  from transient import pulse_demo
  self.p['project']=pulse_demo();self.p['scan_type']='point';r=scan(self.p);self.assertEqual(r['circuit_mode'],'transient');self.assertEqual(len(r['rows']),1)
  self.p['scan_type']='surface'
  with self.assertRaises(ValueError):scan(self.p)
 def test_no_project_mutation(self):
  a=copy.deepcopy(self.p);scan(self.p);compare(self.p);self.assertEqual(a,self.p)
if __name__=='__main__':unittest.main()
