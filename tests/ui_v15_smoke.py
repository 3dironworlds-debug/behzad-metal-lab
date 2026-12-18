import pathlib,sys,subprocess,urllib.request,json,os,re
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,'launcher.py','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
 proc.stdout.readline();base=proc.stdout.readline().strip().split('/app/')[0]
 assert base.startswith('http://127.0.0.1:')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'])
  page=browser.new_page(viewport={'width':1600,'height':1000},accept_downloads=True)
  page.set_default_timeout(12000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  # Browser policy blocks loopback navigation here. Use real HTTP requests through a test-only bridge.
  def bridge(source,path,body):
   try:
    r=urllib.request.urlopen(urllib.request.Request(base+path,data=body.encode() if body else None,headers={'Content-Type':'application/json'}),timeout=45)
   except urllib.error.HTTPError as e:r=e
   return {'ok':r.status==200,'data':json.loads(r.read())}
  page.expose_binding('testApi',bridge)
  html=(ROOT/'app/index.html').read_text(encoding='utf-8');html=re.sub(r'<script src="[^"]+"></script>','',html);html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'app/style.css').read_text(encoding='utf-8')+'</style>')
  page.set_content(html);page.evaluate("() => {window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}}")
  for file in ['renderer.js','teacher.js','time_lab.js','main.js','advanced.js','next_lab.js','soil_ui.js','mechanical_ui.js']:page.add_script_tag(content=(ROOT/'app'/file).read_text(encoding='utf-8'))
  page.wait_for_function("window.BehzadApp && document.getElementById('sig').textContent!=='—'")
  page.click('#soundTest');page.wait_for_function('window.behzadFeedback.get().state === "running"');page.wait_for_function('window.behzadFeedback.get().playing === true');page.wait_for_function('window.behzadFeedback.get().playing === false');print('audio diagnostic state PASS',flush=True)
  page.click('#near');page.wait_for_function("window.behzadFeedback.get().playing === true");page.click('#far');page.wait_for_function("window.behzadFeedback.get().playing === false");print('air circuit feedback PASS',flush=True)
  page.click('#soilOpen');page.wait_for_function("document.getElementById('soilResult').textContent.includes('خاک بدون فلز:')")
  assert 'خاموش' in page.locator('#soilLed').inner_text()
  page.screenshot(path='/mnt/data/Behzad_Metal_Lab_v1.5_SOIL_PREVIEW.png')
  page.fill('#soilDiameter','8');page.click('#soilShallow');page.wait_for_function("document.getElementById('soilLed').classList.contains('lit') && document.getElementById('soilBuzz').classList.contains('lit')")
  assert page.evaluate('window.behzadFeedback.get().playing')
  page.click('#soilBottom');page.wait_for_function("document.getElementById('soilState').textContent.includes('خروجی مدار فعال نشد')")
  assert not page.evaluate('window.behzadFeedback.get().playing')
  page.select_option('#soilProfile','salt');page.wait_for_function("document.getElementById('soilSigma').value==='0.8' && document.getElementById('soilResult').textContent.includes('خاک بدون فلز:')")
  with page.expect_download() as dl:page.click('#soilSave')
  assert dl.value.suggested_filename=='soil_experiment.json'
  page.click('#soilClose');page.click('#bjtDemo');page.wait_for_function("document.getElementById('analysisMode').textContent.includes('DC غیرخطی')")
  page.click('#advancedOpen');page.locator('[data-adv-tab="pcb"]').click();page.fill('#pcbWidth','100');page.fill('#pcbHeight','80');page.click('#pcbAuto');page.wait_for_function("document.getElementById('pcbStatus').textContent.includes('چیدمان ساخته شد')")
  page.click('#deviceOpen');page.wait_for_function("document.getElementById('deviceModel').options.length>0 && document.getElementById('deviceReport').textContent.includes('AABB')")
  page.select_option('#devicePart','Q1');page.fill('#devicePins','{"1":[-1.27,0,-2.8],"2":[0,0,-2.8],"3":[1.27,0,-2.8]}');page.click('#pinsFit');page.wait_for_function("!document.getElementById('pinsApply').disabled")
  page.click('#pinsApply');page.wait_for_function("window.BehzadApp.getProject().parts.find(p=>p.id==='Q1').cad_model.id.length===64")
  for _ in range(3):page.click('#deviceNext')
  page.screenshot(path='/mnt/data/Behzad_Metal_Lab_v1.5_ASSEMBLY_PREVIEW.png')
  with page.expect_download() as dl:page.click('#caseExport')
  assert dl.value.suggested_filename.endswith('.obj')
  with page.expect_download() as dl:page.click('#deviceGuide')
  assert dl.value.suggested_filename.endswith('.html')
  assert not errors, errors
  print('v1.5 browser + bridged actual HTTP API PASS: air audio test, soil LED/buzzer, profiles, data export, mechanical audit, fit/apply, enclosure OBJ, illustrated guide')
  browser.close()
finally:proc.terminate();proc.wait(timeout=10)
