import os, pathlib, sys, subprocess, json, urllib.request, re
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,'launcher.py','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    proc.stdout.readline();base=proc.stdout.readline().strip().split('/app/')[0]
    assert base.startswith('http://127.0.0.1:')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1600,'height':1000},accept_downloads=True);page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        # The sandbox blocks Chromium direct localhost navigation; bridge requests to the actual Python server.
        def bridge(source,path,body):
            try:r=urllib.request.urlopen(urllib.request.Request(base+path,data=body.encode() if body else None,headers={'Content-Type':'application/json'}),timeout=15)
            except urllib.error.HTTPError as e:r=e
            return {'ok':r.status==200,'data':json.loads(r.read())}
        page.expose_binding('testApi',bridge)
        html=(ROOT/'app/index.html').read_text(encoding='utf-8');html=re.sub(r'<script src="[^"]+"></script>','',html);html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'app/style.css').read_text(encoding='utf-8')+'</style>');page.set_content(html)
        page.evaluate("() => {window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}}")
        for file in ['renderer.js','teacher.js','time_lab.js','main.js','advanced.js','next_lab.js','soil_ui.js','mechanical_ui.js','science_ui.js','em_ui.js','discrimination_ui.js']:page.add_script_tag(content=(ROOT/'app'/file).read_text(encoding='utf-8'))
        page.wait_for_function('window.BehzadApp && document.getElementById("sig").textContent!=="—"')
        page.click('#discOpen');page.wait_for_function('document.getElementById("discDialog").open && !document.getElementById("discSave").disabled')
        assert 'چند فلز' in page.locator('#discLabel').inner_text()
        assert page.locator('#discCompare > div').count()==3
        page.click('#discMap');page.wait_for_function('!document.getElementById("discCSV").disabled')
        assert page.locator('#discSlice option').count()>=15
        page.locator('#discScene').scroll_into_view_if_needed();page.screenshot(path='/mnt/data/Behzad_Metal_Lab_v1.9_PREVIEW.png')
        page.select_option('#discChannel','pi');page.select_option('#discSlice',index=8)
        with page.expect_download() as dl:page.click('#discCSV')
        assert dl.value.suggested_filename=='sensitivity.csv'
        page.click('#discBottom');page.wait_for_function('!document.getElementById("discSave").disabled')
        assert 'سیگنال ناکافی' in page.locator('#discLabel').inner_text()
        page.click('#discNear');page.click('#discBlind');page.wait_for_function('!document.getElementById("discSave").disabled')
        assert page.locator('#discMaterial').is_disabled()
        page.click('#discShow');assert not page.locator('#discMaterial').is_disabled()
        page.click('#discClose');page.click('#soilOpen');page.wait_for_function('document.getElementById("soilDialog").open && !document.getElementById("soilSave").disabled')
        assert not errors,errors
        print('v1.9 browser via test bridge + actual Python API: PASS')
        browser.close()
finally:
    proc.terminate();proc.wait(timeout=10)
