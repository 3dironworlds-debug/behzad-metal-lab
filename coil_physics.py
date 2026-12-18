"""Improved lumped-parameter coil and target physics models.

Models are analytical engineering estimates, not FEM or calibrated instrument models.
"""
import math
from engine import number

MU0 = 4.0 * math.pi * 1e-7
RHO_CU_20 = 1.724e-8
ALPHA_CU = 0.00393

MATERIALS = {
    "copper": {"name": "مس", "rho": 1.68e-8, "mu_r": 1.0, "group": "nonferrous"},
    "aluminum": {"name": "آلومینیوم", "rho": 2.82e-8, "mu_r": 1.0, "group": "nonferrous"},
    "gold": {"name": "طلا", "rho": 2.44e-8, "mu_r": 1.0, "group": "nonferrous"},
    "silver": {"name": "نقره", "rho": 1.59e-8, "mu_r": 1.0, "group": "nonferrous"},
    "brass": {"name": "برنج", "rho": 6.5e-8, "mu_r": 1.0, "group": "nonferrous"},
    "steel": {"name": "فولاد", "rho": 1.5e-7, "mu_r": 8.0, "group": "ferrous"},
    "iron": {"name": "آهن", "rho": 1.0e-7, "mu_r": 20.0, "group": "ferrous"},
    "plastic": {"name": "پلاستیک", "rho": None, "mu_r": 1.0, "group": "nonconductive"},
}


def _elliptic_ke(m, intervals=240):
    """Complete elliptic integrals K(m), E(m) by Simpson integration."""
    m = min(0.999999, max(0.0, float(m)))
    if m < 1e-12:
        return math.pi / 2.0, math.pi / 2.0
    n = intervals if intervals % 2 == 0 else intervals + 1
    h = (math.pi / 2.0) / n
    sk = se = 0.0
    for i in range(n + 1):
        phi = i * h
        q = max(1e-14, 1.0 - m * math.sin(phi) ** 2)
        fk, fe = 1.0 / math.sqrt(q), math.sqrt(q)
        weight = 1 if i in (0, n) else (4 if i % 2 else 2)
        sk += weight * fk
        se += weight * fe
    return sk * h / 3.0, se * h / 3.0


def mutual_inductance_coaxial(a_m, b_m, z_m, turns_primary=1.0, turns_secondary=1.0,
                               wire_radius_m=0.00025):
    """Mutual inductance of coaxial circular filament loops, regularized by wire radius."""
    a = max(1e-5, float(a_m)); b = max(1e-5, float(b_m))
    z = math.sqrt(max(0.0, float(z_m)) ** 2 + max(1e-5, wire_radius_m) ** 2)
    m = 4.0 * a * b / ((a + b) ** 2 + z ** 2)
    m = min(0.999999, max(1e-12, m))
    k = math.sqrt(m)
    K, E = _elliptic_ke(m)
    single = MU0 * math.sqrt(a * b) / k * ((2.0 - m) * K - 2.0 * E)
    return max(0.0, single * turns_primary * turns_secondary)


def target_loop(material, diameter_cm, thickness_mm, frequency_hz=20000.0,
                effective_mu_r=None):
    if material not in MATERIALS:
        raise ValueError("جنس هدف نامعتبر است.")
    mat = MATERIALS[material]
    if mat["rho"] is None:
        return None
    d = number(diameter_cm, 0.2, 60.0) * 0.01
    thick = number(thickness_mm, 0.05, 20.0) * 0.001
    radius = d * 0.36
    radial_width = max(0.0004, d * 0.22)
    skin = math.sqrt(2.0 * mat["rho"] / (2.0 * math.pi * frequency_hz * MU0)) if frequency_hz > 0 else thick
    effective_thickness = min(thick, max(0.00005, skin))
    area = radial_width * effective_thickness
    path = 2.0 * math.pi * radius
    resistance = mat["rho"] * path / area
    conductor_radius = math.sqrt(area / math.pi)
    inductance = MU0 * radius * max(0.25, math.log(max(1.01, 8.0 * radius / conductor_radius)) - 2.0)
    mu_r = float(effective_mu_r if effective_mu_r is not None else mat["mu_r"])
    # Effective permeability is a deliberately bounded lumped approximation.
    mu_factor = min(8.0, max(1.0, mu_r))
    inductance *= mu_factor
    return {"radius_m": radius, "R_ohm": resistance, "L_H": inductance,
            "mu_r_effective": mu_factor, "skin_depth_mm": skin * 1000.0,
            "effective_thickness_mm": effective_thickness * 1000.0}


def coil_design(payload):
    geometry = payload.get("geometry", "flat")
    turns = int(number(payload.get("turns", 120), 1, 5000))
    wire_mm = number(payload.get("wire_diameter_mm", 0.3), 0.05, 5.0)
    spacing_mm = number(payload.get("spacing_mm", 0.05), 0.0, 5.0)
    pitch_m = (wire_mm + spacing_mm) * 0.001
    wire_radius = wire_mm * 0.0005
    temperature = number(payload.get("temperature_C", 20.0), -40.0, 180.0)
    current = number(payload.get("current_A", 0.1), 0.0, 30.0)
    frequency = number(payload.get("frequency_Hz", 20000.0), 1.0, 2e6)
    core_mu = number(payload.get("effective_core_mu_r", 1.0), 1.0, 50.0)
    warnings = []
    if geometry == "flat":
        din = number(payload.get("inner_diameter_cm", 1.5), 0.1, 100.0) * 0.01
        dout = number(payload.get("outer_diameter_cm", 12.0), din * 100 + 0.01, 150.0) * 0.01
        rin, rout = din / 2.0, dout / 2.0
        radial_span = max(0.0, rout - rin)
        if (turns - 1) * pitch_m > radial_span:
            warnings.append("تعداد دورها با قطر خارجی و گام سیم انتخاب‌شده سازگار نیست؛ سیم‌پیچ از محدوده هندسی خارج می‌شود.")
        r_avg = (rin + rout) / 2.0
        r_avg_in, width_in = r_avg / 0.0254, radial_span / 0.0254
        L_air_uH = (r_avg_in ** 2 * turns ** 2) / max(1e-9, 8.0 * r_avg_in + 11.0 * width_in)
        radii = [rin + (i + 0.5) * radial_span / max(1, turns) for i in range(turns)]
        wire_length = sum(2.0 * math.pi * r for r in radii)
        mean_radius = r_avg
        axial_length = wire_mm * 0.001
        radial_depth = radial_span
        footprint_diameter = dout
    elif geometry == "solenoid":
        diameter = number(payload.get("diameter_cm", 1.0), 0.1, 100.0) * 0.01
        length = number(payload.get("length_cm", 3.0), 0.1, 200.0) * 0.01
        radius = diameter / 2.0
        turns_per_layer = max(1, int(length / max(pitch_m, 1e-6)))
        layers = int(math.ceil(turns / turns_per_layer))
        radial_depth = layers * pitch_m
        mean_radius = radius + radial_depth / 2.0
        a_in, l_in, c_in = mean_radius / .0254, length / .0254, radial_depth / .0254
        L_air_uH = 0.8 * a_in * a_in * turns * turns / max(1e-9, 6*a_in + 9*l_in + 10*c_in)
        remaining = turns
        wire_length = 0.0
        for layer in range(layers):
            n_layer = min(turns_per_layer, remaining)
            r_layer = radius + (layer + 0.5) * pitch_m
            wire_length += math.sqrt((2.0 * math.pi * r_layer * n_layer) ** 2 + length ** 2)
            remaining -= n_layer
        axial_length = length
        footprint_diameter = 2.0 * (radius + radial_depth)
    else:
        raise ValueError("هندسه کویل باید flat یا solenoid باشد.")

    core_factor = min(4.0, 1.0 + 0.08 * (core_mu - 1.0))
    inductance_H = L_air_uH * core_factor * 1e-6
    rho = RHO_CU_20 * (1.0 + ALPHA_CU * (temperature - 20.0))
    conductor_area = math.pi * wire_radius ** 2
    rdc = rho * wire_length / conductor_area
    skin_depth = math.sqrt(rho / (math.pi * frequency * MU0))
    skin_factor = max(1.0, wire_radius / max(2.0 * skin_depth, 1e-12))
    rac = rdc * skin_factor
    omega = 2.0 * math.pi * frequency
    q = omega * inductance_H / max(rac, 1e-12)
    if geometry == "flat":
        b_center = MU0 * turns * current / max(2.0 * mean_radius, 1e-9)
    else:
        b_center = MU0 * turns * current / math.sqrt(axial_length ** 2 + 4.0 * mean_radius ** 2)
    cap_nf = number(payload.get("capacitance_nF", 0.0), 0.0, 1e9)
    resonance = None if cap_nf <= 0 else 1.0 / (2.0 * math.pi * math.sqrt(inductance_H * cap_nf * 1e-9))
    voltage_drop = current * rac
    copper_loss = current * current * rac
    return {
        "geometry": geometry, "turns": turns, "wire_length_m": wire_length,
        "inductance_air_uH": L_air_uH, "inductance_uH": inductance_H * 1e6,
        "core_factor_estimate": core_factor, "resistance_dc_ohm": rdc,
        "resistance_ac_ohm": rac, "skin_depth_mm": skin_depth * 1000.0,
        "skin_factor_estimate": skin_factor, "quality_factor_Q": q,
        "field_center_mT": b_center * 1000.0, "current_A": current,
        "voltage_drop_V": voltage_drop, "copper_loss_W": copper_loss,
        "resonance_Hz": resonance, "mean_radius_cm": mean_radius * 100.0,
        "footprint_diameter_cm": footprint_diameter * 100.0,
        "radial_depth_mm": radial_depth * 1000.0, "warnings": warnings,
        "explanation": "اندوکتانس با فرمول Wheeler، مقاومت DC با مقاومت ویژه مس و تصحیح دمایی، و اثر پوستی با تقریب ساده محاسبه شده است. اثر مجاورت دورها، هسته واقعی، ظرفیت پراکنده و تلفات هسته به‌طور کامل مدل نشده‌اند.",
        "limitations": "این مدل تحلیلی lumped-parameter است؛ برای کویل نهایی باید L، R و Q با LCR متر در فرکانس کاری اندازه‌گیری و با نتیجه مدل مقایسه شوند."
    }


def _loop_signature(material, payload, frequency, coil_L, coil_R, coil_radius, coil_turns):
    loop = target_loop(material, payload["diameter_cm"], payload["thickness_mm"], frequency)
    if loop is None:
        return {"phase_deg": 0.0, "amplitude_percent": 0.0, "current_mA": 0.0,
                "k": 0.0, "reflected_R_ohm": 0.0, "reflected_X_ohm": 0.0}
    target_radius = loop["radius_m"]
    distance = payload["distance_cm"] * 0.01
    offset = payload.get("offset_cm", 0.0) * 0.01
    tilt = math.radians(payload.get("tilt_deg", 0.0))
    z_eff = math.sqrt(distance * distance + offset * offset)
    z_eff = max(z_eff, 0.0005)
    m_single = mutual_inductance_coaxial(coil_radius, target_radius, z_eff,
                                          turns_primary=coil_turns,
                                          wire_radius_m=payload.get("wire_radius_m", .00015))
    m_total = m_single * max(0.0, math.cos(tilt))
    l1 = coil_L
    l2 = loop["L_H"]
    coupling = min(.98, m_total / max(1e-15, math.sqrt(l1 * l2)))
    # Preserve the calculated mutual inductance while enforcing a passive coupled system.
    m_total = coupling * math.sqrt(l1 * l2)
    w = 2.0 * math.pi * frequency
    z1 = complex(coil_R, w * l1)
    z2 = complex(loop["R_ohm"], w * l2)
    reflected = (w * m_total) ** 2 / z2
    z_loaded = z1 + reflected
    i0 = 1.0 / z1
    i1 = 1.0 / z_loaded
    phase0 = math.degrees(math.atan2(i0.imag, i0.real))
    phase1 = math.degrees(math.atan2(i1.imag, i1.real))
    return {"phase_deg": phase1 - phase0,
            "amplitude_percent": (abs(i1) - abs(i0)) / max(abs(i0), 1e-15) * 100.0,
            "current_mA": abs(i1) * 1000.0, "k": coupling,
            "reflected_R_ohm": reflected.real, "reflected_X_ohm": reflected.imag,
            "target_R_ohm": loop["R_ohm"], "target_L_uH": loop["L_H"] * 1e6}


def vlf_multi(payload):
    frequencies = payload.get("frequencies_Hz", [5000, 10000, 20000, 40000, 80000])
    if not isinstance(frequencies, list) or not 2 <= len(frequencies) <= 12:
        raise ValueError("تعداد فرکانس‌ها باید بین ۲ تا ۱۲ باشد.")
    frequencies = sorted(set(number(x, 100.0, 500000.0) for x in frequencies))
    material = payload.get("material", "copper")
    if material not in MATERIALS:
        raise ValueError("جنس هدف نامعتبر است.")
    coil_L = number(payload.get("coil_L_uH", 250.0), 5.0, 10000.0) * 1e-6
    coil_R = number(payload.get("coil_R_ohm", 2.2), .02, 100.0)
    coil_radius = number(payload.get("coil_radius_cm", 7.5), 1.0, 40.0) * .01
    coil_turns = number(payload.get("coil_turns", 30), 1, 5000)
    common = {"diameter_cm": number(payload.get("diameter_cm", 3.0), .2, 60.0),
              "thickness_mm": number(payload.get("thickness_mm", .5), .05, 20.0),
              "distance_cm": number(payload.get("distance_cm", 2.0), 0, 100.0),
              "offset_cm": number(payload.get("offset_cm", 0.0), 0, 100.0),
              "tilt_deg": number(payload.get("tilt_deg", 0.0), 0, 90.0),
              "wire_radius_m": number(payload.get("wire_diameter_mm", .3), .05, 5.0) * .0005}
    measured = []
    for f in frequencies:
        s = _loop_signature(material, common, f, coil_L, coil_R, coil_radius, coil_turns)
        measured.append({"frequency_Hz": f, **s})
    baseline = [{"frequency_Hz": f, **_loop_signature("plastic", common, f, coil_L, coil_R, coil_radius, coil_turns)} for f in frequencies]
    # Model-based nearest signature among broad material classes, not an elemental assay.
    candidates = []
    for candidate in MATERIALS:
        sig = [_loop_signature(candidate, common, f, coil_L, coil_R, coil_radius, coil_turns) for f in frequencies]
        vec = [v for s in sig for v in (s["phase_deg"] / 8.0, s["amplitude_percent"] / 20.0)]
        candidates.append((candidate, vec))
    observed = [v for s in measured for v in (s["phase_deg"] / 8.0, s["amplitude_percent"] / 20.0)]
    ranked = sorted(((sum((a-b)**2 for a,b in zip(observed, vec)), name) for name, vec in candidates), key=lambda x:x[0])
    best = ranked[0][1]
    group = MATERIALS[best]["group"]
    group_names = {"ferrous":"آهنی (Ferrous)", "nonferrous":"غیرآهنی (Non-ferrous)", "nonconductive":"غیررسانا / بدون پاسخ رسانایی"}
    same_group = [x for x in ranked if MATERIALS[x[1]]["group"] == group]
    next_group = next((x for x in ranked if MATERIALS[x[1]]["group"] != group), None)
    margin = 1.0 if next_group is None else max(0.0, min(1.0, (next_group[0] - ranked[0][0]) / max(next_group[0], 1e-12)))
    warnings = ["تفکیک بر پایه مدل حلقه رسانای معادل و نفوذپذیری مؤثر است؛ خاک، شکل پیچیده هدف، آلیاژها و بالانس واقعی کویل‌ها مدل نشده‌اند.",
                "تشخیص قطعی طلا از مس یا نقره از روی این مدل امکان‌پذیر نیست؛ خروجی، گروه احتمالی است نه شناسایی شیمیایی."]
    return {"mode":"VLF-MULTI", "classification":group_names[group],
            "classification_code":group, "nearest_model_material":MATERIALS[best]["name"],
            "confidence_margin_percent":margin*100.0, "frequencies_Hz":frequencies,
            "measurements":measured, "baseline":baseline,
            "phase_vector_deg":[x["phase_deg"] for x in measured],
            "amplitude_vector_percent":[x["amplitude_percent"] for x in measured],
            "candidate_models":[{"material":MATERIALS[n]["name"],"score":d} for d,n in ranked[:5]],
            "warnings":warnings,
            "explanation":"چند فرکانس، بردار تغییر فاز و دامنه می‌سازند. مدل، این بردار را با پاسخ‌های محاسبه‌شده مواد نمونه مقایسه می‌کند و فقط گروه آهنی/غیرآهنی/غیررسانا را گزارش می‌دهد.",
            "limitations":"این طبقه‌بندی روی مدل شبیه‌سازی‌شده و پارامترهای فرضی انجام می‌شود. برای دستگاه واقعی باید با اهداف مرجع، خاک، کویل واقعی و نمونه‌برداری کالیبره شود."}


def pi_advanced(payload):
    voltage = number(payload.get("voltage_V", 9.0), 1.0, 40.0)
    coil_L = number(payload.get("coil_L_uH", 250.0), 5.0, 10000.0) * 1e-6
    coil_R = number(payload.get("coil_R_ohm", 1.2), .03, 100.0)
    drive_R = number(payload.get("drive_R_ohm", .15), .01, 10.0)
    radius = number(payload.get("coil_radius_cm", 7.5), 1.0, 40.0) * .01
    turns = number(payload.get("coil_turns", 30), 1, 3000)
    pulse_us = number(payload.get("pulse_width_us", 100.0), 10.0, 2000.0)
    decay_us = number(payload.get("decay_us", 600.0), 50.0, 10000.0)
    step_us = number(payload.get("step_us", .5), .05, 5.0)
    clamp_v = number(payload.get("clamp_voltage_V", 24.0), 1.0, 100.0)
    blanking = number(payload.get("blanking_us", 25.0), 0.0, 500.0)
    sample_delay = number(payload.get("sample_delay_us", 40.0), 0.0, 2000.0)
    noise = number(payload.get("noise_rms_mV", .5), 0.0, 100.0)
    averages = int(number(payload.get("averages", 8), 1, 256))
    threshold = number(payload.get("threshold_mV", 0.8), .1, 2000.0)
    material = payload.get("material", "copper")
    diameter = number(payload.get("diameter_cm", 3.0), .2, 60.0)
    distance = number(payload.get("distance_cm", 2.0), 0.0, 100.0)
    thickness = number(payload.get("thickness_mm", .5), .05, 20.0)
    tilt = math.radians(number(payload.get("tilt_deg", 0.0), 0.0, 90.0))
    if material not in MATERIALS:
        raise ValueError("جنس هدف نامعتبر است.")
    loop = target_loop(material, diameter, thickness, 1.0 / max(1e-9, decay_us*1e-6))
    if loop is None:
        r2, l2, mutual = 1e12, 1e-9, 0.0
    else:
        r2, l2 = loop["R_ohm"], loop["L_H"]
        target_radius = loop["radius_m"]
        z_eff = max(.0005, distance*.01)
        mutual = mutual_inductance_coaxial(radius, target_radius, z_eff,
                                            turns_primary=turns,
                                            wire_radius_m=.0003) * math.cos(tilt)
        mutual = min(.98*math.sqrt(coil_L*l2), max(0.0, mutual * number(payload.get("coupling_scale", 1), 0, 1.5)))
    r1 = coil_R + drive_R
    dt = step_us * 1e-6
    total_us = pulse_us + decay_us
    steps = int(math.ceil(total_us / step_us))
    if steps > 30000:
        raise ValueError("حداکثر ۳۰۰۰۰ گام؛ گام زمانی را بزرگ‌تر کنید.")
    i1 = i2 = 0.0
    times, primary, target_i, sense, front_end = [], [], [], [], []
    max_i1 = max_i2 = max_sense = 0.0
    samples = []
    sample_start = max(pulse_us + blanking, pulse_us + sample_delay)
    for n in range(1, steps + 1):
        t = n * dt
        on = (t - dt*0.5) <= pulse_us*1e-6
        drive = voltage if on else (-clamp_v if i1 > 0.0 else 0.0)
        # Trapezoidal integration of the coupled linear RL state equations.
        a11 = coil_L/dt + r1*0.5
        a22 = l2/dt + r2*0.5
        a12 = mutual/dt
        b1 = drive + (coil_L/dt-r1*0.5)*i1 + (mutual/dt)*i2
        b2 = (mutual/dt)*i1 + (l2/dt-r2*0.5)*i2
        det = a11*a22-a12*a12
        if det <= 0:
            raise ValueError("ماتریس تزویج نامعتبر است؛ کویل و ضریب کوپلینگ را بررسی کنید.")
        ni1 = (b1*a22-a12*b2)/det
        ni2 = (a11*b2-a12*b1)/det
        di2 = (ni2-i2)/dt
        induced = -mutual*di2
        off_time_us = max(0.0, (t-pulse_us*1e-6)*1e6)
        recovery = number(payload.get("recovery_initial_mV", 20.0), 0.0, 5000.0) * math.exp(-off_time_us/max(1e-6,number(payload.get("recovery_tau_us", 18.0),1.0,500.0)))
        measured = induced*1000.0 + recovery
        if not on and off_time_us >= sample_start-pulse_us:
            samples.append((off_time_us, measured))
        i1, i2 = ni1, ni2
        max_i1=max(max_i1,abs(i1));max_i2=max(max_i2,abs(i2));max_sense=max(max_sense,abs(induced*1000.0))
        if n == 1 or n % max(1, steps//1000) == 0 or n == steps:
            times.append(t*1e6);primary.append(i1);target_i.append(i2);sense.append(induced*1000.0);front_end.append(recovery)
    if not samples:
        raise ValueError("پنجره نمونه‌برداری پس از blanking خارج از بازه شبیه‌سازی است؛ زمان افت را افزایش دهید.")
    # Deterministic averaging model: noise is RMS uncertainty, not random noise injection.
    usable = samples[:max(1, min(100, len(samples)))]
    signal_rms = math.sqrt(sum(v*v for _,v in usable)/len(usable))
    noise_effective = noise / math.sqrt(averages)
    threshold_effective = max(threshold, 3.0*noise_effective)
    target_only_rms = math.sqrt(sum((v - (payload.get("recovery_initial_mV",20.0)*math.exp(-max(0,t)/max(1.0,payload.get("recovery_tau_us",18.0)))))**2 for t,v in usable)/len(usable))
    detected = target_only_rms >= threshold_effective and loop is not None
    windows = []
    for lo,hi in ((40,80),(80,160),(160,320),(320,640)):
        vals=[abs(v) for t,v in samples if lo <= t < hi]
        windows.append({"window_us":[lo,hi],"rms_mV":math.sqrt(sum(x*x for x in vals)/len(vals)) if vals else None})
    valid_windows=[w["rms_mV"] for w in windows if w["rms_mV"] is not None]
    decay_ratio=(valid_windows[-1]/valid_windows[0]) if len(valid_windows)>=2 and valid_windows[0]>1e-12 else None
    warnings=[]
    if max_i1 > 5.0: warnings.append("جریان پیک کویل از ۵ آمپر بیشتر است؛ MOSFET، دیود کلمپ، مسیر مسی و مقاومت سیم را بررسی کنید.")
    if clamp_v > voltage*4: warnings.append("ولتاژ کلمپ بسیار بالاتر از تغذیه انتخاب شده است؛ تنش کلید قدرت و عایق کویل را بررسی کنید.")
    if sample_start > decay_us: warnings.append("زمان blanking/نمونه‌برداری بخش زیادی از پنجره دریافت را حذف می‌کند.")
    return {"mode":"PI-ADVANCED","detected":detected,"peak_induced_mV":max_sense,
            "sample_rms_mV":signal_rms,"target_component_rms_mV":target_only_rms,
            "noise_effective_mV":noise_effective,"threshold_effective_mV":threshold_effective,
            "coil_peak_A":max_i1,"target_peak_A":max_i2,"target_R_ohm":None if loop is None else r2,
            "target_L_uH":None if loop is None else l2*1e6,"mutual_uH":mutual*1e6,
            "time_us":times,"primary_A":primary,"target_A":target_i,"sense_mV":sense,
            "front_end_recovery_mV":front_end,"sample_windows":windows,"late_early_ratio":decay_ratio,
            "blanking_us":blanking,"sample_start_us":sample_start,"averages":averages,
            "warnings":warnings,
            "explanation":"مدل شامل مقاومت درایور، پالس، کلمپ افت، دو حلقه R-L کوپل‌شده، blanking، بازیابی ساده ورودی و پنجره نمونه‌برداری است. میانگین‌گیری به‌صورت کاهش RMS نویز مدل شده است.",
            "limitations":"مدل PI هنوز کلید MOSFET با بار گیت، دیود کلمپ غیرخطی، ظرفیت پارازیتی، اشباع، نویز تصادفی، تقویت‌کننده واقعی، خاک و هندسه سه‌بعدی کامل را حل نمی‌کند. مقادیر برای آموزش و مقایسه نسبی‌اند."}
