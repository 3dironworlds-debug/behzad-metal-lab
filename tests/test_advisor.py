import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import sample,simulate,PARTS
from advisor import analyze
class AdvisorTests(unittest.TestCase):
 def codes(self,p):return {x['code'] for x in analyze(p)['issues']}
 def test_sample(self):
  p=sample();a=analyze(p);self.assertFalse(a['blocked']);self.assertEqual(len(a['relations']),15);self.assertEqual(a['relations'][6]['role'],'power');self.assertEqual(a['relations'][8]['role'],'ground');self.assertEqual(a['relations'][10]['role'],'output');self.assertEqual(a['relations'][0]['role'],'signal')
 def test_short(self):
  p=sample();p['wires'].append(dict(a='BAT1',pa=0,b='BAT1',pb=1));self.assertTrue(analyze(p)['blocked']);self.assertIn('short',self.codes(p))
 def test_open(self):
  p=sample();p['wires'].pop(11);self.assertIn('open',self.codes(p))
 def test_reverse(self):
  p=sample();
  for w in p['wires']:
   if w['a']=='LED1':w['pa']=1-w['pa']
   if w['b']=='LED1':w['pb']=1-w['pb']
  self.assertIn('reverse',self.codes(p))
 def test_limit(self):
  p=sample();p['parts']=[x for x in p['parts'] if x['id']!='R2'];p['wires']=[x for x in p['wires'] if 'R2' not in (x['a'],x['b'])];p['wires'].append(dict(a='DET1',pa=4,b='LED1',pb=0));self.assertIn('led_limit',self.codes(p))
 def test_frequency(self):
  p=sample();p['frequency']=30000;self.assertIn('resonance',self.codes(p))
 def test_block_unsupported(self):
  p=sample();p['parts'].append(dict(id='M1',type='mosfet',value=10,px=0,pz=0));self.assertTrue(analyze(p)['blocked']);self.assertRaises(ValueError,simulate,p)
 def test_alias_led(self):
  p=sample();p['target']['distance']=1;led=next(x for x in p['parts'] if x['id']=='LED1');led.update(type='ledgreen',value=2.2);self.assertTrue(simulate(p)['leds']['LED1']['on'])
 def test_pot(self):
  p=sample();p['parts']=[dict(id='V',type='battery',value=10,px=0,pz=0),dict(id='P',type='pot',value=10000,px=3,pz=0)];p['wires']=[dict(a='V',pa=0,b='P',pb=0),dict(a='V',pa=1,b='P',pb=2)];r=simulate(p);self.assertAlmostEqual(r['nodes'][str(r['pin_nodes']['P']['1'])]['dc_V'],5,places=4)
 def test_pot_adjust(self):
  p=sample();p['parts']=[dict(id='V',type='battery',value=10,px=0,pz=0),dict(id='P',type='pot',value=10000,wiper=25,px=3,pz=0)];p['wires']=[dict(a='V',pa=0,b='P',pb=0),dict(a='V',pa=1,b='P',pb=2)];r=simulate(p);self.assertAlmostEqual(r['nodes'][str(r['pin_nodes']['P']['1'])]['dc_V'],7.5,places=4)
 def test_catalog_images(self):
  root=Path(__file__).resolve().parents[1];self.assertTrue(all((root/'assets/components'/f"{m['image']}.png").is_file() for m in PARTS.values()))
if __name__=='__main__':unittest.main()
