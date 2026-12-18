import unittest,copy,math,json,pathlib,sys,tempfile
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from soil_lab import response,settings,experiment,PROFILES
from engine import sample,simulate
from dc_solver import sample_bjt
from pcb_design import design
from mechanical_lab import audit,registry,fit_pins,pins_save,pins_get,enclosure_obj
import cad_step
class SoilTests(unittest.TestCase):
 def setUp(self):self.p=sample();self.co=next(x for x in self.p['parts'] if x['type']=='coil')
 def solve(self,depth=.5,profile='forest',material='copper',**kw):return experiment({'project':self.p,'soil':{'profile':profile,'depth_cm':depth,'height_cm':.2,**kw},'material':material,'diameter_cm':8})
 def test_air_identity(self):
  r=response(self.co,100000,settings({'profile':'air'}));self.assertEqual(r['delta_R_ohm'],0);self.assertEqual(r['delta_L_uH'],0);self.assertEqual(r['target_factor'],1)
 def test_profiles_passive_and_distinct(self):
  a=response(self.co,100000,settings({'profile':'sand'}));b=response(self.co,100000,settings({'profile':'salt'}));c=response(self.co,100000,settings({'profile':'iron'}));self.assertGreater(b['delta_R_ohm'],a['delta_R_ohm']);self.assertGreater(c['delta_L_uH'],a['delta_L_uH']);self.assertTrue(all(response(self.co,100000,settings({'profile':k}))['delta_R_ohm']>=0 for k in PROFILES))
 def test_depth_and_outputs(self):
  a=self.solve(29.8);b=self.solve(.5);self.assertFalse(a['target_alarm']);self.assertTrue(b['target']['leds']['LED1']['on']);self.assertTrue(b['target']['buzzers']['BZ1']['on']);self.assertFalse(b['baseline_alarm'])
 def test_plastic(self):
  a=self.solve(.5,material='plastic');self.assertEqual(a['baseline'],a['target'])
 def test_power_cut(self):
  next(x for x in self.p['parts'] if x['type']=='switch')['value']=0;r=self.solve();self.assertFalse(r['target_alarm'])
 def test_offset(self):
  a=self.solve();b=self.solve(offset_cm=25);self.assertNotEqual(a['target']['signal_V'],b['target']['signal_V']);self.assertFalse(b['target_alarm'])
 def test_invalid_material_or_settings(self):
  with self.assertRaises(ValueError):self.solve(profile='invalid')
  with self.assertRaises(ValueError):self.solve(sigma=-1)
 def test_user_circuit_unchanged(self):
  before=copy.deepcopy(self.p);self.solve();self.assertEqual(self.p,before)
 def test_transient_soil_integration(self):
  from transient import pulse_demo
  p=pulse_demo();r=experiment({'project':p,'soil':{'profile':'iron','height_cm':2,'depth_cm':10}});self.assertEqual(r['mode'],'transient');self.assertIsNotNone(r['target']['coil']['L_uH']);self.assertGreater(r['physics']['delta_L_uH'],0)
class MechanicalTests(unittest.TestCase):
 def setUp(self):self.p=sample_bjt();self.d=design(self.p,{'width_mm':100,'height_mm':80});self.fp=self.d['footprints']['Q1'];self.id=registry()[0]['id'];self.part=next(x for x in self.p['parts'] if x['id']=='Q1')
 def test_registry_fit(self):
  a={'1':[-1.27,0,-2.8],'2':[0,0,-2.8],'3':[1.27,0,-2.8]};r=fit_pins(self.part,self.fp,self.id,a);self.assertTrue(r['passed']);self.assertAlmostEqual(r['transform']['z'],1.3)
  a['3'][0]=2.3;r=fit_pins(self.part,self.fp,self.id,a);self.assertFalse(r['passed'])
 def test_pin_save(self):
  with tempfile.TemporaryDirectory() as td,patch.object(cad_step,'STORE',pathlib.Path(td)):
   a={'1':[0,0,-2.8]};self.assertEqual(pins_save(self.id,a),pins_get(self.id));self.assertEqual(pins_get(self.id),a)
 def test_collision_and_enclosure(self):
  d=copy.deepcopy(self.d);ids=list(d['placements']);d['placements'][ids[1]]=copy.deepcopy(d['placements'][ids[0]]);r=audit(self.p,d,{'width_mm':40,'depth_mm':40,'height_mm':20});self.assertIn('aabb_collision',[i['code'] for i in r['issues']]);self.assertIn('board_fit',[i['code'] for i in r['issues']])
 def test_obj(self):
  o=enclosure_obj({});self.assertEqual(sum(x.startswith('v ') for x in o.splitlines()),40);self.assertEqual(sum(x.startswith('f ') for x in o.splitlines()),30)
if __name__=='__main__':unittest.main()
