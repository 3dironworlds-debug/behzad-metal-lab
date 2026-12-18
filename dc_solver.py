"""Nonlinear DC operating-point solver for a small educational semiconductor set.
Uses Newton-Raphson MNA and simple Shockley / Ebers-Moll models.
It is not a full SPICE implementation and does not solve oscillator transients."""
import math
from engine import PARTS, normalized, topology, number, gauss, pot_resistances

VT = 0.025852  # thermal voltage near 300 K


def sample_bjt():
    """A safe, illustrative common-emitter BC547B + LED demonstration circuit."""
    def p(i, t, x, y, px, pz, v=None, **kw):
        return dict(id=i, type=t, label=i, x=x, y=y, px=px, pz=pz,
                    value=PARTS[t]['value'] if v is None else v, **kw)
    parts = [
        p('BAT1', 'battery', 100, 265, -5.2, 2.4, 9),
        p('RB1', 'resistor', 310, 145, -2.2, -2.5, 220000),
        p('RC1', 'resistor', 510, 145, 0.8, -2.5, 1000),
        p('LED1', 'led', 720, 145, 4.0, -2.5, 1.9),
        p('Q1', 'bjt', 510, 365, 0.8, 2.4, 200),
    ]
    def w(a, pa, b, pb): return dict(a=a, pa=pa, b=b, pb=pb)
    wires = [
        w('BAT1', 0, 'RB1', 0),       # +9V to base resistor
        w('RB1', 1, 'Q1', 0),         # base resistor to B
        w('BAT1', 0, 'RC1', 0),       # +9V to collector load resistor
        w('RC1', 1, 'LED1', 0),       # collector load resistor to LED anode
        w('LED1', 1, 'Q1', 1),        # LED cathode to collector C
        w('Q1', 2, 'BAT1', 1),        # emitter E to battery negative
    ]
    return dict(name='آموزش ترانزیستور NPN و LED', parts=parts, wires=wires,
                frequency=100000,
                target=dict(material='copper', diameter=8, distance=15, offset=0, tilt=0),
                version=2)


def _exp(x):
    return math.exp(max(-40.0, min(40.0, x)))


def _diode_iv(kind, value, voltage):
    """Return current A->K and incremental conductance in siemens."""
    if kind == 'zener':
        # Forward branch is a generic silicon diode; reverse branch is a soft
        # piecewise-linear breakdown with a representative dynamic resistance.
        if voltage < -value:
            rz = 8.0
            return (voltage + value) / rz, 1.0 / rz
        vf, iref, ideality = 0.70, 1e-3, 1.8
    elif kind == 'schottky':
        vf, iref, ideality = max(0.18, value), 10e-3, 1.25
    elif kind == 'led':
        vf, iref, ideality = max(0.8, value), 10e-3, 2.2
    else:
        vf, iref, ideality = max(0.25, value), 1e-3, 1.8
    nv = ideality * VT
    e = _exp((voltage - vf) / nv)
    e0 = _exp(-vf / nv)
    current = iref * (e - e0)
    conductance = max(1e-12, iref * e / nv)
    return current, conductance


def _bjt_model(kind, beta, vb, vc, ve):
    """Simplified Ebers-Moll terminal currents [C,B,E] and Jacobian.

    Positive terminal current is defined as leaving the device terminal.
    PNP is handled by polarity transformation. No Early effect, capacitances,
    high-injection, temperature sweep, or manufacturer-specific parameters.
    """
    sign = -1.0 if kind == 'pnp' else 1.0
    u_b, u_c, u_e = sign * vb, sign * vc, sign * ve
    vbe = max(-1.0, min(1.0, u_b - u_e))
    vbc = max(-1.0, min(1.0, u_b - u_c))
    isat = 1e-14
    bf = max(1.0, min(1000.0, beta))
    br = 4.0
    af, ar = bf / (bf + 1.0), br / (br + 1.0)
    ebe, ebc = _exp(vbe / VT), _exp(vbc / VT)
    iff = isat * (ebe - 1.0)
    irr = isat * (ebc - 1.0)
    dif = isat * ebe / VT
    dir_ = isat * ebc / VT
    ic = af * iff - irr
    ib = (1.0 - af) * iff + (1.0 - ar) * irr
    ie = -ic - ib
    # Jacobian in transformed NPN voltage coordinates. The polarity
    # transformation cancels in dI/dV, so this Jacobian also applies to PNP.
    dic_db = af * dif - dir_
    dic_dc = dir_
    dic_de = -af * dif
    dib_db = (1.0 - af) * dif + (1.0 - ar) * dir_
    dib_dc = -(1.0 - ar) * dir_
    dib_de = -(1.0 - af) * dif
    jac = [
        [dic_dc, dic_db, dic_de],
        [dib_dc, dib_db, dib_de],
        [-dic_dc - dib_dc, -dic_db - dib_db, -dic_de - dib_de],
    ]
    currents = [sign * ic, sign * ib, sign * ie]
    return currents, jac, dict(vbe=vbe, vbc=vbc, vce=sign * (vc - ve))


class _DCMNA:
    def __init__(self, node_count, voltage_sources, resistors, diodes, bjts):
        self.node_count = node_count
        self.voltage_sources = voltage_sources
        self.resistors = resistors
        self.diodes = diodes
        self.bjts = bjts

    def _stamp_g(self, A, a, b, g):
        if a: A[a-1][a-1] += g
        if b: A[b-1][b-1] += g
        if a and b:
            A[a-1][b-1] -= g
            A[b-1][a-1] -= g

    def _stamp_multi(self, A, B, nodes, currents, jacobian, voltages):
        # Linearize terminal current vector I(V) around the previous iterate:
        # I ~= J*V + Ieq. KCL is J*V = -Ieq.
        ieq = []
        for i, current in enumerate(currents):
            ieq.append(current - sum(jacobian[i][j] * voltages[j] for j in range(len(nodes))))
        for i, ni in enumerate(nodes):
            if ni:
                B[ni-1] -= ieq[i]
                for j, nj in enumerate(nodes):
                    if nj:
                        A[ni-1][nj-1] += jacobian[i][j]

    def solve(self):
        n = self.node_count - 1
        m = n + len(self.voltage_sources)
        x = [0.0] * (n + 1)
        converged = False
        iterations = 0
        for iteration in range(1, 181):
            iterations = iteration
            A = [[0.0] * m for _ in range(m)]
            B = [0.0] * m
            # Gmin prevents singular floating nodes; it is not a physical resistor.
            for i in range(n): A[i][i] = 1e-10
            for a, b, resistance in self.resistors:
                self._stamp_g(A, a, b, 1.0 / max(1e-6, resistance))
            for a, b, current in self.diodes:
                v = x[a] - x[b]
                i_d, g_d = _diode_iv(current['kind'], current['value'], v)
                self._stamp_multi(A, B, [a, b], [i_d, -i_d],
                                  [[g_d, -g_d], [-g_d, g_d]], [x[a], x[b]])
            for q in self.bjts:
                c, b, e = q['nodes']
                currents, jac, _ = _bjt_model(q['kind'], q['beta'], x[b], x[c], x[e])
                self._stamp_multi(A, B, [c, b, e], currents, jac, [x[c], x[b], x[e]])
            for k, (a, b, value) in enumerate(self.voltage_sources, n):
                if a: A[a-1][k] += 1.0; A[k][a-1] += 1.0
                if b: A[b-1][k] -= 1.0; A[k][b-1] -= 1.0
                B[k] = value
            try:
                solved = gauss(A, B)
            except ValueError as exc:
                raise ValueError('نقطه‌کار DC حل نشد. مدار شناور، اتصال منابع یا بایاس غیرقابل‌حل را بررسی کنید. جزئیات: ' + str(exc))
            proposed = [0.0] + [float(complex(v).real) for v in solved[:n]]
            delta = max((abs(proposed[i] - x[i]) for i in range(1, n+1)), default=0.0)
            # Damped Newton step prevents the exponential junctions from diverging.
            damping = min(1.0, 0.45 / delta) if delta > 0 else 1.0
            new_x = [0.0] + [x[i] + damping * (proposed[i] - x[i]) for i in range(1, n+1)]
            step = max((abs(new_x[i] - x[i]) for i in range(1, n+1)), default=0.0)
            x = new_x
            if step < 1e-8:
                converged = True
                break
        if not converged:
            raise ValueError('حل‌گر غیرخطی پس از ۱۸۰ تکرار همگرا نشد. مقدار مقاومت‌ها، بایاس و اتصال پایه‌ها را بررسی کنید.')
        # One final source-current extraction is not needed for node voltages;
        # component currents are recomputed from the converged solution.
        return x, iterations


def dc_operating_point(project):
    p = normalized(project, 'dc-op')
    parts, nodes, counts, node_count = topology(p)
    node = lambda part, pin: nodes[(part['id'], pin)]
    resistors, sources, diodes, bjts = [], [], [], []
    messages = [
        'حالت تحلیل: نقطه‌کار DC غیرخطی (Newton–Raphson).',
        'خازن در DC بازمدار و سلف/کویل در DC با مقاومت سری تقریب زده می‌شود.',
        'مدل BC547B از Ebers–Moll عمومی استفاده می‌کند؛ مدل اختصاصی سازنده نیست.',
        'این تحلیل نوسان‌سازی، شکل موج گذرا، فرکانس، اثر فلز بر کویل یا عملکرد فلزیاب را حل نمی‌کند.'
    ]
    for part in parts:
        t, value = part['type'], part['value']
        if t in ('resistor','buzzer','coil','inductor','pot') and value <= 0:
            raise ValueError(part['id'] + ': مقدار مقاومت/سلف باید مثبت باشد.')
        if t in ('led','diode','schottky') and value <= 0:
            raise ValueError(part['id'] + ': افت ولتاژ دیود باید مثبت باشد.')
        if t == 'zener' and value < 1:
            raise ValueError(part['id'] + ': ولتاژ زنر باید حداقل ۱ ولت باشد.')
        if t in ('bjt','pnp') and not 1 <= value <= 1000:
            raise ValueError(part['id'] + ': بتای ترانزیستور باید بین ۱ تا ۱۰۰۰ باشد.')
        if t in ('battery', 'ac'):
            sources.append((node(part, 0), node(part, 1), value if t == 'battery' else 0.0))
        elif t in ('resistor', 'buzzer'):
            if value <= 0: raise ValueError(part['id'] + ': مقاومت باید مثبت باشد.')
            resistors.append((node(part, 0), node(part, 1), value))
        elif t == 'switch':
            resistors.append((node(part, 0), node(part, 1), 0.05 if value >= .5 else 1e9))
        elif t in ('coil', 'inductor'):
            resistors.append((node(part, 0), node(part, 1), max(.001, part.get('esr', 1.0))))
        elif t == 'pot':
            r1, r2 = pot_resistances(part)
            resistors.extend([(node(part, 0), node(part, 1), r1),
                              (node(part, 1), node(part, 2), r2)])
        elif t == 'capacitor':
            # Open circuit in DC operating point.
            pass
        elif t in ('led', 'diode', 'zener', 'schottky'):
            diodes.append((node(part, 0), node(part, 1), dict(kind=t, value=value, id=part['id'])))
        elif t in ('bjt', 'pnp'):
            bjts.append(dict(kind=t, beta=value, nodes=(node(part, 1), node(part, 0), node(part, 2)), id=part['id']))
        elif t == 'detector':
            raise ValueError(part['id'] + ': آشکارساز رفتاری نسخه قبل در نقطه‌کار DC ترانزیستوری مدل نشده است. برای این مدار از تحلیل AC قبلی استفاده کنید یا آشکارساز واقعی را با مدل مشخص جایگزین کنید.')
        else:
            raise ValueError(part['id'] + ': مدل DC این قطعه هنوز پیاده‌سازی نشده است.')
    if not any(part['type'] == 'battery' for part in parts):
        messages.append('هشدار: منبع DC باتری در مدار نیست؛ نقطه‌کار ممکن است صفر یا شناور باشد.')
    for part in parts:
        free = [PARTS[part['type']].get('pins_fa',PARTS[part['type']]['pins'])[j] for j in range(len(PARTS[part['type']]['pins'])) if not counts[part['id'], j]]
        if free:
            messages.append(PARTS[part['type']].get('name_fa',PARTS[part['type']]['name'])+' '+part['id'] + ': پایه بدون سیم: ' + '، '.join(free))
    solver = _DCMNA(node_count, sources, resistors, diodes, bjts)
    voltages, iterations = solver.solve()
    diode_map = {d[2]['id']: d for d in diodes}
    led_results, buzzer_results, device_results, diode_results, rows = {}, {}, {}, {}, []
    for part in parts:
        ident, t = part['id'], part['type']
        if t in ('bjt', 'pnp'):
            c, b, e = node(part, 1), node(part, 0), node(part, 2)
            currents, _, vals = _bjt_model(t, part['value'], voltages[b], voltages[c], voltages[e])
            ib, ic = abs(currents[1]), abs(currents[0])
            if vals['vbe'] < .52 or ic < 1e-7: region = 'قطع'
            elif vals['vbc'] > -.05: region = 'اشباع'
            else: region = 'فعال'
            device_results[ident] = dict(kind=t, vB=voltages[b], vC=voltages[c], vE=voltages[e],
                vBE=vals['vbe'], vCE=vals['vce'], iB_mA=ib*1000, iC_mA=ic*1000,
                beta_forced=(ic/ib if ib > 1e-12 else None), region=region)
        if ident in diode_map:
            a, k, spec = diode_map[ident]
            current, _ = _diode_iv(spec['kind'], spec['value'], voltages[a]-voltages[k])
            v = voltages[a]-voltages[k]
            is_on = current > .001
            diode_results[ident] = dict(voltage=v, current_mA=current*1000, on=is_on,
                                        reverse_breakdown=(spec['kind']=='zener' and v < -spec['value']))
            if t == 'led':
                led_results[ident] = dict(on=is_on, current_mA=max(0.0, current*1000), voltage=v)
        if t == 'buzzer':
            v = voltages[node(part, 0)] - voltages[node(part, 1)]
            current = v / max(part['value'], 1e-6)
            buzzer_results[ident] = dict(on=v >= 3.0, voltage=v, current_mA=current*1000)
        if t in ('resistor', 'buzzer', 'coil', 'inductor', 'switch'):
            a, b = node(part, 0), node(part, 1)
            r = part['value'] if t in ('resistor', 'buzzer') else (0.05 if t == 'switch' and part['value'] >= .5 else 1e9 if t == 'switch' else max(.001, part.get('esr', 1.0)))
            current_mA = (voltages[a]-voltages[b]) / r * 1000
        elif ident in diode_map:
            current_mA = diode_results[ident]['current_mA']
        elif t in ('bjt', 'pnp'):
            current_mA = device_results[ident]['iC_mA']
        else:
            current_mA = None
        a, b = node(part, 0), node(part, 1)
        rows.append(dict(id=ident, dc_V=voltages[a]-voltages[b], dc_mA=current_mA,
                         ac_V=None, ac_mA=None))
    by_id = {part['id']: part for part in parts}
    for ident, d in device_results.items():
        if d['region'] == 'قطع': messages.append(PARTS[by_id[ident]['type']].get('name_fa','ترانزیستور')+' '+ident + ': در ناحیه قطع است؛ جریان کلکتور بسیار کم است.')
        elif d['region'] == 'اشباع': messages.append(PARTS[by_id[ident]['type']].get('name_fa','ترانزیستور')+' '+ident + ': در ناحیه اشباع است؛ افت VCE کم است.')
        else: messages.append(PARTS[by_id[ident]['type']].get('name_fa','ترانزیستور')+' '+ident + ': در ناحیه فعال است؛ جریان کلکتور به بایاس پایه وابسته است.')
        if d['iB_mA'] > 5:
            messages.append(PARTS[by_id[ident]['type']].get('name_fa','ترانزیستور')+' '+ident + ': جریان پایه زیاد است؛ مقاومت بیس و محدودیت دیتاشیت را بررسی کنید.')
    for ident, d in led_results.items():
        if d['current_mA'] > 20:
            messages.append(PARTS[by_id[ident]['type']].get('name_fa','LED')+' '+ident + ': جریان از ۲۰ میلی‌آمپر بیشتر است؛ مقاومت سری را افزایش دهید.')
        elif d['current_mA'] < 1:
            messages.append(PARTS[by_id[ident]['type']].get('name_fa','LED')+' '+ident + ': جریان برای روشنایی قابل توجه کم است یا مسیر آن قطع است.')
    if not device_results:
        messages.append('در این مدار ترانزیستور مدل‌شده‌ای برای گزارش نقطه‌کار پیدا نشد.')
    return dict(mode='dc-op', converged=True, iterations=iterations, devices=device_results,
                diodes=diode_results, leds=led_results, buzzers=buzzer_results, detectors={},
                coils={}, rows=rows, messages=messages,
                nodes={str(i):dict(dc_V=v) for i, v in enumerate(voltages)},
                pin_nodes={part['id']:{str(j):nodes[(part['id'],j)] for j in range(len(PARTS[part['type']]['pins']))} for part in parts})


def spice_netlist(project):
    p = normalized(project, 'spice')
    parts, nodes, _, _ = topology(p)
    node_name = lambda n: '0' if n == 0 else 'N' + str(n)
    lines = ['* Behzad Metal Lab v0.5 - nonlinear DC operating point',
             '* Generic educational semiconductor models; verify vendor datasheets before construction.']
    models = set()
    for idx, part in enumerate(parts, 1):
        t, v = part['type'], part['value']
        a, b = node_name(nodes[(part['id'], 0)]), node_name(nodes[(part['id'], 1)])
        if t == 'battery': lines.append(f'V{idx} {a} {b} DC {v:g}')
        elif t == 'ac': lines.append(f'V{idx} {a} {b} DC 0 AC {v:g}')
        elif t == 'resistor': lines.append(f'R{idx} {a} {b} {v:g}')
        elif t == 'buzzer': lines.append(f'R{idx} {a} {b} {v:g} ; buzzer equivalent load')
        elif t == 'switch': lines.append(f'Rsw{idx} {a} {b} {0.05 if v >= .5 else 1e9:g}')
        elif t == 'capacitor': lines.append(f'C{idx} {a} {b} {v:g}n')
        elif t in ('coil', 'inductor'):
            esr = max(.001, part.get('esr', 1.0))
            lines.extend([f'Resr{idx} {a} X{idx} {esr:g}', f'L{idx} X{idx} {b} {v:g}u'])
        elif t == 'pot':
            r1, r2 = pot_resistances(part); mid = node_name(nodes[(part['id'], 1)])
            lines.extend([f'Rpot{idx}a {a} {mid} {r1:g}', f'Rpot{idx}b {mid} {node_name(nodes[(part["id"], 2)])} {r2:g}'])
        elif t in ('led', 'diode', 'schottky', 'zener'):
            model = {'led':'LEDGEN','diode':'DGEN','schottky':'DSCHOT','zener':'DZENER'}[t]
            lines.append(f'D{idx} {a} {b} {model}'); models.add(model)
        elif t in ('bjt', 'pnp'):
            c = node_name(nodes[(part['id'], 1)]); base = node_name(nodes[(part['id'], 0)]); e = node_name(nodes[(part['id'], 2)])
            model = 'QPNP' if t == 'pnp' else 'QBC547B_EDU'
            lines.append(f'Q{idx} {c} {base} {e} {model}'); models.add(model)
        elif t == 'detector':
            raise ValueError(part['id'] + ': بلوک آشکارساز رفتاری در نت‌لیست SPICE ترانزیستوری مدل نشده است.')
        else:
            raise ValueError(part['id'] + ': قطعه در خروجی SPICE این نسخه پشتیبانی نمی‌شود.')
    if 'DGEN' in models: lines.append('.model DGEN D(Is=2.5e-9 N=1.8 Rs=0.5 Cjo=4p Tt=4n)')
    if 'DSCHOT' in models: lines.append('.model DSCHOT D(Is=5e-7 N=1.25 Rs=0.15 Cjo=30p)')
    if 'DZENER' in models: lines.append('.model DZENER D(Is=2.5e-9 N=1.8 Rs=2 Bv=3.9 Ibv=5m)')
    if 'LEDGEN' in models: lines.append('.model LEDGEN D(Is=3e-17 N=2.2 Rs=6 Cjo=10p)')
    if 'QBC547B_EDU' in models: lines.append('.model QBC547B_EDU NPN(Is=1e-14 Bf=200 Br=4 Vaf=100 Cje=12p Cjc=4p Tf=0.5n Tr=50n)')
    if 'QPNP' in models: lines.append('.model QPNP PNP(Is=1e-14 Bf=100 Br=4 Vaf=60 Cje=12p Cjc=4p)')
    lines.extend(['.op', '.end'])
    return '\n'.join(lines) + '\n'
