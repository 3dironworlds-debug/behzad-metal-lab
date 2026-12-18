"""Optional native KiCad CLI integration. KiCad is never bundled or installed by this app."""
import glob
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

DOC_URL = "https://docs.kicad.org/10.0/en/cli/cli.html"


def find_kicad_cli(explicit=None):
    candidates = []
    if explicit:
        candidates.append(str(explicit))
    env_path = os.environ.get("KICAD_CLI_PATH")
    if env_path:
        candidates.append(env_path.strip().strip('"'))
    for name in ("kicad-cli", "kicad-cli.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    system = platform.system().lower()
    if system == "windows":
        roots = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")]
        for root in filter(None, roots):
            candidates.extend(glob.glob(os.path.join(root, "KiCad", "*", "bin", "kicad-cli.exe")))
            candidates.extend(glob.glob(os.path.join(root, "Programs", "KiCad", "*", "bin", "kicad-cli.exe")))
    elif system == "darwin":
        candidates.extend([
            "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
            "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli.app/Contents/MacOS/kicad-cli",
        ])
    else:
        candidates.extend(["/usr/bin/kicad-cli", "/usr/local/bin/kicad-cli", "/snap/bin/kicad-cli"])
    seen = set()
    for item in candidates:
        if not item:
            continue
        candidate = os.path.abspath(os.path.expandvars(os.path.expanduser(item)))
        if candidate in seen:
            continue
        seen.add(candidate)
        if os.path.isfile(candidate) and (os.name == "nt" or os.access(candidate, os.X_OK)):
            return candidate
        if shutil.which(item):
            return shutil.which(item)
    return None


def status():
    path = find_kicad_cli()
    if not path:
        return {
            "available": False, "path": None, "version": None,
            "message_fa": "kicad-cli پیدا نشد. برای DRC بومی، KiCad را نصب کنید یا مسیر kicad-cli را به PATH اضافه کنید؛ برنامه چیزی را خودکار نصب نمی‌کند.",
            "docs_url": DOC_URL,
        }
    try:
        proc = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=8)
        version = (proc.stdout or proc.stderr).strip()[:160]
        if proc.returncode != 0:
            version = version or f"exit={proc.returncode}"
    except Exception as exc:
        version = f"نسخه قابل خواندن نیست: {exc}"
    return {"available": True, "path": path, "version": version,
            "message_fa": "KiCad CLI پیدا شد؛ امکان اجرای DRC بومی وجود دارد.", "docs_url": DOC_URL}


def run_native_drc(board_text, rules_text=None, executable=None, timeout_s=120):
    """Run KiCad's actual PCB DRC. Returns unavailable/error states explicitly."""
    if executable:
        explicit = shutil.which(str(executable)) or (str(executable) if os.path.isfile(str(executable)) else None)
        executable = explicit
    else:
        executable = find_kicad_cli()
    if not executable:
        return {"available": False, "executed": False, "passed": False,
                "message_fa": "kicad-cli نصب/قابل‌شناسایی نیست؛ DRC بومی اجرا نشد.",
                "docs_url": DOC_URL}
    with tempfile.TemporaryDirectory(prefix="behzad_kicad_drc_") as td:
        root = Path(td)
        board = root / "Behzad_Metal_Lab.kicad_pcb"
        report = root / "Behzad_Metal_Lab_DRC.json"
        board.write_text(board_text, encoding="utf-8")
        if rules_text:
            (root / "Behzad_Metal_Lab.kicad_dru").write_text(rules_text, encoding="utf-8")
        cmd = [executable, "pcb", "drc", "--format", "json", "--severity-all",
               "--all-track-errors", "--exit-code-violations", "--output", str(report), str(board)]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s, cwd=td)
        except subprocess.TimeoutExpired:
            return {"available": True, "executed": False, "passed": False,
                    "message_fa": f"اجرای DRC پس از {timeout_s} ثانیه متوقف شد.",
                    "command": cmd[:-1] + ["<board>"]}
        except OSError as exc:
            return {"available": True, "executed": False, "passed": False,
                    "message_fa": f"اجرای kicad-cli ناموفق بود: {exc}", "command": cmd[:-1] + ["<board>"]}
        raw = report.read_text(encoding="utf-8", errors="replace") if report.exists() else ""
        parsed = None
        if raw:
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
        if proc.returncode not in (0, 5):
            return {"available": True, "executed": True, "passed": False,
                    "return_code": proc.returncode,
                    "message_fa": "KiCad نتوانست DRC را کامل اجرا کند؛ گزارش خطای ابزار را بررسی کنید.",
                    "stdout": (proc.stdout or "")[-4000:], "stderr": (proc.stderr or "")[-6000:],
                    "report_text": raw[:30000], "report_json": parsed, "docs_url": DOC_URL}
        violations = []
        has_violation_lists = False
        if isinstance(parsed, dict):
            for key in ("violations", "unconnected_items"):
                value = parsed.get(key)
                if isinstance(value, list):
                    has_violation_lists = True
                    violations.extend(value)
        # Do not infer a clean board if the tool did not produce a machine-readable report.
        if parsed is None and not raw:
            return {"available": True, "executed": True, "passed": False,
                    "return_code": proc.returncode,
                    "message_fa": "KiCad اجرا شد اما فایل گزارش JSON تولید نشد؛ نتیجه قابل تأیید نیست.",
                    "stdout": (proc.stdout or "")[-4000:], "stderr": (proc.stderr or "")[-6000:],
                    "docs_url": DOC_URL}
        passed = proc.returncode == 0 and (len(violations) == 0 if has_violation_lists else True)
        return {
            "available": True, "executed": True, "passed": passed,
            "return_code": proc.returncode,
            "violation_count": len(violations) if has_violation_lists else None,
            "message_fa": "DRC بومی KiCad بدون تخلف گزارش‌شده پایان یافت." if passed else "KiCad تخلف یا مورد حل‌نشده گزارش کرده است؛ جزئیات را بررسی کنید.",
            "report_json": parsed,
            "report_text": raw[:30000] if not parsed else None,
            "stdout": (proc.stdout or "")[-4000:],
            "stderr": (proc.stderr or "")[-4000:],
            "docs_url": DOC_URL,
        }
