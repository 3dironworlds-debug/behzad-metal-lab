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
  for file in ['renderer.js','teacher.js','time_lab.js','main.js','advanced.js','next_lab.js','soil_ui.js','mechanical_ui.js','science_ui.js']:page.add_script_tag(content=(ROOT/'app'/file).read_text(encoding='utf-8'))
  page.wait_for_function("window.BehzadApp && document.getElementById('sig').textContent!=='—'")
  page.click('#scienceOpen');page.wait_for_function("document.getElementById('scienceDialog').open")
  page.fill('#sciDepth','0.5');page.fill('#sciHeight','0.2');page.fill('#sciBalance','0.2');page.fill('#sciDiameter','8');page.fill('#sciCount','5');page.click('#sciRun');page.wait_for_function("!document.getElementById('sciExport').disabled")
  assert 'ON / OFF / ON' in page.locator('#sciReport').inner_text()
  page.click('#sciSoundTest');page.wait_for_function('window.behzadFeedback.get().playing === true');page.wait_for_function('window.behzadFeedback.get().playing === false');page.click('#sciPlay');page.wait_for_function("document.getElementById('sciLED').classList.contains('lit')");assert page.evaluate('window.behzadFeedback.get().playing');page.wait_for_function("!document.getElementById('sciLED').classList.contains('lit')")
  with page.expect_download() as dl:page.click('#sciCSV')
  assert dl.value.suggested_filename=='scientific_scan.csv'
  page.locator('[data-sci="field"]').click();page.click('#sciAddRock');page.click('#sciAddLayer');page.click('#sciEqual');page.select_option('#sciMesh','12');page.click('#sciRun');page.wait_for_function("!document.getElementById('sciExport').disabled")
  assert 'همگرایی: بله' in page.locator('#sciReport').inner_text();page.screenshot(path='/mnt/data/Behzad_Metal_Lab_v1.6_FIELD_PREVIEW.png')
  page.locator('[data-sci="eddy"]').click();page.click('#sciRun');page.wait_for_function("!document.getElementById('sciExport').disabled")
  page.locator('[data-sci="compare"]').click();page.click('#sciRun');page.wait_for_function("!document.getElementById('sciExport').disabled")
  page.locator('[data-sci="calibrate"]').click();page.click('#sciRun');page.wait_for_function("!document.getElementById('sciExport').disabled")
  page.click('#sciClose');assert not errors,errors
  print('v1.6 UI: scan animation, output LED/audio, CSV, FEM, eddy, comparison and calibration PASS',flush=True)
  browser.close()
finally:proc.terminate();proc.wait(timeout=10)
