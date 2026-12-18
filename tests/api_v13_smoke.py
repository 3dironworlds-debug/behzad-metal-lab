import json, pathlib, subprocess, sys, time, urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,"launcher.py","--no-browser"],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    header=proc.stdout.readline()
    url=proc.stdout.readline().strip()
    if not url.startswith("http://127.0.0.1:"):
        raise RuntimeError(f"Launcher did not provide localhost URL: {header!r} {url!r}")
    base=url.split("/app/")[0]
    def get(path):
        with urllib.request.urlopen(base+path,timeout=10) as r:return json.loads(r.read())
    def post(path,payload):
        data=json.dumps(payload).encode()
        req=urllib.request.Request(base+path,data=data,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=40) as r:return json.loads(r.read())
    status=get("/api/kicad-cli-status")
    assert "available" in status
    thermal=post("/api/engineering",{"mode":"thermal","voltage_V":0.7,"current_A":0.05,"theta_JA_C_per_W":200,"ambient_C":25,"max_junction_C":150,"rated_power_W":0.5})
    assert abs(thermal["estimated_junction_C"]-32)<1e-8
    project=json.loads((ROOT/"examples/15-PCB-REFERENCE-PROJECT.json").read_text(encoding="utf-8"))
    design=post("/api/pcb-design",{"project":project,"options":{"width_mm":160,"height_mm":120,"track_width_mm":0.7,"clearance_mm":0.35}})
    assert design["routes"]
    currents={net:0.1 for net in sorted({r["net"] for r in design["routes"]})}
    analysis=post("/api/pcb-engineering",{"design":design,"currents":currents,"copper_oz":1,"ambient_C":25,"max_temp_rise_C":10})
    assert analysis["nets"] and "passed" in analysis
    native=post("/api/kicad-native-drc",{"project":project,"options":{"width_mm":160,"height_mm":120,"track_width_mm":0.7,"clearance_mm":0.35}})
    assert "available" in native and "manufacturing_ready" in native and native["manufacturing_ready"] is False
    print("v1.3 API smoke: PASS")
    print(f"KiCad CLI available: {status['available']} | routes: {len(design['routes'])} | trace nets analyzed: {len(analysis['nets'])}")
finally:
    proc.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill()
