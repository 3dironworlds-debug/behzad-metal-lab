import base64,io,json,pathlib,subprocess,sys,urllib.request,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
proc=subprocess.Popen([sys.executable,'launcher.py','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    proc.stdout.readline();base=proc.stdout.readline().strip().split('/app/')[0]
    def call(path,p=None):
        req=urllib.request.Request(base+path,data=None if p is None else json.dumps(p).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=60) as r:return json.loads(r.read())
    p=call('/api/config')['sample_bjt'];ex=call('/api/cad-example');m=call('/api/cad-model',{'id':ex['id']});assert m['triangle_count']>0
    d=call('/api/pcb-design',{'project':p,'options':{'width_mm':100,'height_mm':80}})
    q=next(x for x in p['parts'] if x['type']=='bjt');q['cad_model']={'id':m['id'],'package_id':d['footprints'][q['id']]['id'],'x':0,'y':0,'z':0,'rz':0}
    data={'project':p,'options':{'width_mm':100,'height_mm':80,'placements':d['placements']}}
    assert call('/api/topology-audit',data)['passed'];r=call('/api/linked-export',data);assert not r['manufacturing_ready']
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(r['data_b64']))) as z:
        assert z.testzip() is None and 'models/'+m['id']+'.step' in z.namelist();assert 'Behzad_Metal_Lab.kicad_sch' in z.namelist()
    print('v1.4 real HTTP API PASS: CAD mesh, topology audit, linked KiCad ZIP')
finally:proc.terminate();proc.wait(timeout=10)
