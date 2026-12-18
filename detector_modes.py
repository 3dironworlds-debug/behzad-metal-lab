"""Dedicated PI and VLF detector experiment models.
Educational lumped-parameter approximations; not calibrated detector/FEM solvers."""
import math
from engine import MATERIALS, number

MU0 = 4.0 * math.pi * 1e-7

def _target_loop(material, diameter_cm, thickness_mm):
    if material not in MATERIALS:
        raise ValueError("جنس هدف نامعتبر است.")
    rho = MATERIALS[material][1]
    if rho is None:
        return None
    d = number(diameter_cm, 0.2, 40.0)
    thick = number(thickness_mm, 0.05, 10.0)
    radius = d * 0.005
    thickness = thick * 0.001
    width = max(0.0005, min(radius * 0.45, d * 0.001))
    area = max(1e-9, width * thickness)
    length = 2.0 * math.pi * radius
    resistance = rho * length / area
    wire_radius = math.sqrt(area / math.pi)
    inductance = MU0 * radius * max(0.15, math.log(max(1.01, 8.0 * radius / wire_radius)) - 2.0)
    return resistance, inductance

def _coupling(coil_radius_cm, target_diameter_cm, distance_cm, tilt_deg, k0=0.82):
    cr = number(coil_radius_cm, 1.0, 40.0) * 0.01
    tr = number(target_diameter_cm, 0.2, 40.0) * 0.005
    h = number(distance_cm, 0.0, 100.0) * 0.01
    tilt = math.radians(number(tilt_deg, 0.0, 90.0))
    size = min(1.0, (tr / cr) ** 1.15)
    separation = (1.0 + (h / cr) ** 2) ** -1.5
    return max(0.0, min(0.92, k0 * size * separation * max(0.0, math.cos(tilt))))

def pi_simulate(payload):
    v = number(payload.get("voltage_V", 9.0), 1.0, 30.0)
    l1 = number(payload.get("coil_L_uH", 250.0), 5.0, 5000.0) * 1e-6
    r1 = number(payload.get("coil_R_ohm", 1.2), 0.05, 100.0)
    radius = number(payload.get("coil_radius_cm", 7.5), 1.0, 40.0)
    width_us = number(payload.get("pulse_width_us", 100.0), 10.0, 1000.0)
    decay_us = number(payload.get("decay_us", 500.0), 50.0, 5000.0)
    dt_us = number(payload.get("step_us", 0.5), 0.05, 10.0)
    threshold_mv = number(payload.get("threshold_mV", 15.0), 0.1, 2000.0)
    material = payload.get("material", "copper")
    diameter = number(payload.get("diameter_cm", 3.0), 0.2, 40.0)
    distance = number(payload.get("distance_cm", 2.0), 0.0, 100.0)
    thickness = number(payload.get("thickness_mm", 0.5), 0.05, 10.0)
    tilt = number(payload.get("tilt_deg", 0.0), 0.0, 90.0)
    loop = _target_loop(material, diameter, thickness)
    dt = dt_us * 1e-6
    steps = int(math.ceil((width_us + decay_us) / dt_us))
    if steps > 30000:
        raise ValueError("حداکثر ۳۰۰۰۰ گام؛ گام را بزرگ‌تر یا بازه را کوتاه‌تر کنید.")
    if loop is None:
        r2, l2, k, mutual = None, None, 0.0, 0.0
    else:
        r2, l2 = loop
        k = _coupling(radius, diameter, distance, tilt)
        mutual = k * math.sqrt(l1 * l2)
    i1 = i2 = 0.0
    times, primary, target_i, sense = [], [], [], []
    peak = late_value = 0.0
    for n in range(1, steps + 1):
        t = n * dt
        drive = v if t <= width_us * 1e-6 else 0.0
        if loop is None or mutual <= 0.0:
            i1_new = (drive + l1 / dt * i1) / (l1 / dt + r1)
            i2_new = 0.0
        else:
            a11 = l1 / dt + r1
            a22 = l2 / dt + r2
            a12 = mutual / dt
            b1 = drive + (l1 * i1 + mutual * i2) / dt
            b2 = (mutual * i1 + l2 * i2) / dt
            det = a11 * a22 - a12 * a12
            if det <= 0:
                raise ValueError("ماتریس کوپلینگ نامعتبر است؛ اندوکتانس و ضریب k را بررسی کنید.")
            i1_new = (b1 * a22 - a12 * b2) / det
            i2_new = (a11 * b2 - a12 * b1) / det
        di2 = (i2_new - i2) / dt
        induced = -mutual * di2 if loop is not None else 0.0
        if t > width_us * 1e-6:
            peak = max(peak, abs(induced))
            if t >= (width_us + min(80.0, decay_us * 0.5)) * 1e-6:
                late_value = induced
        i1, i2 = i1_new, i2_new
        if n == 1 or n % max(1, steps // 900) == 0 or n == steps:
            times.append(t * 1e6)
            primary.append(i1)
            target_i.append(i2)
            sense.append(induced * 1000.0)
    warnings = []
    if max(primary or [0]) > 5.0:
        warnings.append("جریان پیک کویل از ۵ آمپر بیشتر است؛ مقاومت، درایور و محدودکننده جریان واقعی را بررسی کنید.")
    if loop and r2 < 0.02:
        warnings.append("مقاومت حلقه هدف بسیار کم است؛ هندسه و ضخامت هدف در این مدل تقریبی‌اند.")
    return {
        "mode": "PI", "detected": peak * 1000.0 >= threshold_mv,
        "peak_signal_mV": peak * 1000.0, "late_signal_mV": late_value * 1000.0,
        "threshold_mV": threshold_mv, "coil_peak_A": max(primary or [0.0]),
        "target_peak_A": max((abs(x) for x in target_i), default=0.0),
        "coupling_k": k, "target_R_ohm": r2,
        "target_L_uH": None if l2 is None else l2 * 1e6,
        "time_us": times, "primary_A": primary, "target_A": target_i,
        "sense_mV": sense, "warnings": warnings,
        "explanation": "در مدل PI، یک پالس جریان در کویل ایجاد می‌شود. پس از قطع پالس، جریان گردابی هدف رسانا در حلقه معادل ادامه می‌یابد و ولتاژ القایی به کویل برمی‌گردد. دامنه نمونه‌برداری با آستانه مقایسه می‌شود.",
        "limitations": "مدل دو حلقه R-L کوپل‌شده است؛ کلید قدرت، دیود هرزگرد/کلمپ، blanking، تقویت‌کننده کم‌نویز، زمان نمونه‌برداری واقعی، خاک، اشباع و نویز به‌طور کامل مدل نشده‌اند."
    }

def vlf_simulate(payload):
    v = number(payload.get("voltage_V", 1.0), 0.01, 20.0)
    f = number(payload.get("frequency_Hz", 12000.0), 100.0, 500000.0)
    l1 = number(payload.get("coil_L_uH", 250.0), 5.0, 5000.0) * 1e-6
    r1 = number(payload.get("coil_R_ohm", 2.2), 0.05, 100.0)
    radius = number(payload.get("coil_radius_cm", 7.5), 1.0, 40.0)
    material = payload.get("material", "copper")
    diameter = number(payload.get("diameter_cm", 3.0), 0.2, 40.0)
    distance = number(payload.get("distance_cm", 2.0), 0.0, 100.0)
    thickness = number(payload.get("thickness_mm", 0.5), 0.05, 10.0)
    tilt = number(payload.get("tilt_deg", 0.0), 0.0, 90.0)
    phase_threshold = number(payload.get("phase_threshold_deg", 0.1), 0.01, 45.0)
    loop = _target_loop(material, diameter, thickness)
    w = 2.0 * math.pi * f
    z1 = complex(r1, w * l1)
    i0 = v / z1
    if loop is None:
        r2 = l2 = 0.0
        k = 0.0
        zin = z1
    else:
        r2, l2 = loop
        k = _coupling(radius, diameter, distance, tilt)
        mutual = k * math.sqrt(l1 * l2)
        z2 = complex(r2, w * l2)
        reflected = (w * mutual) ** 2 / z2 if abs(z2) else 0j
        zin = z1 + reflected
    i1 = v / zin
    phase0 = math.degrees(math.atan2(i0.imag, i0.real))
    phase1 = math.degrees(math.atan2(i1.imag, i1.real))
    phase_delta = phase1 - phase0
    amp_change = (abs(i1) - abs(i0)) / max(abs(i0), 1e-12) * 100.0
    detected = (abs(phase_delta) >= phase_threshold or abs(amp_change) >= 2.0) and loop is not None
    samples = 240
    cycles = 3
    times_ms, baseline, target = [], [], []
    for n in range(samples + 1):
        t = n / samples * cycles / f
        baseline.append(abs(i0) * 1000.0 * math.sin(w*t + math.atan2(i0.imag,i0.real)))
        target.append(abs(i1) * 1000.0 * math.sin(w*t + math.atan2(i1.imag,i1.real)))
        times_ms.append(t*1000.0)
    return {
        "mode":"VLF","detected":bool(detected),"frequency_Hz":f,
        "baseline_current_mA":abs(i0)*1000.0,"target_current_mA":abs(i1)*1000.0,
        "phase_baseline_deg":phase0,"phase_target_deg":phase1,
        "phase_shift_deg":phase_delta,"amplitude_change_percent":amp_change,
        "coupling_k":k,"target_R_ohm":None if loop is None else r2,
        "target_L_uH":None if loop is None else l2*1e6,
        "time_ms":times_ms,"baseline_wave_mA":baseline,"target_wave_mA":target,
        "warnings":["این مدل VLF تک‌فرکانسی و بدون بالانس زمین/تفکیک چندفرکانسی است."],
        "explanation":"در VLF، کویل با جریان سینوسی تحریک می‌شود. جریان‌های گردابی هدف، امپدانس ورودی کویل را تغییر می‌دهند و باعث تغییر دامنه و فاز می‌شوند.",
        "limitations":"مدل تک‌فرکانسی R-L با یک حلقه هدف است؛ کویل‌های فرستنده/گیرنده جداگانه، بالانس زمین، مواد مغناطیسی، اثر خاک و الگوریتم تفکیک هدف کامل نیستند."
    }

def sample_pi():
    return dict(voltage_V=9.0,coil_L_uH=250.0,coil_R_ohm=1.2,coil_radius_cm=7.5,
        pulse_width_us=100.0,decay_us=500.0,step_us=0.5,threshold_mV=15.0,
        material="copper",diameter_cm=3.0,distance_cm=2.0,thickness_mm=0.5,tilt_deg=0.0)

def sample_vlf():
    return dict(voltage_V=1.0,frequency_Hz=12000.0,coil_L_uH=250.0,
        coil_R_ohm=2.2,coil_radius_cm=7.5,material="copper",diameter_cm=3.0,
        distance_cm=2.0,thickness_mm=0.5,tilt_deg=0.0,phase_threshold_deg=0.1)
