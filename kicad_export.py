import io, json, math, zipfile, uuid
from collections import defaultdict
from engine import PARTS
from package_library import package_for

RULES = {
    "min_track_width_mm": 0.25,
    "min_clearance_mm": 0.25,
    "min_annular_ring_mm": 0.15,
    "min_hole_clearance_mm": 0.25,
    "min_edge_clearance_mm": 0.50,
}

def _uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "behzad-metal-lab:" + str(name)))

def _esc(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")

def _dist(a,b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def _point_segment_distance(p,a,b):
    dx=b[0]-a[0]; dy=b[1]-a[1]
    den=dx*dx+dy*dy
    if den<=1e-20:return _dist(p,a)
    t=max(0.0,min(1.0,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den))
    return _dist(p,(a[0]+t*dx,a[1]+t*dy))

def _orient(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def _segments_intersect(a,b,c,d):
    o1,o2,o3,o4=_orient(a,b,c),_orient(a,b,d),_orient(c,d,a),_orient(c,d,b)
    return (o1==0 or o2==0 or (o1>0)!=(o2>0)) and (o3==0 or o4==0 or (o3>0)!=(o4>0))

def _segment_distance(a,b,c,d):
    if _segments_intersect(a,b,c,d):return 0.0
    return min(_point_segment_distance(a,c,d),_point_segment_distance(b,c,d),
               _point_segment_distance(c,a,b),_point_segment_distance(d,a,b))

def preflight_drc(design, project, rules=None):
    rules={**RULES, **(rules or {})}
    issues=[]
    def add(level,code,message,refs=None):
        issues.append({"level":level,"code":code,"message":message,"parts":list(refs or [])})
    width=float(design.get("width_mm",0)); height=float(design.get("height_mm",0))
    pads=design.get("pads",[]); routes=design.get("routes",[])
    for issue in design.get("issues",[]):
        if issue.get("level")=="block":
            add("block","router_"+issue.get("code","issue"),issue.get("message","خطای مسیریابی"),issue.get("parts",[]))
    if design.get("unrouted_nets"):
        add("block","unrouted_nets","شبکه‌های بدون مسیر: "+", ".join(design["unrouted_nets"]))
    if design.get("floating_nets"):
        add("block","floating_nets","شبکه‌های تک‌پایه / شناور: "+", ".join(design["floating_nets"]))
    unverified=[]
    for audit in design.get("package_audits",[]):
        if not (audit.get("verified") and audit.get("pinout_verified") and
                (audit.get("tab_verified", True) or not audit.get("auxiliary_contacts"))):
            unverified.append(audit.get("ref","?"))
    if unverified:
        add("block","unverified_footprints",
            "برای ساخت، فوت‌پرینت/پین‌مپ این قطعات هنوز با دیتاشیت شماره‌قطعه دقیق تأیید نشده است: "+", ".join(unverified),
            unverified)
    min_ring=float(rules["min_annular_ring_mm"])
    min_clear=float(rules["min_clearance_mm"])
    min_hole=float(rules["min_hole_clearance_mm"])
    min_edge=float(rules["min_edge_clearance_mm"])
    min_track=float(rules["min_track_width_mm"])
    for p in pads:
        ref=p.get("ref","?")
        pad=float(p.get("pad_mm",0)); drill=float(p.get("drill_mm",0))
        ring=(pad-drill)/2
        if ring < min_ring-1e-9:
            add("block","annular_ring",
                f"حلقه مسی دور سوراخ پایه {p.get('physical_pin','?')} از {min_ring:.2f} mm کمتر است ({ring:.2f} mm).",[ref])
        x=float(p["x_mm"]); y=float(p["y_mm"])
        edge=min(x-pad/2, y-pad/2, width-x-pad/2, height-y-pad/2)
        if edge < min_edge-1e-9:
            add("block","pad_edge_clearance",
                f"پد پایه {p.get('physical_pin','?')} از لبه برد فقط {edge:.2f} mm فاصله دارد؛ حداقل {min_edge:.2f} mm است.",[ref])
    for i,a in enumerate(pads):
        for b in pads[i+1:]:
            d=_dist((a["x_mm"],a["y_mm"]),(b["x_mm"],b["y_mm"]))
            if a.get("net")!=b.get("net"):
                copper=d-(float(a.get("pad_mm",0))+float(b.get("pad_mm",0)))/2
                if copper < min_clear-1e-9:
                    add("block","pad_clearance",
                        f"فاصله مسی پدهای {a['ref']}.{a['physical_pin']} و {b['ref']}.{b['physical_pin']} برابر {copper:.2f} mm است؛ حداقل {min_clear:.2f} mm لازم است.",
                        [a["ref"],b["ref"]])
            hole=d-(float(a.get("drill_mm",0))+float(b.get("drill_mm",0)))/2
            if hole < min_hole-1e-9:
                add("block","hole_clearance",
                    f"فاصله لبه سوراخ‌های {a['ref']}.{a['physical_pin']} و {b['ref']}.{b['physical_pin']} برابر {hole:.2f} mm است؛ حداقل {min_hole:.2f} mm لازم است.",
                    [a["ref"],b["ref"]])
    segments=[]
    for route in routes:
        pts=route.get("points",[]); layer=route.get("layer",0); net=route.get("net","?")
        tw=float(route.get("width_mm",0))
        if tw < min_track-1e-9:
            add("block","track_width",f"عرض مسیر شبکه {net} برابر {tw:.2f} mm است؛ حداقل {min_track:.2f} mm لازم است.")
        for a,b in zip(pts,pts[1:]):
            a=(float(a[0]),float(a[1])); b=(float(b[0]),float(b[1]))
            for q in (a,b):
                edge=min(q[0],q[1],width-q[0],height-q[1])-tw/2
                if edge < min_edge-1e-9:
                    add("block","track_edge_clearance",f"مسیر شبکه {net} به لبه برد نزدیک است؛ فاصله مس تا لبه {edge:.2f} mm است.")
            segments.append({"a":a,"b":b,"layer":layer,"net":net,"width":tw})
    for seg in segments:
        for pad in pads:
            if seg["net"]==pad.get("net"):continue
            d=_point_segment_distance((pad["x_mm"],pad["y_mm"]),seg["a"],seg["b"])
            clearance=d-float(pad.get("pad_mm",0))/2-seg["width"]/2
            if clearance < min_clear-1e-9:
                add("block","track_pad_clearance",
                    f"مسیر شبکه {seg['net']} به پد {pad['ref']}.{pad['physical_pin']} از شبکه {pad.get('net')} نزدیک است ({clearance:.2f} mm).",
                    [pad["ref"]])
    for i,a in enumerate(segments):
        for b in segments[i+1:]:
            if a["layer"]!=b["layer"] or a["net"]==b["net"]:continue
            d=_segment_distance(a["a"],a["b"],b["a"],b["b"])
            clearance=d-(a["width"]+b["width"])/2
            if clearance < min_clear-1e-9:
                add("block","track_track_clearance",
                    f"مسیرهای دو شبکه متفاوت {a['net']} و {b['net']} در لایه {a['layer']} فقط {clearance:.2f} mm فاصله دارند.")
    blocks=sum(1 for x in issues if x["level"]=="block")
    warnings=sum(1 for x in issues if x["level"]=="warning")
    passed=blocks==0
    return {
        "passed":passed, "blocking_count":blocks, "warning_count":warnings,
        "issues":issues, "rules":rules, "unverified_parts":unverified,
        "fabrication_release_eligible": bool(passed and not unverified and design.get("routing_complete")),
        "native_kicad_drc_required":True, "fabrication_ready":False,
        "status_fa":"پیش‌بررسی هندسی/اتصال بدون خطای مسدودکننده" if passed else "پیش‌بررسی دارای خطای مسدودکننده",
        "note_fa":"این موتور پیش‌بررسی مکمل است، نه جایگزین DRC خود KiCad. پس از بازکردن برد، قواعد .kicad_dru را بررسی/وارد و DRC بومی KiCad را اجرا کنید. ظرفیت جریان، افزایش دما، امپدانس، پلن زمین، EMI، ایمنی و الزامات سازنده برد هنوز نیازمند بررسی مهندسی جداگانه‌اند."
    }

def render_kicad_dru(rules=None):
    r={**RULES,**(rules or {})}
    return (
        "(version 1)\n"
        "# Behzad Metal Lab v1.1 - conservative 2-layer through-hole starter rules.\n"
        "# Review these values in KiCad Board Setup and with the chosen PCB fabricator.\n"
        f'(rule "Minimum track width" (condition "A.Type == \'Track\'") (constraint track_width (min {r["min_track_width_mm"]:.3f}mm)))\n'
        f'(rule "Track-to-track copper clearance" (condition "A.Type == \'Track\' && B.Type == \'Track\' && A.Net != B.Net") (constraint clearance (min {r["min_clearance_mm"]:.3f}mm)))\n'
        f'(rule "Pad-to-pad copper clearance" (condition "A.Type == \'Pad\' && B.Type == \'Pad\' && A.Net != B.Net") (constraint clearance (min {r["min_clearance_mm"]:.3f}mm)))\n'
        f'(rule "Track-to-pad copper clearance" (condition "A.Type == \'Pad\' && B.Type == \'Track\' && A.Net != B.Net") (constraint clearance (min {r["min_clearance_mm"]:.3f}mm)))\n'
        f'(rule "Minimum annular ring" (condition "A.Type == \'Pad\' && A.Pad_Type == \'Through-hole\'") (constraint annular_width (min {r["min_annular_ring_mm"]:.3f}mm)))\n'
        f'(rule "Minimum hole-to-hole clearance" (condition "A.Type == \'Pad\' && B.Type == \'Pad\'") (constraint hole_to_hole (min {r["min_hole_clearance_mm"]:.3f}mm)))\n'
        f'(rule "Drilled hole-to-copper clearance" (condition "A.Type == \'Pad\' && A.Pad_Type == \'Through-hole\' && B.Type == \'Track\' && A.Net != B.Net") (constraint hole_clearance (min {r["min_hole_clearance_mm"]:.3f}mm)))\n'
        f'(rule "Copper-to-board-edge clearance" (condition "A.Type == \'Track\' || A.Type == \'Pad\'") (constraint edge_clearance (min {r["min_edge_clearance_mm"]:.3f}mm)))\n'
    )

def render_kicad_board(design, project, models=None, linked=False):
    models=models or {}
    if linked:
        from cad_handoff import sym_id, sym_uuid, ROOT_UUID
    width=float(design["width_mm"]); height=float(design["height_mm"])
    pads_by_ref=defaultdict(list)
    for p in design.get("pads",[]):pads_by_ref[p["ref"]].append(p)
    net_names=sorted({p.get("net","") for p in design.get("pads",[]) if p.get("net")})
    net_id={n:i+1 for i,n in enumerate(net_names)}
    lines=[
        "(kicad_pcb", "  (version 20240108)", '  (generator "pcbnew")',
        "  (general (thickness 1.6))", '  (paper "A4")', "  (layers",
        '    (0 "F.Cu" signal)', '    (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user)', '    (33 "F.Adhes" user)',
        '    (34 "B.Paste" user)', '    (35 "F.Paste" user)',
        '    (36 "B.SilkS" user)', '    (37 "F.SilkS" user)',
        '    (38 "B.Mask" user)', '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)', '    (46 "B.CrtYd" user)',
        '    (47 "F.CrtYd" user)', '    (48 "B.Fab" user)', '    (49 "F.Fab" user)',
        "  )", "  (setup (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no) (tenting front back))",
        '  (net 0 "")'
    ]
    for n,i in net_id.items():lines.append(f'  (net {i} "{_esc("/"+n if linked else n)}")')
    parts={p["id"]:p for p in project.get("parts",[])}
    for ref,pos in sorted(design.get("placements",{}).items()):
        part=parts.get(ref,{})
        fp=design.get("footprints",{}).get(ref,{})
        bw=float(fp.get("body_w",6)); bh=float(fp.get("body_h",4))
        angle=float(pos.get("rotation_deg",0)); rad=math.radians(angle)
        def rot(x,y):return (x*math.cos(rad)-y*math.sin(rad),x*math.sin(rad)+y*math.cos(rad))
        corners=[(-bw/2,-bh/2),(bw/2,-bh/2),(bw/2,bh/2),(-bw/2,bh/2)]
        pts=" ".join(f"(xy {x:.4f} {y:.4f})" for x,y in corners)
        value=str(part.get("value",part.get("type","")))
        if linked:value=f'{part.get("type", "")} {part.get("value", "")}'
        pname=fp.get("package_name",fp.get("id","GENERIC"))
        fpid="Behzad:"+str(fp.get("id",pname)).replace(" ","_")
        uid=_uid("footprint:"+ref)
        if linked:fpid="Behzad:"+sym_id(ref)
        lines.extend([
            f'  (footprint "{_esc(fpid)}"', '    (layer "F.Cu")',
            f'    (at {float(pos["x_mm"]):.4f} {float(pos["y_mm"]):.4f} {-angle:.4f})',
            f'    (property "Reference" "{_esc(ref)}" (at 0 {-bh/2-1.6:.4f} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
            f'    (property "Value" "{_esc(value)}" (at 0 {bh/2+1.6:.4f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            '    (attr through_hole)',
            f'    (fp_poly (pts {pts}) (stroke (width 0.12) (type default)) (fill none) (layer "F.Fab") (uuid "{_uid("fab:"+ref)}"))',
            f'    (fp_poly (pts {pts}) (stroke (width 0.15) (type default)) (fill none) (layer "F.SilkS") (uuid "{_uid("silk:"+ref)}"))'
        ])
        for pad in sorted(pads_by_ref.get(ref,[]),key=lambda x:int(x.get("physical_pin",1))):
            lx=float(pad["x_mm"])-float(pos["x_mm"]); ly=float(pad["y_mm"])-float(pos["y_mm"])
            lx,ly=lx*math.cos(rad)+ly*math.sin(rad),-lx*math.sin(rad)+ly*math.cos(rad)
            size=float(pad.get("pad_mm",1.8)); drill=float(pad.get("drill_mm",.8))
            ni=net_id.get(pad.get("net",""),0); nn=_esc(("/" if linked and pad.get("net") else "")+pad.get("net","")); num=_esc(pad.get("physical_pin","1"))
            lines.append(
                f'    (pad "{num}" thru_hole circle (at {lx:.4f} {ly:.4f}) '
                f'(size {size:.3f} {size:.3f}) (drill {drill:.3f}) '
                f'(layers "*.Cu" "*.Mask") (net {ni} "{nn}") (uuid "{_uid("pad:"+ref+":"+num)}"))'
            )
        if linked:lines.append(f'    (path "/{ROOT_UUID}/{sym_uuid(ref)}")')
        if ref in models:
            b=models[ref];lines.append(f'    (model "${{KIPRJMOD}}/models/{b["id"]}.step" (offset (xyz {b["x"]} {b["y"]} {b["z"]})) (scale (xyz 1 1 1)) (rotate (xyz 0 0 {b["rz"]})))')
        lines.extend(['    (uuid "'+uid+'")','  )'])
    lines.append(f'  (gr_rect (start 0 0) (end {width:.4f} {height:.4f}) (stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{_uid("outline")}"))')
    for ri,route in enumerate(design.get("routes",[])):
        pts=route.get("points",[])
        if len(pts)<2:continue
        layer="F.Cu" if int(route.get("layer",0))==0 else "B.Cu"
        ni=net_id.get(route.get("net",""),0)
        for si,(a,b) in enumerate(zip(pts,pts[1:])):
            lines.append(f'  (segment (start {float(a[0]):.4f} {float(a[1]):.4f}) (end {float(b[0]):.4f} {float(b[1]):.4f}) (width {float(route.get("width_mm",.5)):.3f}) (layer "{layer}") (net {ni}) (uuid "{_uid(f"seg:{ri}:{si}")}"))')
    lines.append(")")
    return "\n".join(lines)+"\n"

def export_kicad_bundle(design, project, drc=None):
    from pcb_design import export_bundle
    base=export_bundle(design,project)
    out=io.BytesIO()
    readme=(
        "Behzad Metal Lab v1.1 - KiCad handoff\n"
        "Open Behzad_Metal_Lab.kicad_pcb in KiCad PCB Editor.\n"
        "The matching .kicad_dru file contains conservative starter constraints.\n"
        "Run KiCad's native DRC and inspect every footprint, pad, drill, track, edge and net before fabrication.\n\n"
        "IMPORTANT: This is a draft handoff, not a certified manufacturing release. Generic footprints are explicitly blocked by the preflight gate. "
        "No fabrication house profile, current/thermal analysis, controlled impedance, solder-mask/paste validation or native KiCad CLI DRC was executed by this package.\n"
    )
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        with zipfile.ZipFile(io.BytesIO(base),"r") as src:
            for name in src.namelist():z.writestr(name,src.read(name))
        z.writestr("Behzad_Metal_Lab.kicad_pcb",render_kicad_board(design,project))
        z.writestr("Behzad_Metal_Lab.kicad_dru",render_kicad_dru((drc or {}).get("rules")))
        z.writestr("DRC_PRECHECK_FA.json",json.dumps(drc or {},ensure_ascii=False,indent=2))
        z.writestr("README_KICAD_FA.txt",readme)
    return out.getvalue()
