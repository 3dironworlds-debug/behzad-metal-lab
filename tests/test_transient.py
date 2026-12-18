import math,unittest,copy
from transient import transient, reference_detector, rc_demo, pulse_demo, transient_netlist, compare_target
from advisor import analyze
from engine import sample

class TransientTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.far=reference_detector();cls.near=copy.deepcopy(cls.far);cls.near['target']['distance']=.2
  cls.r_far=transient(cls.far);cls.r_near=transient(cls.near)
 def test_rc_analytical(self):
  p=rc_demo();r=transient(p);t=r['time_ms'];v=r['traces']['C1:0'];i=min(range(len(t)),key=lambda i:abs(t[i]-.1));expected=5*(1-math.exp(-t[i]/.1));self.assertAlmostEqual(v[i],expected,delta=.003)
 def test_pulse_rl_analytical(self):
  r=transient(pulse_demo());i=min(range(len(r['time_ms'])),key=lambda i:abs(r['time_ms'][i]-.02));expected=5/49*(1-math.exp(-r['time_ms'][i]*1e-3*49/470e-6))*1000;self.assertAlmostEqual(r['currents_mA']['L1'][i],expected,delta=.15)
 def test_reference_graph(self):
  self.assertFalse(analyze(self.far)['blocked']);self.assertEqual(len(self.far['parts']),20);self.assertEqual(len(self.far['couplings']),1)
 def test_oscillation_without_target(self):
  c=self.r_far['coil'];self.assertGreater(c['pp_V'],4);self.assertTrue(80000<c['frequency_Hz']<100000);self.assertFalse(self.r_far['leds']['LD1']['on'])
 def test_target_changes_wave_and_load(self):
  self.assertTrue(self.r_near['leds']['LD1']['on']);self.assertTrue(self.r_near['buzzers']['BUZ1']['on']);self.assertGreater(self.r_near['coil']['frequency_Hz'],self.r_far['coil']['frequency_Hz']);self.assertLess(self.r_near['coil']['pp_V'],self.r_far['coil']['pp_V'])
 def test_overcurrent_warning(self):
  self.assertIn('led_current',[x['code'] for x in self.r_near['warnings']])
 def test_plastic_not_detected(self):
  p=copy.deepcopy(self.near);p['target']['material']='plastic';r=transient(p);self.assertFalse(r['leds']['LD1']['on']);self.assertIsNone(r['coil']['target'])
 def test_half_step(self):
  p=copy.deepcopy(self.near);p['transient']['step_us']/=2;r=transient(p);self.assertEqual(r['leds']['LD1']['on'],self.r_near['leds']['LD1']['on']);self.assertAlmostEqual(r['coil']['pp_V'],self.r_near['coil']['pp_V'],delta=.12)
 def test_power_off(self):
  p=copy.deepcopy(self.near);next(x for x in p['parts'] if x['id']=='SW1')['value']=0;r=transient(p);self.assertFalse(r['leds']['LD1']['on']);self.assertFalse(r['buzzers']['BUZ1']['on'])
 def test_disconnect_led(self):
  p=copy.deepcopy(self.near);p['wires']=[w for w in p['wires'] if 'LD1' not in (w['a'],w['b'])];r=transient(p);self.assertFalse(r['leds']['LD1']['on'])
 def test_invalid_k(self):
  p=copy.deepcopy(self.far);p['couplings'][0]['k']=1.1;self.assertTrue(analyze(p)['blocked']);self.assertRaises(ValueError,transient,p)
 def test_duplicate_coupling(self):
  p=copy.deepcopy(self.far);p['couplings'].append(dict(p['couplings'][0]));self.assertTrue(analyze(p)['blocked']);self.assertRaises(ValueError,transient,p)
 def test_transient_unsupported(self):
  p=sample();p['analysis']='transient';self.assertTrue(analyze(p)['blocked']);self.assertRaises(ValueError,transient,p)
 def test_step_limit(self):
  p=rc_demo();p['transient']['step_us']=.02;self.assertRaises(ValueError,transient,p)
 def test_netlist(self):
  s=transient_netlist(self.near);self.assertIn('K1 L5 L8 0.82',s);self.assertIn('Ltarget',s);self.assertIn('.tran',s);self.assertIn('QM',s)
 def test_wave_samples(self):
  r=self.r_near;self.assertTrue(all(len(v)==len(r['time_ms']) for v in r['traces'].values()));self.assertTrue(all(len(v)==len(r['time_ms']) for v in r['currents_mA'].values()));self.assertLess(r['max_residual'],2e-7)
 def test_compare_independent(self):
  r=compare_target(self.near);self.assertFalse(r['baseline']['leds']['LD1']['on']);self.assertTrue(r['target']['leds']['LD1']['on']);self.assertEqual(self.near['target']['material'],'copper')
 def test_pulse_netlist(self):self.assertIn('PULSE(',transient_netlist(pulse_demo()))
if __name__=='__main__':unittest.main()
