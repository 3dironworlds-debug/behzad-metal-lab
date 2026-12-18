import math, pathlib, sys, unittest, copy
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import engine, advanced_discrimination as a
class AdvancedTests(unittest.TestCase):
 def setUp(self):self.p=dict(project=engine.sample(),soil=dict(profile='forest',depth_cm=.5,height_cm=.2),material='copper',diameter_cm=3,thickness_mm=1)
 def runp(self,**kw):return a.run({**self.p,**kw})
 def test_no_signal_unknown(self):
  for args in [{'material':'plastic'},{'current_A':0},{'soil':dict(profile='forest',depth_cm=29.9,height_cm=2)}]:
   r=self.runp(**args);self.assertEqual(r['discrimination']['status'],'weak');self.assertEqual(r['discrimination']['candidates'],[])
 def test_ambiguity_and_rank(self):
  r=self.runp();d=r['discrimination'];self.assertEqual(d['status'],'ambiguous');self.assertIn('copper',d['compatible']);self.assertGreater(len(d['compatible']),1);self.assertNotIn('confidence_pct',d)
 def test_both_channels_and_modes(self):
  r=self.runp();self.assertEqual(len(r['vlf']),5);self.assertEqual(len(r['pi']),8);self.assertEqual(set(r['comparison']),{'vlf','pi','combined'});self.assertEqual(self.runp(mode='pi')['discrimination'],r['comparison']['pi']);self.assertEqual(self.runp(mode='vlf')['discrimination'],r['comparison']['vlf'])
 def test_pi_decay(self):
  v=self.runp()['pi'];self.assertTrue(all(x['voltage_uV']>=y['voltage_uV'] for x,y in zip(v,v[1:])));R,L=a.loop('copper',3,1);self.assertAlmostEqual(v[1]['voltage_uV']/v[0]['voltage_uV'],math.exp(-3e-6*R/L))
 def test_linear_current(self):
  x=self.runp();y=self.runp(current_A=.2);self.assertAlmostEqual(y['pi'][0]['voltage_uV'],2*x['pi'][0]['voltage_uV']);self.assertAlmostEqual(y['vlf'][0]['I_uV'],2*x['vlf'][0]['I_uV'])
 def test_map_values_match_point(self):
  r=self.runp(action='map',count=9);m=r['map'];s=m['slices'][m['actual_slice_index']];self.assertEqual(len(s['rows']),81);c=s['rows'][40];self.assertAlmostEqual(c['vlf_uV'],max(x['magnitude_uV'] for x in r['vlf']));self.assertAlmostEqual(c['pi_uV'],max(x['voltage_uV'] for x in r['pi']));self.assertGreater(c['vlf_uV'],s['rows'][0]['vlf_uV']);self.assertGreater(c['vlf_uV'],m['slices'][-1]['rows'][40]['vlf_uV'])
 def test_move_target_and_coil(self):
  r=self.runp(target_x_cm=15,x_cm=15);q=self.runp(target_x_cm=15,x_cm=0);self.assertGreater(r['discrimination']['snr_vlf'],q['discrimination']['snr_vlf'])
 def test_noise_rejection(self):
  r=self.runp(noise_vlf_uV=10000,noise_pi_uV=10000);self.assertEqual(r['discrimination']['status'],'weak')
 def test_invalid_inputs(self):
  for args in [{'noise_pi_uV':0},{'material':'bad'},{'soil':dict(profile='forest',depth_cm=30,height_cm=.2)},{'mode':'bad'}]:
   with self.assertRaises(ValueError):self.runp(**args)
 def test_no_mutation(self):
  p=copy.deepcopy(self.p);self.runp();self.assertEqual(p,self.p)
 def test_brass_and_soil(self):
  a1=self.runp(material='brass');a2=self.runp(material='brass',soil=dict(profile='iron',depth_cm=.5,height_cm=.2));self.assertNotEqual(a1['vlf'],a2['vlf']);self.assertIn('brass',[x['key'] for x in a1['discrimination']['candidates']])
