"""Local API and browser smoke test. Requires Playwright + Chromium in dev environment."""
import base64, json, pathlib, re, subprocess, sys, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from engine import PARTS, MATERIALS, sample, simulate, netlist
from detector_modes import pi_simulate, vlf_simulate, sample_pi, sample_vlf
from engineering_tools import calculate as engineering_calculate
from breadboard import check_layout as breadboard_check
from design_advisor import suggestions as design_suggestions
from spice_runner import status as spice_status, run_ngspice
from coil_physics import coil_design, vlf_multi, pi_advanced, MATERIALS as PHYSICS_MATERIALS
from pcb_design import design as pcb_design, export_bundle as pcb_export_bundle
from package_library import package_config
from package_audit import audit_project as package_audit_project
from datasheet_library import datasheets_by_type, catalog as datasheet_catalog
from kicad_export import preflight_drc, export_kicad_bundle
from detector_study import study as detector_study
from dc_solver import sample_bjt, dc_operating_point, spice_netlist
from advisor import analyze
from transient import reference_detector, rc_demo, pulse_demo, mosfet_switch_demo, transient, transient_netlist, compare_target

root = pathlib.Path(__file__).resolve().parents[1]
proc = subprocess.Popen([sys.executable, 'launcher.py', '--no-browser'], stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True, cwd=root)
try:
    proc.stdout.readline()
    base = proc.stdout.readline().strip().split('/app/')[0]
    for path, body in [('/api/config', None), ('/api/analyze', sample()),
                       ('/api/simulate', sample()), ('/api/dc', sample_bjt()),
                       ('/api/spice', sample_bjt()),('/api/transient',rc_demo()),('/api/transient-netlist',reference_detector()),('/api/compare',rc_demo()),
                       ('/api/coil-physics',{'geometry':'flat','turns':120,'inner_diameter_cm':1.5,'outer_diameter_cm':12,'wire_diameter_mm':.3}),
                       ('/api/vlf-multi',{'material':'copper'}),('/api/pi-advanced',{}),
                       ('/api/pcb-design',{'project':sample(),'options':{'width_mm':160,'height_mm':120}}),
                       ('/api/pcb-export',{'project':sample(),'options':{'width_mm':160,'height_mm':120}}),
                       ('/api/kicad-export',{'project':sample(),'options':{'width_mm':160,'height_mm':120}}),
                       ('/api/datasheet-catalog',None)]:
        req = urllib.request.Request(base + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = response.read()
            assert response.status == 200 and data
            print(path, response.status, len(data))
finally:
    proc.terminate()
    proc.wait(timeout=5)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',
        args=['--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width': 1600, 'height': 1000}, accept_downloads=True)
    page.set_default_timeout(20000)
    print('browser started', flush=True)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))

    def api(source, path, body):
        try:
            data = json.loads(body) if body else None
            if path == '/api/config':
                result = {'parts': PARTS, 'materials': {k: v[0] for k, v in MATERIALS.items()},
                          'sample': sample(), 'sample_bjt': sample_bjt(), 'reference_detector':reference_detector(),'rc_demo':rc_demo(),'pulse_demo':pulse_demo(),'mosfet_demo':mosfet_switch_demo(),'pi_defaults':sample_pi(),'vlf_defaults':sample_vlf(),'spice':spice_status(),'packages_by_type':package_config(),'datasheets_by_type':datasheets_by_type(),'datasheet_hints_fa':datasheet_catalog()['type_hints_fa']}
            elif path == '/api/analyze': result = analyze(data)
            elif path == '/api/simulate': result = simulate(data)
            elif path == '/api/dc': result = dc_operating_point(data)
            elif path == '/api/transient': result=transient(data)
            elif path == '/api/transient-netlist': result={'netlist':transient_netlist(data)}
            elif path == '/api/compare': result=compare_target(data)
            elif path == '/api/pi': result=pi_simulate(data)
            elif path == '/api/vlf': result=vlf_simulate(data)
            elif path == '/api/engineering': result=engineering_calculate(data)
            elif path == '/api/breadboard-check': result=breadboard_check(data)
            elif path == '/api/advice': result=design_suggestions(data)
            elif path == '/api/spice-status': result=spice_status()
            elif path == '/api/physics-materials': result={k:v['name'] for k,v in PHYSICS_MATERIALS.items()}
            elif path == '/api/coil-physics': result=coil_design(data)
            elif path == '/api/vlf-multi': result=vlf_multi(data)
            elif path == '/api/pi-advanced': result=pi_advanced(data)
            elif path == '/api/package-audit': result=package_audit_project(data)
            elif path == '/api/detector-study': result=detector_study(data)
            elif path == '/api/pcb-design':
                project=data.get('project',data); result=pcb_design(project,data.get('options',{}));result['preflight_drc']=preflight_drc(result,project)
            elif path == '/api/pcb-export':
                project=data.get('project',data); design_data=pcb_design(project,data.get('options',{})); bundle=pcb_export_bundle(design_data,project)
                result={'filename':'Behzad_PCB_Preliminary_Gerbers.zip','data_b64':base64.b64encode(bundle).decode('ascii'),'routing_complete':design_data['routing_complete'],'manufacturing_ready':False,'issues':design_data['issues']}
            elif path == '/api/kicad-export':
                project=data.get('project',data); design_data=pcb_design(project,data.get('options',{})); drc=preflight_drc(design_data,project); bundle=export_kicad_bundle(design_data,project,drc)
                result={'filename':'Behzad_Metal_Lab_KiCad_Handoff.zip','data_b64':base64.b64encode(bundle).decode('ascii'),'routing_complete':design_data['routing_complete'],'manufacturing_ready':False,'preflight_drc':drc,'issues':design_data['issues']}
            elif path == '/api/spice-run': result=run_ngspice(transient_netlist(data))
            elif path == '/api/spice': result = {'netlist': spice_netlist(data)}
            else: result = {'netlist': netlist(data)}
            return {'ok': True, 'data': result}
        except Exception as exc:
            return {'ok': False, 'data': {'error': str(exc)}}

    page.expose_binding('testApi', api)
    html = (root / 'app/index.html').read_text()
    html = re.sub(r'<script src="[^"]+"></script>', '', html)
    html = html.replace('<link rel="stylesheet" href="style.css">',
                        '<style>' + (root / 'app/style.css').read_text() + '</style>')
    page.set_content(html)
    print('html loaded', flush=True)
    page.evaluate("window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}")
    for filename in ['renderer.js', 'teacher.js', 'time_lab.js', 'main.js', 'advanced.js', 'next_lab.js']:
        page.add_script_tag(content=(root / 'app' / filename).read_text())
    print('scripts loaded', flush=True)

    page.wait_for_function("document.getElementById('sig').textContent!=='—'", timeout=6000)
    print('initial sim', flush=True)
    assert '0 مانع' in page.locator('#issueCount').inner_text()
    assert 'مقاومت' in page.locator('[data-part="R1"]').text_content()
    assert 'R1' in page.locator('[data-part="R1"]').text_content()
    assert 'مقاومت' in page.locator('#library button[data-type="resistor"]').inner_text()
    page.click('#nextLesson')
    assert page.locator('.flow-overlay').count() == 3
    page.locator('.wire-hit').nth(0).dispatch_event('pointerdown')
    assert 'مولد سیگنال متناوب VAC1' in page.locator('#teacherBody').inner_text()
    assert 'مقاومت R1' in page.locator('#teacherBody').inner_text()

    page.select_option('#practice', 'reverse')
    page.wait_for_function("document.getElementById('issueList').textContent.includes('معکوس')")
    page.select_option('#practice', 'short')
    page.wait_for_function("document.getElementById('issueList').textContent.includes('اتصال کوتاه مستقیم')")
    page.click('#demo')
    page.wait_for_function("document.getElementById('sig').textContent!=='—'")
    page.click('#mode3')
    page.wait_for_timeout(300)
    assert 'کویل جست‌وجو' in page.locator('#labels').inner_text()
    page.click('#near')
    page.wait_for_function("document.getElementById('alarm').textContent==='هشدار'")
    page.click('#mode2')

    page.fill('#libSearch', 'ماسفت کانال N')
    assert page.locator('#library button:visible').count() == 1
    page.locator('#library button:visible').click()
    page.wait_for_function("document.getElementById('issueList').textContent.includes('برای تحلیل transient مدل ندارد')")

    page.click('#bjtDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('DC غیرخطی')")
    table = page.locator('#table').inner_text()
    assert 'Q1' in table and '6.960' in table
    assert 'اشباع' in table
    assert 'ترانزیستور دوقطبی NPN' in table
    page.locator('[data-part="Q1"]').click()
    assert 'بیس' in page.locator('#teacherBody').inner_text()
    assert 'نام پایه‌های شماتیک' in page.locator('#properties').inner_text()
    assert page.locator('#properties select').count() == 1
    assert 'بسته فیزیکی' in page.locator('#properties').inner_text()
    assert 'دیتاشیت رسمی' in page.locator('#properties').inner_text()
    page.click('#nextLesson')
    page.click('#nextLesson')
    assert 'RB1' in page.locator('#teacherTitle').inner_text()
    page.click('#expert')
    page.locator('#report summary').click()
    assert page.locator('#spiceFull').is_visible()
    page.click('#refDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('تحلیل گذرا')", timeout=20000)
    assert page.locator('#timeLab').is_visible()
    assert 'خاموش' in page.locator('#alarm').inner_text()
    assert page.locator('.coupleMark').count()==1
    page.click('#nextLesson')
    assert 'تغذیه' in page.locator('#teacherTitle').inner_text()
    page.click('#near')
    page.wait_for_function("document.getElementById('alarm').textContent==='هشدار'", timeout=20000)
    assert 'اضافه‌جریان' in page.locator('#issueList').inner_text()
    page.select_option('#probeA','LD1:0');page.select_option('#probeB','LD1:1')
    assert 'LD1' in page.locator('#scopeStats').inner_text()
    page.locator('#cursorOn').check();page.locator('#scopeCursor').fill('40');assert 'ms' in page.locator('#cursorReadout').inner_text()
    page.click('#compareTarget')
    page.wait_for_function("document.getElementById('compareResult').textContent.includes('بدون فلز:')",timeout=30000)
    assert 'با هدف:' in page.locator('#compareResult').inner_text()
    with page.expect_download() as dl:page.click('#waveCSV')
    assert dl.value.suggested_filename=='waveform.csv'
    page.click('#mode3');page.wait_for_timeout(300)
    assert page.locator('#labels .tag.target').count()==1
    page.click('#mode2');page.click('#rcDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('تحلیل گذرا')",timeout=10000)
    assert 'C1' in page.locator('#scopeStats').inner_text()
    page.click('#pulseDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('تحلیل گذرا')",timeout=10000)
    assert 'L1' in page.locator('#scopeStats').inner_text()
    page.click('#mosfetDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('تحلیل گذرا')",timeout=15000)
    assert 'Q1' in page.locator('#table').inner_text()
    page.click('#advancedOpen')
    page.click('#piRun')
    page.wait_for_function("document.getElementById('piResult').textContent.includes('قله پاسخ القایی')",timeout=10000)
    page.fill('#piDistance','15');page.click('#piRun')
    page.wait_for_function("document.getElementById('piResult').textContent.includes('از آستانه مدل عبور نکرد')",timeout=10000)
    page.locator('[data-adv-tab="vlf"]').click();page.click('#vlfRun')
    page.wait_for_function("document.getElementById('vlfResult').textContent.includes('تغییر فاز')",timeout=10000)
    page.locator('[data-adv-tab="engineering"]').click();page.click('#calcOhm')
    page.wait_for_function("document.getElementById('ohmOut').textContent.includes('9.000')",timeout=10000)
    page.click('#calcCoil')
    assert 'اندوکتانس تقریبی' in page.locator('#coilOut').inner_text()
    page.locator('[data-adv-tab="advice"]').click();page.click('#getAdvice')
    page.wait_for_function("document.getElementById('adviceOut').textContent.includes('پیشنهاد')",timeout=10000)
    page.locator('[data-adv-tab="spice"]').click()
    page.wait_for_function("document.getElementById('spiceStatus').textContent.includes('ngspice')",timeout=10000)
    page.click('#spiceRun')
    page.wait_for_function("document.getElementById('spiceLog').textContent.length>0",timeout=10000)
    page.click('#boardView')
    assert page.locator('#boardCanvas').is_visible()
    page.click('#boardCheck')
    page.wait_for_function("document.getElementById('boardStatus').textContent.length>0",timeout=10000)
    page.locator('[data-adv-tab="coilPhysics"]').click()
    page.wait_for_function("document.getElementById('cpResult').textContent.includes('اندوکتانس هوایی')",timeout=10000)
    page.click('#cpUse')
    page.locator('[data-adv-tab="vlfMulti"]').click();page.click('#vmRun')
    page.wait_for_function("document.getElementById('vmResult').textContent.includes('گروه مدل‌شده')",timeout=10000)
    assert 'غیرآهنی' in page.locator('#vmResult').inner_text()
    page.locator('[data-adv-tab="piAdvanced"]').click();page.click('#paRun')
    page.wait_for_function("document.getElementById('paResult').textContent.includes('وضعیت:')",timeout=10000)
    page.locator('[data-adv-tab="referenceDetector"]').click()
    page.fill('#rdDistance','0.2');page.fill('#rdStep','0.5');page.fill('#rdDuration','0.6');page.click('#rdRun')
    page.wait_for_function("document.getElementById('rdResult').textContent.includes('تغییر فرکانس')",timeout=20000)
    assert 'LED روشن' in page.locator('#rdResult').inner_text()
    page.click('#refDemo')
    page.wait_for_function("document.getElementById('analysisMode').textContent.includes('تحلیل گذرا')",timeout=20000)
    page.locator('[data-adv-tab="pcb"]').click();page.click('#packageAudit')
    page.wait_for_function("document.getElementById('packageAuditResult').textContent.includes('کلکتور')",timeout=10000)
    page.click('#pcbAuto')
    page.wait_for_function("document.getElementById('pcbStatus').textContent.includes('چیدمان ساخته شد')",timeout=15000)
    assert page.locator('#pcbCanvas').is_visible()
    assert 'شبکه‌های بدون مسیر: 0' in page.locator('#pcbStatus').inner_text()
    with page.expect_download() as pcb_dl: page.click('#pcbExport')
    assert pcb_dl.value.suggested_filename.endswith('.zip')
    page.locator('[data-adv-tab="assembly"]').click()
    assert page.locator('#pcb3dCanvas').is_visible()
    assert not errors, errors
    print('UI smoke test: PASS')
    print('Last result:', page.locator('#analysisMode').inner_text(), page.locator('#alarm').inner_text())
    browser.close()
