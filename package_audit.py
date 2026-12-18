"""Physical package and pin-number audit, separate from electrical simulation."""
from collections import defaultdict
from engine import PARTS
from package_library import audit_package, package_for


def audit_project(project):
    parts = project.get("parts", [])
    by_id = {p["id"]: p for p in parts}
    if len(by_id) != len(parts):
        raise ValueError("شناسه قطعات تکراری است؛ بررسی پایه‌های فیزیکی متوقف شد.")
    connected = defaultdict(list)
    connected_parts = defaultdict(list)
    for w in project.get("wires", []):
        a, b = by_id.get(w.get("a")), by_id.get(w.get("b"))
        if a is None or b is None:
            raise ValueError("سیم به قطعه ناموجود متصل است.")
        if not (0 <= int(w["pa"]) < len(PARTS[a["type"]]["pins"]) and 0 <= int(w["pb"]) < len(PARTS[b["type"]]["pins"])):
            raise ValueError("شماره پایه در اتصال نامعتبر است.")
        connected[(a["id"], int(w["pa"]))].append((b["id"], int(w["pb"])))
        connected[(b["id"], int(w["pb"]))].append((a["id"], int(w["pa"])))
    reports = []
    all_issues = []
    for part in parts:
        logical = PARTS[part["type"]].get("pins_fa", PARTS[part["type"]]["pins"])
        audit = audit_package(part, logical)
        profile = audit["profile"]
        rows = []
        for row in audit["pin_rows"]:
            logical_index = row["logical_index"]
            other = []
            for other_id, other_pin in connected[(part["id"], logical_index)]:
                other_meta = PARTS[by_id[other_id]["type"]]
                other_name = other_meta.get("name_fa", other_meta["name"])
                other_pin_name = other_meta.get("pins_fa", other_meta["pins"])[other_pin]
                other.append(f"{other_name} {other_id} ({other_pin_name})")
            rows.append({**row, "connected_to": other})
        issues = list(audit["issues"])
        if part["type"] == "timer555" and len(logical) == 8:
            if not connected[(part["id"], 0)]:
                issues.append({"level": "warning", "code": "ne555_gnd_open", "message": f"تایمر {part['id']}: پایه ۱ (زمین) آزاد است."})
            if not connected[(part["id"], 7)]:
                issues.append({"level": "warning", "code": "ne555_vcc_open", "message": f"تایمر {part['id']}: پایه ۸ (تغذیه مثبت) آزاد است."})
        if part["type"] in ("lm358n", "lm393p") and len(logical) == 8:
            if not connected[(part["id"], 3)]:
                issues.append({"level": "warning", "code": "dual_ic_vminus_open", "message": f"{part['id']}: پایه فیزیکی ۴ (تغذیه منفی / زمین) آزاد است."})
            if not connected[(part["id"], 7)]:
                issues.append({"level": "warning", "code": "dual_ic_vplus_open", "message": f"{part['id']}: پایه فیزیکی ۸ (تغذیه مثبت) آزاد است."})
        if part["type"] == "lm393p" and len(logical) == 8:
            for out_idx in (0, 6):
                has_resistor = any(other.get("type") == "resistor"
                                   for other in connected_parts[(part["id"], out_idx)])
                if connected[(part["id"], out_idx)] and not has_resistor:
                    issues.append({"level": "warning", "code": "lm393_pullup_check",
                                   "message": f"{part['id']}: خروجی کلکتور باز پایه {out_idx+1} مقاومت متصل ندارد؛ وجود مقاومت بالاکش به VCC را بررسی کنید."})
        if part["type"] == "regulator7805":
            for idx, label in ((0,"ورودی"),(1,"زمین"),(2,"خروجی ۵ ولت")):
                if not connected[(part["id"], idx)]:
                    issues.append({"level": "warning", "code": "regulator_pin_open", "message": f"{part['id']}: پایه {idx+1} ({label}) آزاد است."})
        if part["type"] in ("bjt", "pnp"):
            if not connected[(part["id"], 0)]:
                issues.append({"level": "warning", "code": "bjt_base_open", "message": f"ترانزیستور {part['id']}: پایه بیس به هیچ گرهی وصل نیست."})
            if not connected[(part["id"], 1)]:
                issues.append({"level": "warning", "code": "bjt_collector_open", "message": f"ترانزیستور {part['id']}: پایه کلکتور به هیچ گرهی وصل نیست."})
            if not connected[(part["id"], 2)]:
                issues.append({"level": "warning", "code": "bjt_emitter_open", "message": f"ترانزیستور {part['id']}: پایه امیتر به هیچ گرهی وصل نیست."})
        if audit.get("auxiliary_contacts") and not profile.get("tab_verified", True):
            issues.append({"level": "warning", "code": "tab_contact_unverified",
                           "message": f"{part['id']}: اتصال الکتریکی زبانه فلزی این بسته هنوز تأیید نشده است؛ پیش از PCB/هیت‌سینک دیتاشیت و قطعه واقعی را بررسی کنید."})
        report = {"ref": part["id"], "component_name_fa": PARTS[part["type"]].get("name_fa", PARTS[part["type"]]["name"]),
                  "package_id": profile["id"], "package_name_fa": profile["name_fa"],
                  "package_name": profile["package_name"], "verified": profile.get("verified", False),
                  "pinout_verified": profile.get("pinout_verified", False), "tab_verified": profile.get("tab_verified", True), "pin_number_kind": profile.get("pin_number_kind", "generic_terminal"), "dimensions_mm": {
                      "body_width": profile.get("body_w"), "body_depth": profile.get("body_h"),
                      "body_height": profile.get("body_height_mm"), "lead_pitch": profile.get("lead_pitch_mm")},
                  "pin_rows": rows, "auxiliary_contacts": audit.get("auxiliary_contacts", []), "source": profile.get("source"),
                  "source_note_fa": profile.get("source_note_fa"), "caveat_fa": profile.get("caveat_fa"),
                  "issues": issues}
        reports.append(report)
        all_issues.extend({**x, "parts": [part["id"]]} for x in issues)
    return {"parts": reports, "issues": all_issues,
             "verified_profiles": sum(1 for x in reports if x["verified"] and x["pinout_verified"] and (x["tab_verified"] or not x["auxiliary_contacts"])),
            "unverified_profiles": sum(1 for x in reports if not (x["verified"] and x["pinout_verified"] and (x["tab_verified"] or not x["auxiliary_contacts"]))),
            "note": "این بررسی، نگاشت منطقی شماتیک به شماره پایه فیزیکی بسته انتخاب‌شده را کنترل می‌کند. قطعات عمومی تا زمان تعیین شماره‌قطعه و دیتاشیت، تأییدشده محسوب نمی‌شوند."}
