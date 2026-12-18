import base64,copy,hashlib,io,json,pathlib,sys,tempfile,unittest,zipfile,importlib.util
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import cad_step
from cad_step import get_model,binding
from cad_handoff import topology_audit,portable_bundle,ROOT_UUID,sym_uuid,sym_id
from sexpr_util import children,split_top
from dc_solver import sample_bjt
from engine import sample
from pcb_design import design
from kicad_export import preflight_drc,render_kicad_dru,render_kicad_board
class CADTests(unittest.TestCase):
 def test_demo_geometry_and_checksum(self):
    idx=json.loads((ROOT/'assets/cad_examples/index.json').read_text());m,p=get_model(idx['id']);self.assertEqual(m['units'],'mm');self.assertEqual(m['source'],'generated_demo');self.assertGreater(m['triangle_count'],20);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),idx['id']);self.assertTrue(all(v>0 for v in m['dimensions_mm']))
 def test_real_import(self):
    if importlib.util.find_spec('cadquery') is None:self.skipTest('optional CAD not installed')
    import cadquery as cq
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as td:
        f=pathlib.Path(td)/'box.step';cq.Workplane('XY').box(11,7,3).val().exportStep(str(f))
        with patch.object(cad_step,'STORE',pathlib.Path(td)/'store'):
            m=cad_step.import_model({'filename':'box.step','data_b64':base64.b64encode(f.read_bytes()).decode()});self.assertEqual(m['dimensions_mm'],[11.,7.,3.]);self.assertEqual(m['triangle_count'],12);self.assertEqual(m['source'],'user_import');self.assertEqual(get_model(m['id'])[0]['id'],m['id'])
 def test_reject_invalid_and_path(self):
    with self.assertRaises(ValueError):get_model('../test')
    with self.assertRaises(ValueError):cad_step.import_model({'filename':'broken.step','data_b64':base64.b64encode(b'invalid').decode()})
 def test_changed_package_and_transform_rejected(self):
    with self.assertRaises(ValueError):binding({'cad_model':{'id':'a'*64,'package_id':'wrong'}},{'id':'correct'})
    with self.assertRaises(ValueError):binding({'cad_model':{'id':'a'*64,'x':float('nan')}})
class LinkedTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.project=sample_bjt();cls.board=design(cls.project,{"width_mm":100,"height_mm":80})
 def setUp(self):self.p=copy.deepcopy(self.project);self.d=copy.deepcopy(self.board)
 def test_correct_physical_mapping(self):
    a=topology_audit(self.p,self.d);self.assertTrue(a['passed']);self.assertEqual(a['physical_pins'],len(self.d['pads']))
 def test_wrong_net_rejected(self):
    d=copy.deepcopy(self.d);d['pads'][0]['net']='bad';self.assertFalse(topology_audit(self.p,d)['passed'])
 def test_duplicate_pad_rejected(self):
    d=copy.deepcopy(self.d);d['pads'].append(d['pads'][0]);self.assertFalse(topology_audit(self.p,d)['passed'])
 def test_portable_bundle_real_model_and_paths(self):
    idx=json.loads((ROOT/'assets/cad_examples/index.json').read_text());part=next(p for p in self.p['parts'] if p['type']=='bjt');ref=part['id'];part['cad_model']={'id':idx['id'],'package_id':self.d['footprints'][ref]['id'],'x':1,'y':2,'z':.5,'rz':90}
    b=portable_bundle(self.d,self.p,preflight_drc(self.d,self.p));z=zipfile.ZipFile(io.BytesIO(b));self.assertIsNone(z.testzip());self.assertIn('models/'+idx['id']+'.step',z.namelist());board=z.read('Behzad_Metal_Lab.kicad_pcb').decode();sch=z.read('Behzad_Metal_Lab.kicad_sch').decode();self.assertIn('${KIPRJMOD}/models/'+idx['id']+'.step',board);self.assertIn('/'+ROOT_UUID+'/'+sym_uuid(ref),board);self.assertIn(sym_uuid(ref),sch);self.assertIn('Behzad.pretty/'+sym_id(ref)+'.kicad_mod',z.namelist());self.assertEqual(len(split_top(board,'footprint')),len(self.p['parts']));self.assertEqual(len(split_top(sch,'symbol')),len(self.p['parts']));self.assertEqual(len(split_top(sch,'wire')),len(self.d['pads']));self.assertEqual(len(split_top(sch,'label')),len(self.d['pads']));self.assertTrue(json.loads(z.read('SCHEMATIC_PCB_AUDIT_FA.json'))['passed'])
 def test_board_rotation_and_rules_newlines(self):
    d=copy.deepcopy(self.d);ref=self.p['parts'][0]['id'];d['placements'][ref]['rotation_deg']=90;board=render_kicad_board(d,self.p);children(board);self.assertIn('-90.0000)',board);rules=render_kicad_dru();self.assertTrue(rules.startswith('(version 1)\n'));self.assertNotIn('\\n',rules)
