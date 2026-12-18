"""Optional, safe ngspice bridge. No simulator is bundled; execution is opt-in."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

def find_ngspice():
    found=shutil.which("ngspice") or shutil.which("ngspice.exe")
    if found:
        return found
    if os.name=="nt":
        candidates=[
            Path(os.environ.get("ProgramFiles","C:/Program Files"))/"ngspice"/"bin"/"ngspice.exe",
            Path(os.environ.get("ProgramFiles","C:/Program Files"))/"ngspice"/"ngspice.exe",
            Path("C:/Spice64/bin/ngspice.exe"),
            Path("C:/ngspice/bin/ngspice.exe"),
        ]
        for item in candidates:
            if item.is_file():
                return str(item)
    return None

def status():
    exe=find_ngspice()
    return {"available":bool(exe),"executable":exe,
            "message":"ngspice پیدا شد؛ اجرای batch در دسترس است." if exe else
            "ngspice نصب نیست یا در PATH پیدا نشد. خروجی .cir همچنان قابل دانلود و اجرا در نرم‌افزار SPICE خارجی است."}

def run_ngspice(netlist, timeout_s=25):
    if not isinstance(netlist,str) or not netlist.strip() or len(netlist)>500000:
        raise ValueError("نت‌لیست خالی یا بیش از حد بزرگ است.")
    exe=find_ngspice()
    if not exe:
        return {"available":False,"success":False,"message":status()["message"],"log":""}
    # Only a generated, local netlist is written; no shell is used.
    with tempfile.TemporaryDirectory(prefix="behzad_spice_") as tmp:
        path=Path(tmp)/"behzad_lab.cir"
        path.write_text(netlist,encoding="utf-8")
        try:
            proc=subprocess.run([exe,"-b",str(path)],capture_output=True,text=True,
                timeout=timeout_s,check=False,shell=False)
        except subprocess.TimeoutExpired:
            return {"available":True,"success":False,"message":"زمان اجرای ngspice تمام شد؛ گام یا مدت شبیه‌سازی را کاهش دهید.","log":""}
        log=(proc.stdout or "")+"\n"+(proc.stderr or "")
        ok=proc.returncode==0 and "Error" not in log and "error" not in log.lower()
        return {"available":True,"success":ok,"returncode":proc.returncode,
                "message":"ngspice اجرا شد." if ok else "ngspice خطا گزارش کرد؛ گزارش را بررسی کنید.",
                "log":log[-18000:]}
