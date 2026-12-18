import base64,json,pathlib,re,sys,os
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
from coil_physics import MATERIALS as PHYSICS_MATERIALS

def api(source,path,body):
    try:
        data=json.loads(body) if body else None
        if path=="/api/config":
            result={"parts":PARTS,"materials":{k:v[0] for k,v in MATERIALS.items()},"sample":sample(),"sample_bjt":sample_bjt(),
                    "spice":{"available":False,"message":"ngspice اختیاری"},"packages_by_type":package_config(),
                    "datasheets_by_type":datasheets_by_type(),"datasheet_hints_fa":ds_catalog()["type_hints_fa"],
                    "manufacturer_catalogs_by_type":ds_catalog()["manufacturer_catalogs_by_type"]}
        elif path=="/api/analyze":result=analyze(data)
        elif path=="/api/simulate":result=simulate(data)
        elif path=="/api/dc":result=dc_operating_point(data)
        elif path=="/api/package-audit":result=audit_project(data)
        elif path=="/api/physics-materials":result={k:v["name"] for k,v in PHYSICS_MATERIALS.items()}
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
    page=browser.new_page(viewport={"width":1600,"height":900},accept_downloads=True)
    page.set_default_timeout(30000)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.expose_binding("testApi",api)
    html=(ROOT/"app/index.html").read_text(encoding="utf-8")
    html=re.sub(r'<script src="[^"]+"></script>','',html)
    html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/"app/style.css").read_text(encoding="utf-8")+'</style>')
    page.set_content(html)
    page.evaluate("window.fetch=async (p,o)=>{let r=await window.testApi(p,o?.body||null);return {ok:r.ok,json:async()=>r.data}}")
    for f in ["renderer.js","teacher.js","time_lab.js","main.js","advanced.js","next_lab.js"]:
        page.add_script_tag(content=(ROOT/"app"/f).read_text(encoding="utf-8"))
    page.wait_for_function("document.getElementById('sig').textContent!=='—'",timeout=15000)
    # Compact teaching panel and no unsolicited annotation overlays on initial load.
    assert not page.locator("#teacherPanel").evaluate("e=>e.classList.contains('expanded')")
    assert page.locator("#schematic .mapcall").count()==0
    assert page.locator("#schematic .pintext").count()==0
    assert page.locator("#teacherPanel").evaluate("e=>e.getBoundingClientRect().height") < 150
    # Expand/collapse training details.
    page.click("#teacherExpand")
    assert page.locator("#teacherPanel").evaluate("e=>e.classList.contains('expanded')")
    page.click("#teacherExpand")
    # Add an LCD; full pin names are structured in a collapsed pin-map, not painted over the schematic.
    page.fill("#libSearch","LCD")
    page.locator("#library button:visible").first.click()
    lcd_xy=page.locator('[data-part="LCD1"]').get_attribute("transform")
    assert "translate(800 110)" in lcd_xy, lcd_xy
    assert page.locator("#properties .pinmap-row").count()==16
    assert page.locator("#properties .pinmap-details").evaluate("e=>!e.open")
    assert page.locator("#schematic .pintext").count()==0
    # Pin numbers can be toggled for only the selected component.
    page.click("#pinLabelsToggle")
    assert page.locator("#schematic .pintext").count()==16
    page.click("#pinLabelsToggle")
    assert page.locator("#schematic .pintext").count()==0
    # Educational callouts are explicitly opt-in.
    page.click("#labelToggle")
    assert page.locator("#schematic .mapcall").count()==1
    page.click("#labelToggle")
    assert page.locator("#schematic .mapcall").count()==0
    # No stretched textLength attributes remain on component captions.
    assert page.locator("#schematic .symtext[textLength]").count()==0
    page.click("#zoomFit")
    assert page.locator("#schematic").evaluate("e=>e.style.width==='100%'")
    assert not errors,errors
    preview_path=pathlib.Path(os.environ.get("BEHZAD_UI_PREVIEW",str(ROOT/"tests"/"ui_v12_preview.png")))
    page.screenshot(path=str(preview_path),full_page=True)
    print("v1.2 UI smoke: PASS")
    print("compact teacher panel, optional pin numbers, structured LCD pin map, opt-in callouts, natural Persian labels and fit-to-view passed")
    browser.close()
