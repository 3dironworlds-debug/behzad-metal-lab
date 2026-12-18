import base64,json,pathlib,re,sys
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine import PARTS,MATERIALS,sample,simulate
from advisor import analyze
from dc_solver import sample_bjt,dc_operating_point
from package_library import package_config
from package_audit import audit_project
from datasheet_library import datasheets_by_type,catalog as ds_catalog
from kicad_export import preflight_drc,export_kicad_bundle
from pcb_design import design as pcb_design
from coil_physics import coil_design, MATERIALS as PHYSICS_MATERIALS
def api(source,path,body):
    try:
        data=json.loads(body) if body else None
        if path=="/api/config":
            result={"parts":PARTS,"materials":{k:v[0] for k,v in MATERIALS.items()},"sample":sample(),"sample_bjt":sample_bjt(),
                    "spice":{"available":False,"message":"ngspice اختیاری"},"packages_by_type":package_config(),
                    "datasheets_by_type":datasheets_by_type(),"datasheet_hints_fa":ds_catalog()["type_hints_fa"]}
        elif path=="/api/analyze":result=analyze(data)
        elif path=="/api/simulate":result=simulate(data)
        elif path=="/api/dc":result=dc_operating_point(data)
        elif path=="/api/package-audit":result=audit_project(data)
        elif path=="/api/physics-materials":result={k:v["name"] for k,v in PHYSICS_MATERIALS.items()}
        elif path=="/api/coil-physics":result=coil_design(data)
        elif path=="/api/pcb-design":
            project=data.get("project",data);result=pcb_design(project,data.get("options",{}));result["preflight_drc"]=preflight_drc(result,project)
        elif path=="/api/kicad-export":
            project=data.get("project",data);design=pcb_design(project,data.get("options",{}));drc=preflight_drc(design,project);blob=export_kicad_bundle(design,project,drc)
            result={"filename":"Behzad_Metal_Lab_KiCad_Handoff.zip","data_b64":base64.b64encode(blob).decode("ascii"),"preflight_drc":drc,"routing_complete":design["routing_complete"]}
        else:result={}
        return {"ok":True,"data":result}
    except Exception as e:return {"ok":False,"data":{"error":str(e)}}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1600,"height":1000},accept_downloads=True);page.set_default_timeout(30000)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.expose_binding("testApi",api)
    html=(ROOT/"app/index.html").read_text()
    html=re.sub(r'<script src="[^"]+"></script>','',html)
    html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/"app/style.css").read_text()+'</style>')
    page.set_content(html)
    page.evaluate("window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}")
    for f in ["renderer.js","teacher.js","time_lab.js","main.js","advanced.js","next_lab.js"]:
        page.add_script_tag(content=(ROOT/"app"/f).read_text())
    page.wait_for_function("document.getElementById('sig').textContent!=='—'",timeout=15000)
    page.click("#bjtDemo");page.wait_for_function("document.getElementById('analysisMode').textContent.includes('DC غیرخطی')",timeout=15000)
    page.locator('[data-part="Q1"]').click()
    props=page.locator("#properties").inner_text()
    assert "دیتاشیت رسمی" in props and "BC547B" in props and "onsemi" in props
    assert "onsemi.com" in page.locator("#properties a").first.get_attribute("href")
    page.fill("#libSearch","LM358N");page.locator("#library button:visible").first.click()
    page.wait_for_function("document.getElementById('properties').textContent.includes('LM358N')",timeout=10000)
    assert "خروجی ۱" in page.locator("#properties").inner_text()
    assert "مدل الکتریکی اختصاصی" in page.locator("#properties").inner_text()
    assert page.locator("#pcbAuto").count()==1
    assert page.locator("#pcbExportKicad").count()==1
    assert page.locator("#pcbIssues").count()==1
    assert not errors,errors
    print("v1.1 focused UI smoke: PASS")
    print("Datasheet panel, LM358N component, DRC controls and KiCad export controls passed; API smoke exercises export.")
    browser.close()
