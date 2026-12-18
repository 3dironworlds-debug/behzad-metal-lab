"""Full reference three-BJT detector study using the existing transient MNA solver.

This is a lumped, educational transistor-level approximation. It does not claim
FEM accuracy, vendor SPICE fidelity, or a calibrated real-world detection range.
"""
import copy
from transient import reference_detector, transient
from engine import number


def _metrics(result):
    coil = result.get("coil") or {}
    traces = result.get("traces", {})
    transistors = {}
    for ident in ("T1", "T2", "T3"):
        row = {}
        for idx, label in enumerate(("بیس", "کلکتور", "امیتر")):
            seq = traces.get(f"{ident}:{idx}", [])
            if seq:
                row[label] = {"mean_V": sum(seq)/len(seq), "pp_V": max(seq)-min(seq)}
        transistors[ident] = row
    return {
        "coil_frequency_Hz": coil.get("frequency_Hz"),
        "coil_voltage_pp_V": coil.get("pp_V"),
        "target_equivalent": coil.get("target"),
        "transistors": transistors,
        "leds": result.get("leds", {}), "buzzers": result.get("buzzers", {}),
        "warnings": result.get("warnings", []), "steps": result.get("steps"),
        "max_residual": result.get("max_residual")
    }


def study(payload):
    p = reference_detector()
    target = p["target"]
    target.update({
        "material": payload.get("material", "copper"),
        "diameter": number(payload.get("diameter_cm", 3.0), .2, 40),
        "distance": number(payload.get("distance_cm", 2.0), .2, 100),
        "offset": number(payload.get("offset_cm", 0.0), 0, 100),
        "tilt": number(payload.get("tilt_deg", 0.0), 0, 90)
    })
    if target["material"] not in ("copper", "aluminum", "gold", "silver", "steel", "iron", "plastic"):
        raise ValueError("جنس هدف نامعتبر است.")
    thickness = number(payload.get("thickness_mm", .5), .05, 20)
    p["target"]["thickness_mm"] = thickness
    l1 = next(q for q in p["parts"] if q["id"] == "L1")
    l1["value"] = number(payload.get("coil_L_uH", l1["value"]), 5, 10000)
    l1["esr"] = number(payload.get("coil_R_ohm", l1["esr"]), .03, 100)
    l1["radius"] = number(payload.get("coil_radius_cm", l1["radius"]), .2, 30)
    p["couplings"][0]["k"] = number(payload.get("coil_coupling_k", p["couplings"][0]["k"]), .01, .99)
    p["transient"] = {
        "duration_ms": number(payload.get("duration_ms", 1.2), .1, 3.0),
        "step_us": number(payload.get("step_us", .25), .05, 2.0),
        "ramp_us": number(payload.get("ramp_us", 30), 0, 500)
    }
    max_steps = int(p["transient"]["duration_ms"] * 1000 / p["transient"]["step_us"])
    if max_steps > 12000:
        raise ValueError("تعداد گام‌ها از حد حل‌گر بیشتر است؛ گام زمانی را افزایش دهید یا مدت را کاهش دهید.")
    threshold = number(payload.get("frequency_threshold_Hz", 250), 1, 100000)
    baseline = copy.deepcopy(p)
    baseline["target"]["material"] = "plastic"
    base_result = transient(baseline)
    target_result = transient(p)
    b = _metrics(base_result)
    t = _metrics(target_result)
    f0, f1 = b["coil_frequency_Hz"], t["coil_frequency_Hz"]
    delta_f = None if f0 is None or f1 is None else f1-f0
    pp0, pp1 = b["coil_voltage_pp_V"], t["coil_voltage_pp_V"]
    delta_pp = None if pp0 is None or pp1 is None else pp1-pp0
    # This is an explicit user-set model threshold, not an actual hardware guarantee.
    model_signal = delta_f is not None and abs(delta_f) >= threshold
    actual_led = any(v.get("on") for v in t["leds"].values())
    actual_buzzer = any(v.get("on") for v in t["buzzers"].values())
    warnings = []
    if not actual_led and not actual_buzzer and model_signal:
        warnings.append("امضای فرکانسی از آستانه مدل عبور کرده، اما خروجی LED و بیزر مدار مرجع فعال نشده است؛ زنجیره آشکارساز/بایاس هنوز باید تنظیم شود.")
    if target["material"] == "steel" or target["material"] == "iron":
        warnings.append("مدل آهن و فولاد از حلقه معادل با نفوذپذیری مؤثر استفاده می‌کند؛ رفتار مغناطیسی و پسماند واقعی به‌طور کامل حل نمی‌شود.")
    warnings.append("مدل هدف یک حلقه رسانای معادل است؛ شکل سه‌بعدی، شکاف‌ها، لایه‌ها و اثر خاک با FEM حل نشده‌اند.")
    return {
        "baseline": b, "target": t,
        "delta_frequency_Hz": delta_f, "delta_frequency_percent": None if f0 in (None, 0) or delta_f is None else 100*delta_f/f0,
        "delta_coil_voltage_pp_V": delta_pp,
        "frequency_threshold_Hz": threshold, "model_signal_above_threshold": model_signal,
        "actual_led_on": actual_led, "actual_buzzer_on": actual_buzzer,
        "warnings": warnings,
        "explanation": "حل گذرای مدار مرجع سه‌ترانزیستوری با MNA، مدل BJT غیرخطی آموزشی و حلقه هدف کوپل‌شده انجام شد. پاسخ بدون هدف و با هدف جداگانه حل شده است.",
        "limitations": "این مدل برای مقایسه طراحی و یادگیری است؛ خروجی آستانه فرکانسی، برد واقعی تشخیص نیست. مدل‌های ترانزیستور و حلقه هدف باید با دیتاشیت، اندازه‌گیری LCR/اسیلوسکوپ و آزمون فیزیکی کالیبره شوند."
    }
