import pathlib,sys,subprocess,urllib.request,json,re,os
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,'launcher.py','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
 proc.stdout.readline();base=proc.stdout.readline().strip().split('/app/')[0]
 assert base.startswith('http://127.0.0.1:')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'])
  page=browser.new_page(viewport={'width':1600,'height':1000},accept_downloads=True);page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def bridge(source,path,body):
   try:r=urllib.request.urlopen(urllib.request.Request(base+path,data=body.encode() if body else None,headers={'Content-Type':'application/json'}),timeout=45)
   except urllib.error.HTTPError as e:r=e
   return {'ok':r.status==200,'data':json.loads(r.read())}
  page.expose_binding('testApi',bridge)
  html=(ROOT/'app/index.html').read_text(encoding='utf-8');html=re.sub(r'<script src="[^"]+"></script>','',html);html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'app/style.css').read_text(encoding='utf-8')+'</style>');page.set_content(html)
  page.evaluate("() => {window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}}")
  for file in ['renderer.js','teacher.js','time_lab.js','main.js','advanced.js','next_lab.js','soil_ui.js','mechanical_ui.js','science_ui.js','em_ui.js']:page.add_script_tag(content=(ROOT/'app'/file).read_text(encoding='utf-8'))
  page.wait_for_function("window.BehzadApp && document.getElementById('sig').textContent!=='—'")
  page.click('#emOpen');page.wait_for_function("document.getElementById('emDialog').open")
  assert 'NumPy' in page.locator('#emStatus').inner_text()
  page.click('#emNear');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled")
  assert page.locator('#emLED').evaluate("el=>el.classList.contains('lit')")
  assert page.locator('#emBuzz').evaluate("el=>el.classList.contains('lit')")
  page.click('#emSound');page.wait_for_function('window.behzadFeedback.get().playing === true');page.wait_for_timeout(800)
  page.select_option('#emView','currents');page.screenshot(path=os.environ.get('EM_PREVIEW','/tmp/em17_preview.png'))
  page.click('#emDeep');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled")
  assert not page.locator('#emLED').evaluate("el=>el.classList.contains('lit')")
  assert not page.evaluate('window.behzadFeedback.get().playing')
  page.click('#emNear');page.select_option('#emMode','map');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled");page.click('#emPlay');page.wait_for_function("document.getElementById('emLED').classList.contains('lit')",timeout=18000);assert page.evaluate('window.behzadFeedback.get().playing')
  page.click('#emPlay');assert not page.evaluate('window.behzadFeedback.get().playing')
  with page.expect_download() as dl:page.click('#emCSV')
  assert dl.value.suggested_filename=='em17_map.csv'
  page.screenshot(path=os.environ.get('EM_MAP_PREVIEW','/tmp/em17_map.png'))
  page.select_option('#emMode','volume');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled");assert page.locator('#emSlice option').count()==3;page.select_option('#emSlice','2');assert not page.locator('#emLED').evaluate("el=>el.classList.contains('lit')")
  page.select_option('#emMode','convergence');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled");assert 'اختلاف نسبی' in page.locator('#emReport').inner_text()
  page.select_option('#emMode','validate');page.click('#emRun');page.wait_for_function("!document.getElementById('emJSON').disabled");assert 'RMSE آزمون مستقل' in page.locator('#emMetrics').inner_text()
  page.click('#emClose');assert not errors,errors
  print('v1.7 UI: real HTTP bridge, volume currents, near/deep LED, audio command, scan, CSV, depth slices, convergence and holdout PASS',flush=True);browser.close()
finally:proc.terminate();proc.wait(timeout=10)
