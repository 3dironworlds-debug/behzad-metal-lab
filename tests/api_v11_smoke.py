import base64,json,pathlib,subprocess,sys,urllib.request,zipfile,io
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,"launcher.py","--no-browser"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=ROOT)
try:
    proc.stdout.readline()
    base=proc.stdout.readline().strip().split("/app/")[0]
    def get(path):
        with urllib.request.urlopen(base+path,timeout=10) as r:return json.loads(r.read())
    cfg=get("/api/config")
    assert len(cfg["parts"])==60
    assert len(cfg["datasheets_by_type"]["lm358n"])==1
    ds=get("/api/datasheet-catalog")
    assert len(ds["records"])==8
    # The default sample is enough to test board API and native KiCad bundle.
    payload=json.dumps({"project":cfg["sample"],"options":{"width_mm":160,"height_mm":120}}).encode()
    def post(path):
        req=urllib.request.Request(base+path,data=payload,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=30) as r:return json.loads(r.read())
    pcb=post("/api/pcb-design")
    assert "preflight_drc" in pcb
    handoff=post("/api/kicad-export")
    raw=base64.b64decode(handoff["data_b64"])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        assert "Behzad_Metal_Lab.kicad_pcb" in names
        assert "Behzad_Metal_Lab.kicad_dru" in names
    print("v1.1 API smoke: PASS")
    print("config, datasheet catalog, PCB preflight and native KiCad ZIP export passed.")
finally:
    proc.terminate();proc.wait(timeout=10)
