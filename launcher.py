"""Offline localhost interface, Python 3.9+ standard library only."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json, webbrowser, sys, os, base64
from engine import PARTS, MATERIALS, sample, simulate, netlist
from dc_solver import sample_bjt, dc_operating_point, spice_netlist
from advisor import analyze
from transient import reference_detector, rc_demo, pulse_demo, mosfet_switch_demo, transient, transient_netlist, compare_target
from detector_modes import pi_simulate, vlf_simulate, sample_pi, sample_vlf
from engineering_tools import calculate as engineering_calculate
from breadboard import check_layout as breadboard_check, auto_layout as breadboard_auto_layout
from design_advisor import suggestions as design_suggestions
from spice_runner import status as spice_status, run_ngspice
from coil_physics import coil_design, vlf_multi, pi_advanced, MATERIALS as PHYSICS_MATERIALS
from pcb_design import design as pcb_design, export_bundle as pcb_export_bundle
from package_library import package_config
from package_audit import audit_project as package_audit_project
from detector_study import study as detector_study
from datasheet_library import datasheets_by_type, catalog as datasheet_catalog
from kicad_export import preflight_drc, export_kicad_bundle, render_kicad_board, render_kicad_dru
from pcb_engineering import analyze_routes as pcb_engineering_analysis
from kicad_cli import status as kicad_cli_status, run_native_drc as run_kicad_native_drc
from cad_step import status as cad_status, import_model as cad_import, get_model as cad_get
from cad_handoff import portable_bundle, topology_audit
from soil_lab import experiment as soil_experiment, PROFILES as SOIL_PROFILES
from scientific_lab import scan as scientific_scan, compare as scientific_compare, calibrate as scientific_calibrate
from field_fem import solve as fem_solve, eddy as eddy_solve
from em_volume import run as em_run, status as em_status, validate_calibration as em_validate
from mechanical_lab import registry as model_registry,pins_get,pins_save,fit_pins, audit as mechanical_audit,enclosure_obj
from advanced_discrimination import run as discrimination_run
from threading import BoundedSemaphore
SIM_SLOT=BoundedSemaphore(1)
ROOT=Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
 def end_headers(self):
  self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'");super().end_headers()
 def reply(self,data,status=200):
  b=json.dumps(data,ensure_ascii=False,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/api/config':return self.reply(dict(parts=PARTS,materials={k:v[0] for k,v in MATERIALS.items()},sample=sample(),sample_bjt=sample_bjt(),reference_detector=reference_detector(),rc_demo=rc_demo(),pulse_demo=pulse_demo(),mosfet_demo=mosfet_switch_demo(),pi_defaults=sample_pi(),vlf_defaults=sample_vlf(),spice=spice_status(),packages_by_type=package_config(),datasheets_by_type=datasheets_by_type(),datasheet_hints_fa=datasheet_catalog()['type_hints_fa'],manufacturer_catalogs_by_type=datasheet_catalog()['manufacturer_catalogs_by_type']))
  if self.path=='/api/spice-status':return self.reply(spice_status())
  if self.path=='/api/physics-materials':return self.reply({k:v['name'] for k,v in PHYSICS_MATERIALS.items()})
  if self.path=='/api/datasheet-catalog':return self.reply(datasheet_catalog())
  if self.path=='/api/model-registry':return self.reply(model_registry())
  if self.path=='/api/em-status':return self.reply(em_status())
  if self.path=='/api/soil-profiles':return self.reply(SOIL_PROFILES)
  if self.path=='/api/cad-status':return self.reply(cad_status())
  if self.path=='/api/cad-example':return self.reply(json.loads((ROOT/'assets/cad_examples/index.json').read_text()))
  if self.path=='/api/kicad-cli-status':return self.reply(kicad_cli_status())
  if self.path=='/':self.send_response(302);self.send_header('Location','/app/index.html');self.end_headers();return
  if not self.path.startswith(('/app/','/assets/')) or '..' in self.path or '%' in self.path:return self.send_error(404)
  super().do_GET()
 def do_POST(self):
  if self.path not in ('/api/simulate','/api/netlist','/api/analyze','/api/dc','/api/spice','/api/transient','/api/transient-netlist','/api/compare','/api/pi','/api/vlf','/api/engineering','/api/breadboard-check','/api/advice','/api/spice-run','/api/coil-physics','/api/vlf-multi','/api/pi-advanced','/api/pcb-design','/api/pcb-export','/api/pcb-drc','/api/kicad-export','/api/package-audit','/api/detector-study','/api/pcb-engineering','/api/kicad-native-drc','/api/cad-import','/api/cad-model','/api/linked-export','/api/topology-audit','/api/soil-experiment','/api/model-pins','/api/pin-fit','/api/mechanical-audit','/api/enclosure-obj','/api/science-scan','/api/science-compare','/api/science-calibrate','/api/science-field','/api/science-eddy','/api/em-volume','/api/em-validate','/api/discrimination'):return self.send_error(404)
  if self.headers.get('Origin') not in (None,'http://127.0.0.1:'+str(self.server.server_port)):return self.send_error(403)
  try:
   n=int(self.headers.get('Content-Length',0));
   if not 0<n<(17*1024*1024 if self.path=='/api/cad-import' else 300000):raise ValueError('اندازه فایل نامعتبر')
   p=json.loads(self.rfile.read(n))
   science={'/api/science-scan':scientific_scan,'/api/science-compare':scientific_compare,'/api/science-calibrate':scientific_calibrate,'/api/science-field':fem_solve,'/api/science-eddy':eddy_solve,'/api/em-volume':em_run,'/api/em-validate':em_validate,'/api/discrimination':discrimination_run}
   if self.path in science:
    if not SIM_SLOT.acquire(False):return self.reply({'error':'حل‌گر مشغول است.'},429)
    try:return self.reply(science[self.path](p))
    finally:SIM_SLOT.release()
   if self.path=='/api/model-pins':return self.reply(pins_save(p['id'],p['anchors']) if 'anchors' in p else pins_get(p['id']))
   if self.path=='/api/enclosure-obj':return self.reply({'obj':enclosure_obj(p)})
   if self.path in ('/api/mechanical-audit','/api/pin-fit'):
    project=p['project'];d=pcb_design(project,p.get('options',{}))
    if self.path=='/api/mechanical-audit':return self.reply(mechanical_audit(project,d,p.get('enclosure',{})))
    part=next((q for q in project['parts'] if q['id']==p['ref']),None)
    if part is None:raise ValueError('قطعه موجود نیست.')
    return self.reply(fit_pins(part,d['footprints'][part['id']],p['id'],p['anchors'],p.get('tolerance',.2),p.get('insertion',1.5)))
   if self.path=='/api/soil-experiment':
    if not SIM_SLOT.acquire(False):return self.reply({'error':'حل‌گر مشغول است.'},429)
    try:return self.reply(soil_experiment(p))
    finally:SIM_SLOT.release()
   if self.path=='/api/cad-import':return self.reply(cad_import(p))
   if self.path=='/api/cad-model':return self.reply(cad_get(p['id'])[0])
   if self.path in ('/api/linked-export','/api/topology-audit'):
    project=p['project'];options=p.get('options',{});d=pcb_design(project,options);a=topology_audit(project,d)
    if self.path=='/api/topology-audit':return self.reply(a)
    blob=portable_bundle(d,project,preflight_drc(d,project));return self.reply({'filename':'Behzad_KiCad_Linked_Draft.zip','data_b64':base64.b64encode(blob).decode('ascii'),'audit':a,'manufacturing_ready':False})
   if self.path=='/api/pi':return self.reply(pi_simulate(p))
   if self.path=='/api/pi-advanced':return self.reply(pi_advanced(p))
   if self.path=='/api/vlf-multi':return self.reply(vlf_multi(p))
   if self.path=='/api/coil-physics':return self.reply(coil_design(p))
   if self.path=='/api/package-audit':return self.reply(package_audit_project(p.get('project',p)))
   if self.path=='/api/detector-study':return self.reply(detector_study(p))
   if self.path=='/api/pcb-engineering':
    return self.reply(pcb_engineering_analysis(p.get('design',{}),p.get('currents',{}),p.get('copper_oz',1.0),p.get('ambient_C',25.0),p.get('max_temp_rise_C',10.0),p.get('voltages',{})))
   if self.path=='/api/kicad-native-drc':
    project=p.get('project',p);options=p.get('options',{})
    design_data=pcb_design(project,options)
    drc=preflight_drc(design_data,project,options.get('drc_rules'))
    native=run_kicad_native_drc(render_kicad_board(design_data,project),render_kicad_dru(options.get('drc_rules')))
    native['preflight_drc']=drc
    native['manufacturing_ready']=False
    native['manufacturing_note_fa']='حتی DRC بومی موفق نیز به‌تنهایی مجوز تولید نیست؛ تأیید قطعات، جریان/حرارت، قواعد سازنده، تست شماتیک و بازبینی انسانی لازم است.'
    return self.reply(native)
   if self.path in ('/api/pcb-design','/api/pcb-drc','/api/pcb-export','/api/kicad-export'):
    project=p.get('project',p);options=p.get('options',{})
    design_data=pcb_design(project,options)
    drc=preflight_drc(design_data,project,options.get('drc_rules'))
    design_data['preflight_drc']=drc
    if self.path in ('/api/pcb-design','/api/pcb-drc'):return self.reply(design_data)
    if self.path=='/api/pcb-export':
     bundle=pcb_export_bundle(design_data,project)
     return self.reply({'filename':'Behzad_PCB_Preliminary_Gerbers.zip','data_b64':base64.b64encode(bundle).decode('ascii'),'routing_complete':design_data['routing_complete'],'manufacturing_ready':False,'preflight_drc':drc,'issues':design_data['issues']})
    bundle=export_kicad_bundle(design_data,project,drc)
    return self.reply({'filename':'Behzad_Metal_Lab_KiCad_Handoff.zip','data_b64':base64.b64encode(bundle).decode('ascii'),'routing_complete':design_data['routing_complete'],'manufacturing_ready':False,'preflight_drc':drc,'issues':design_data['issues']})
   if self.path=='/api/vlf':return self.reply(vlf_simulate(p))
   if self.path=='/api/engineering':return self.reply(engineering_calculate(p))
   if self.path=='/api/breadboard-check':return self.reply(breadboard_check(p))
   if self.path=='/api/advice':return self.reply(design_suggestions(p))
   if self.path=='/api/spice-run':
    deck=transient_netlist(p)
    return self.reply(run_ngspice(deck))
   if self.path in ('/api/transient','/api/compare'):
    if not SIM_SLOT.acquire(blocking=False):return self.reply({'error':'یک شبیه‌سازی زمانی در حال اجراست؛ پس از اتمام دوباره تلاش کنید.'},429)
    try: result=transient(p) if self.path=='/api/transient' else compare_target(p)
    finally: SIM_SLOT.release()
    return self.reply(result)
   if self.path=='/api/transient-netlist':return self.reply({'netlist':transient_netlist(p)})
   result=simulate(p) if self.path=='/api/simulate' else analyze(p) if self.path=='/api/analyze' else dc_operating_point(p) if self.path=='/api/dc' else {'netlist':spice_netlist(p)} if self.path=='/api/spice' else {'netlist':netlist(p)};self.reply(result)
  except (ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError) as e:self.reply({'error':str(e)},400)
 def log_message(self,*a):pass
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);url=f'http://127.0.0.1:{server.server_port}/app/index.html';url += '?lang=en' if '--en' in sys.argv else '';print('Behzad Metal Lab\n'+url+'\nCtrl+C to stop.',flush=True)
 if '--no-browser' not in sys.argv:webbrowser.open(url)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
