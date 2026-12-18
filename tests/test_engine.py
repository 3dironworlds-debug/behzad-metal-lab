import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import sample,simulate,netlist
class EngineTests(unittest.TestCase):
 def test_far_and_near(self):
  p=sample(); r=simulate(p);self.assertFalse(r['leds']['LED1']['on']);self.assertAlmostEqual(r['detectors']['DET1']['baseline'],4.7/5.7,places=4)
  p['target']['distance']=1;r=simulate(p);self.assertTrue(r['leds']['LED1']['on']);self.assertTrue(r['buzzers']['BZ1']['on']);self.assertLess(r['coils']['L1']['L_uH'],100)
 def test_plastic(self):
  p=sample();p['target'].update(distance=.2,material='plastic');r=simulate(p);self.assertFalse(r['leds']['LED1']['on']);self.assertAlmostEqual(r['coils']['L1']['L_uH'],100)
 def test_power_off(self):
  p=sample();p['target']['distance']=1;next(x for x in p['parts'] if x['id']=='SW1')['value']=0;r=simulate(p);self.assertFalse(r['leds']['LED1']['on']);self.assertFalse(r['buzzers']['BZ1']['on'])
 def test_disconnected_led(self):
  p=sample();p['target']['distance']=1;p['wires']=[w for w in p['wires'] if not(w['a']=='R2' and w['b']=='LED1')];r=simulate(p);self.assertFalse(r['leds']['LED1']['on']);self.assertTrue(r['buzzers']['BZ1']['on'])
 def test_short(self):
  p=sample();p['wires'].append(dict(a='BAT1',pa=0,b='BAT1',pb=1));self.assertRaises(ValueError,simulate,p)
 def test_wrong_frequency(self):
  p=sample();p['frequency']=30000;r=simulate(p);self.assertLess(r['detectors']['DET1']['baseline'],.1)
 def test_netlist(self):
  self.assertIn('.ac lin 1 100000',netlist(sample()))
if __name__=='__main__':unittest.main()
