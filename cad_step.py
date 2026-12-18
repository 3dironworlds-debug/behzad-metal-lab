"""Local STEP import: actual OpenCascade tessellation, optional dependency.
Only user-supplied files or our explicitly labelled example are accepted.
"""
import base64, hashlib, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
from threading import BoundedSemaphore
ROOT=Path(__file__).resolve().parent
STORE=ROOT/'cad_models'
MAX_BYTES=12*1024*1024
SLOT=BoundedSemaphore(1)

def interpreter():
    p=ROOT/'.cad_runtime'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    return str(p) if p.is_file() else sys.executable

def status():
    try:
        p=subprocess.run([interpreter(),'-c','import importlib.util; print(int(importlib.util.find_spec("cadquery") is not None))'],capture_output=True,text=True,timeout=8)
        available=p.returncode==0 and p.stdout.strip().endswith('1')
    except (OSError,subprocess.TimeoutExpired): available=False
    return {'available':available,'note_fa':'موتور CAD آماده است.' if available else 'برای وارد کردن STEP فایل install_cad.bat را اجرا کنید. امکانات قبلی به نصب CAD نیاز ندارند.'}

def _key(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9a-f]{64}',value): raise ValueError('شناسه مدل CAD نامعتبر است.')
    return value

def get_model(key):
    key=_key(key)
    for directory in (STORE, ROOT/'assets'/'cad_examples'):
        p=directory/(key+'.json'); s=directory/(key+'.step')
        if p.is_file() and s.is_file():
            raw=s.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=key: raise ValueError('فایل STEP تغییر کرده است.')
            return json.loads(p.read_text(encoding='utf-8')),s
    raise ValueError('مدل STEP در این نصب موجود نیست؛ فایل اصلی را دوباره وارد کنید.')

def import_model(payload):
    name=Path(str(payload.get('filename','')).replace('\\','/')).name[:200]
    if not name.lower().endswith(('.step','.stp')): raise ValueError('فقط فایل STEP/STP پذیرفته می‌شود.')
    try: raw=base64.b64decode(payload['data_b64'],validate=True)
    except Exception: raise ValueError('داده فایل معتبر نیست.')
    if not 0<len(raw)<=MAX_BYTES or not raw.lstrip().startswith(b'ISO-10303-21;'):raise ValueError('فایل STEP معتبر نیست یا بیشتر از ۱۲ مگابایت است.')
    key=hashlib.sha256(raw).hexdigest()
    try: mesh,_=get_model(key);return mesh
    except ValueError: pass
    if not SLOT.acquire(False):raise ValueError('یک مدل دیگر در حال پردازش است.')
    try:
        STORE.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.step'; dest=Path(d)/'mesh.json';src.write_bytes(raw)
            try: run=subprocess.run([interpreter(),str(ROOT/'cad_worker.py'),str(src),str(dest)],capture_output=True,text=True,timeout=75)
            except subprocess.TimeoutExpired:raise ValueError('پردازش CAD بیش از حد طول کشید؛ مدل ساده‌تری انتخاب کنید.')
            except OSError:raise ValueError('موتور CAD اجرا نشد.')
            if run.returncode or not dest.exists():raise ValueError('خواندن STEP ناموفق بود. نصب CAD و سلامت فایل را بررسی کنید. '+run.stderr[-350:])
            mesh=json.loads(dest.read_text(encoding='utf-8'))
            mesh.update(id=key,filename=name,source='user_import',source_fa='فایل واردشده توسط کاربر؛ اصالت سازنده مستقل تأیید نشده است.')
            (STORE/(key+'.step')).write_bytes(raw)
            (STORE/(key+'.json')).write_text(json.dumps(mesh,ensure_ascii=False),encoding='utf-8')
            return mesh
    finally:SLOT.release()

def binding(part, fp=None):
    b=part.get('cad_model')
    if not b:return None
    if not isinstance(b,dict):raise ValueError('نگاشت CAD نامعتبر است.')
    if fp and b.get('package_id')!=fp.get('id'):raise ValueError('بسته قطعه تغییر کرده است؛ مدل CAD را دوباره انتخاب کنید.')
    out={'id':_key(b.get('id')),'package_id':b.get('package_id')}
    for k in ('x','y','z','rz'):
        v=float(b.get(k,0))
        if not math.isfinite(v) or abs(v)>(360 if k=='rz' else 500):raise ValueError('جابجایی یا چرخش CAD نامعتبر است.')
        out[k]=v
    return out
