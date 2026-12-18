"""Conservative PCB trace electrical/thermal estimates for the 2-layer workbench.

Uses the empirical IPC-2221 external-conductor current equation as a screening
estimate. It is not a substitute for a stack-up-aware thermal solver or fab rules.
"""
from collections import defaultdict
import math

COPPER_RHO_20 = 1.724e-8       # ohm metre at 20 C
COPPER_ALPHA = 0.00393        # 1/K, approximate temperature coefficient
OZ_TO_M = 34.79e-6            # 1 oz/ft^2 copper thickness in metres
IPC2221_K_EXTERNAL = 0.048    # IPC-2221 empirical external conductor constant


def _finite(value, name, low, high):
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"مقدار {name} عددی نیست.")
    if not math.isfinite(value) or value < low or value > high:
        raise ValueError(f"مقدار {name} باید بین {low:g} و {high:g} باشد.")
    return value


def _merged_route_segments(routes):
    """Deduplicate/union orthogonal autorouter segments per net and layer."""
    groups = defaultdict(list)
    arbitrary = defaultdict(dict)
    for route in routes:
        net = str(route.get("net", "?"))
        layer = int(route.get("layer", 0))
        width = _finite(route.get("width_mm", 0), "عرض مسیر", 0.01, 20.0)
        pts = route.get("points") or []
        for p0, p1 in zip(pts, pts[1:]):
            x1, y1 = _finite(p0[0], "مختصات مسیر", -10000, 10000), _finite(p0[1], "مختصات مسیر", -10000, 10000)
            x2, y2 = _finite(p1[0], "مختصات مسیر", -10000, 10000), _finite(p1[1], "مختصات مسیر", -10000, 10000)
            dx, dy = x2 - x1, y2 - y1
            if math.hypot(dx, dy) < 1e-8:
                continue
            if abs(dy) < 1e-6:
                key = (net, layer, "h", round((y1 + y2) / 2, 5), round(width, 5))
                groups[key].append((min(x1, x2), max(x1, x2)))
            elif abs(dx) < 1e-6:
                key = (net, layer, "v", round((x1 + x2) / 2, 5), round(width, 5))
                groups[key].append((min(y1, y2), max(y1, y2)))
            else:
                a = (round(x1, 5), round(y1, 5))
                b = (round(x2, 5), round(y2, 5))
                key = (net, layer, tuple(sorted((a, b))), round(width, 5))
                arbitrary[net][key] = math.hypot(dx, dy)

    merged = defaultdict(list)
    for key, intervals in groups.items():
        net, layer, orientation, coord, width = key
        intervals.sort()
        start = end = None
        for a, b in intervals:
            if start is None:
                start, end = a, b
            elif a <= end + 1e-5:
                end = max(end, b)
            else:
                merged[net].append({"layer": layer, "width_mm": width, "length_mm": end - start})
                start, end = a, b
        if start is not None:
            merged[net].append({"layer": layer, "width_mm": width, "length_mm": end - start})
    for net, rows in arbitrary.items():
        for key, length in rows.items():
            merged[net].append({"layer": key[1], "width_mm": key[-1], "length_mm": length})
    return merged


def _ipc_ampacity(width_mm, copper_m, delta_t_c, k=IPC2221_K_EXTERNAL):
    width_mil = width_mm / 0.0254
    thickness_mil = copper_m / 0.0000254
    area_mil2 = width_mil * thickness_mil
    return k * (delta_t_c ** 0.44) * (area_mil2 ** 0.725)


def _required_width_mm(current_a, copper_m, delta_t_c, k=IPC2221_K_EXTERNAL):
    if current_a <= 0:
        return 0.0
    thickness_mil = copper_m / 0.0000254
    area_mil2 = (current_a / (k * (delta_t_c ** 0.44))) ** (1 / 0.725)
    return (area_mil2 / thickness_mil) * 0.0254


def analyze_routes(design, currents=None, copper_oz=1.0, ambient_C=25.0,
                   max_temp_rise_C=10.0, voltages=None):
    """Analyze per-net trace resistance, voltage drop, copper loss and ampacity.

    `currents` and `voltages` are dictionaries keyed by PCB net name. Empty or
    omitted current values are reported as unassigned, never assumed to be zero.
    Both copper layers in the current two-layer board are treated as external.
    """
    currents = currents or {}
    voltages = voltages or {}
    copper_oz = _finite(copper_oz, "وزن مس", 0.25, 4.0)
    ambient_C = _finite(ambient_C, "دمای محیط", -20, 100)
    max_temp_rise_C = _finite(max_temp_rise_C, "افزایش دمای مجاز", 1, 100)
    copper_m = copper_oz * OZ_TO_M
    routes = design.get("routes", [])
    segments_by_net = _merged_route_segments(routes)
    branches_by_net = defaultdict(list)
    for route in routes:
        net = str(route.get("net", "?"))
        width = _finite(route.get("width_mm", 0), "عرض مسیر", 0.01, 20.0)
        pts = route.get("points") or []
        length = sum(math.hypot(float(b[0])-float(a[0]), float(b[1])-float(a[1])) for a, b in zip(pts, pts[1:]))
        if length > 0:
            branches_by_net[net].append({"length_mm": length, "width_mm": width})
    all_nets = sorted(set(segments_by_net) | {str(k) for k in currents})
    results, issues = [], []
    if not design.get("routes"):
        issues.append({"level": "block", "code": "no_routed_tracks", "message": "هیچ مسیر مسی برای تحلیل وجود ندارد؛ ابتدا PCB را مسیریابی کنید."})

    for net in all_nets:
        segments = segments_by_net.get(net, [])
        if not segments:
            issues.append({"level": "warning", "code": "no_route", "net": net,
                           "message": f"شبکه {net} مسیر مسی قابل تحلیل ندارد."})
            continue
        total_length_mm = sum(s["length_mm"] for s in segments)
        min_width = min(s["width_mm"] for s in segments)
        max_width = max(s["width_mm"] for s in segments)
        capacity = _ipc_ampacity(min_width, copper_m, max_temp_rise_C)
        branch_rows = branches_by_net.get(net, [])
        max_branch_length = max((x["length_mm"] for x in branch_rows), default=total_length_mm)
        raw_current = currents.get(net, None)
        current = None if raw_current in (None, "") else _finite(raw_current, f"جریان شبکه {net}", 0, 1000)
        voltage = voltages.get(net, None)
        voltage = None if voltage in (None, "") else _finite(voltage, f"ولتاژ شبکه {net}", 0.001, 1000)
        temp_rise = drop = loss = drop_percent = current_density = None
        mean_temp = ambient_C
        if current is not None:
            temp_rise = (current / (IPC2221_K_EXTERNAL * ((min_width / 0.0254) * (copper_m / 0.0000254)) ** 0.725)) ** (1 / 0.44) if current > 0 else 0.0
            mean_temp = ambient_C + temp_rise / 2
        # The autorouter emits root-to-pad branches. Use the worst single branch,
        # not the sum of all branches (which would incorrectly treat parallel
        # net branches as one series conductor). Full net current on that branch
        # is a conservative upper-bound assumption.
        rho = COPPER_RHO_20 * (1 + COPPER_ALPHA * (mean_temp - 20))
        branch_resistances = [rho * (b["length_mm"] / 1000) /
                              ((b["width_mm"] / 1000) * copper_m) for b in branch_rows]
        resistance = max(branch_resistances, default=0.0)
        if current is None:
            issues.append({"level": "warning", "code": "current_unassigned", "net": net,
                           "message": f"جریان شبکه {net} تعیین نشده است؛ ظرفیت و مقاومت شاخه تخمین زده شد، اما افت ولتاژ و حرارت قابل نتیجه‌گیری نیست."})
        else:
            drop = current * resistance
            loss = current * current * resistance
            current_density = current / ((min_width / 1000) * copper_m) / 1e6  # A/mm^2
            if voltage is not None:
                drop_percent = drop / voltage * 100
            if current > capacity * 1.000001:
                issues.append({"level": "block", "code": "trace_overcurrent", "net": net,
                               "message": f"جریان {current:.3f} A شبکه {net} از ظرفیت تخمینی {capacity:.3f} A در افزایش دمای {max_temp_rise_C:.1f}°C بیشتر است."})
            elif current > capacity * 0.8:
                issues.append({"level": "warning", "code": "trace_near_limit", "net": net,
                               "message": f"جریان شبکه {net} بیش از ۸۰٪ ظرفیت تخمینی مسیر است؛ حاشیه طراحی کم است."})
            if temp_rise > max_temp_rise_C:
                issues.append({"level": "block", "code": "trace_temperature", "net": net,
                               "message": f"افزایش دمای تخمینی شبکه {net} برابر {temp_rise:.1f}°C و بیشتر از حد انتخابی {max_temp_rise_C:.1f}°C است."})
            if drop_percent is not None and drop_percent > 3:
                issues.append({"level": "warning", "code": "trace_voltage_drop", "net": net,
                               "message": f"افت ولتاژ شبکه {net} حدود {drop_percent:.2f}% است؛ برای مدار حساس بررسی شود."})
        calculated_width = _required_width_mm(current or 0, copper_m, max_temp_rise_C) * 1.15
        recommended = max(0.25, float(design.get("track_width_mm", 0.25)), calculated_width)
        results.append({
            "net": net, "segment_count": len(segments), "length_mm": total_length_mm,
            "max_branch_length_mm": max_branch_length,
            "min_width_mm": min_width, "max_width_mm": max_width,
            "resistance_basis_fa": "بیشترین شاخه از ریشه به پایه؛ فرض محافظه‌کارانه عبور کل جریان شبکه از همان شاخه",
            "copper_oz": copper_oz, "copper_thickness_um": copper_m * 1e6,
            "current_A": current, "voltage_V": voltage,
            "ampacity_at_limit_A": capacity, "recommended_width_mm": recommended,
            "resistance_ohm": resistance, "voltage_drop_V": drop,
            "voltage_drop_percent": drop_percent, "copper_loss_W": loss,
            "estimated_temp_rise_C": temp_rise, "estimated_current_density_A_mm2": current_density,
            "layer_count": len({s["layer"] for s in segments}),
        })

    blocks = sum(x["level"] == "block" for x in issues)
    warnings = sum(x["level"] == "warning" for x in issues)
    return {
        "passed": blocks == 0,
        "blocking_count": blocks,
        "warning_count": warnings,
        "nets": results,
        "issues": issues,
        "inputs": {"copper_oz": copper_oz, "ambient_C": ambient_C,
                   "max_temp_rise_C": max_temp_rise_C,
                   "model": "IPC-2221 empirical external-conductor estimate"},
        "limitations_fa": (
            "این فقط غربالگری اولیه است: هر دو لایه برد دولایه به‌عنوان لایه بیرونی فرض شده‌اند. "
            "ظرفیت جریان با رابطه تجربی IPC-2221 تخمین زده می‌شود. افت ولتاژ و تلفات با بدترین "
            "شاخه ریشه-به-پایه محاسبه شده و فرض می‌کند کل جریان شبکه از همان شاخه عبور کند؛ "
            "این یک کران محافظه‌کارانه است، نه حل توزیع جریان شاخه‌ها. مقاومت via/barrel، "
            "thermal relief، پلن مسی، stack-up، جریان پالسی، محیط بسته، تهویه و قواعد کارخانه "
            "مدل نشده‌اند. جریان هر شبکه باید از شماتیک/اندازه‌گیری واقعی تعیین شود؛ مقدار خالی "
            "عمداً صفر فرض نمی‌شود."
        )
    }
