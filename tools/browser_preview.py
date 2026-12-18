import sys,json,urllib.request,urllib.error,subprocess,pathlib,os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]; out=root/'assets/screenshots';out.mkdir(exist_ok=True)
proc=subprocess.Popen([sys.executable,'launcher.py','--no-browser'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
 proc.stdout.readline(); base=proc.stdout.readline().strip().split('/app/')[0]; print(base,flush=True)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
  for lang in ['fa','en']:
   page=b.new_page(viewport={'width':1700,'height':1050},device_scale_factor=1,accept_downloads=True); page.set_default_timeout(18000); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
   import re,base64
   def bridge(source,path,body):
    req=urllib.request.Request(base+path,data=body.encode() if body else None,headers={'Content-Type':'application/json'})
    try: resp=urllib.request.urlopen(req,timeout=30)
    except urllib.error.HTTPError as e: resp=e
    return {'ok':resp.status==200,'data':json.loads(resp.read())}
   page.expose_binding('testApi',bridge)
   html=(root/'app/index.html').read_text(); files=re.findall(r'<script src="([^"]+)"></script>',html); html=re.sub(r'<script src="[^"]+"></script>','',html);html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'app/style.css').read_text()+'</style>')
   page.set_content(html);page.evaluate("() => {window.fetch=async(p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}}")
   for f in files:
    src=(root/'app'/f).read_text();
    if f=='language.js': src=src.replace("new URLSearchParams(location.search).get('lang')",json.dumps(lang))
    page.add_script_tag(content=src)
   page.wait_for_function('window.BehzadApp && document.getElementById("sig").textContent!=="—"');page.wait_for_timeout(350)
   imgs={str(p.relative_to(root)): 'data:image/'+('webp' if p.suffix=='.webp' else 'png')+';base64,'+base64.b64encode(p.read_bytes()).decode() for p in (root/'assets').rglob('*') if p.suffix in ('.png','.webp') and 'screenshots' not in str(p)}
   page.evaluate("imgs => {for(const i of document.querySelectorAll('img')) {const s=i.getAttribute('src')||'';if(s.startsWith('../')&&imgs[s.slice(3)]) i.src=imgs[s.slice(3)]}}",imgs);page.wait_for_timeout(500)
   assert page.locator('html').get_attribute('lang')==lang
   print(lang,'main',page.locator('#demo').inner_text(),page.locator('#sig').inner_text(),flush=True)
   assert page.locator('#demo').inner_text()==('LC sample circuit' if lang=='en' else 'مدار نمونه LC')
   if lang=='en':
    page.fill('#libSearch','capacitor');assert page.locator('#library button[data-type=capacitor]').is_visible();assert not page.locator('#library button[data-type=battery]').is_visible();page.fill('#libSearch','')
   page.screenshot(path=str(out/f'schematic-{lang}.png'))
   page.click('#discOpen');page.wait_for_function('document.getElementById("discDialog").open && !document.getElementById("discSave").disabled'); print(lang,'disc',page.locator('#discLabel').inner_text(),flush=True)
   page.click('#discMap');page.wait_for_function('!document.getElementById("discCSV").disabled');page.wait_for_timeout(400)
   assert page.locator('#discSlice option').count()>=15
   assert page.locator('#discDialog').get_attribute('dir')==('ltr' if lang=='en' else 'rtl')
   page.screenshot(path=str(out/f'discrimination-{lang}.png'))
   page.select_option('#discChannel','pi');page.select_option('#discSlice',index=8)
   with page.expect_download() as dl: page.click('#discCSV')
   assert dl.value.suggested_filename=='sensitivity.csv'
   page.click('#discClose');page.click('#advancedOpen');page.wait_for_timeout(250); page.locator('#advancedLab').scroll_into_view_if_needed(); page.screenshot(path=str(out/f'advanced-{lang}.png'))
   assert not errors,errors
   print(lang,'browser checks PASS',flush=True);page.close()
  b.close()
finally: proc.terminate();proc.wait(timeout=5)
