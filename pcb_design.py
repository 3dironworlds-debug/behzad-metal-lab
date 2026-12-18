"""Preliminary through-hole PCB placement, two-layer grid autorouter and fabrication export.

Footprints are generic teaching footprints. Verify every package against its datasheet
before manufacturing; the autorouter is a lightweight prototype, not a certified EDA DRC.
"""
import csv
import heapq
import io
import json
import math
import zipfile
from collections import defaultdict
from engine import PARTS
from package_library import package_for, audit_package

GRID = 0.5


def footprint_for(part):
    """Return selected physical package geometry and physical-to-logical pin mapping."""
    count=len(PARTS[part["type"]]["pins"])
    profile=package_for(part,count)
    if len(profile.get("pads",[])) != count:
        profile=package_for({**part,"package_id":None},count)
    return profile


def _nets(project):
    parent={(p["id"],i):(p["id"],i) for p in project.get("parts",[]) for i in range(len(PARTS[p["type"]]["pins"]))}
    def root(x):
        while parent[x] != x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    for w in project.get("wires",[]):
        a=(w["a"],int(w["pa"])); b=(w["b"],int(w["pb"]))
        if a not in parent or b not in parent: raise ValueError("سیم به پایه نامعتبر متصل شده است.")
        parent[root(a)]=root(b)
    groups=defaultdict(list)
    for key in parent: groups[root(key)].append(key)
    ordered=sorted(groups.values(),key=lambda g:(-len(g),sorted(g)[0]))
    return {f"N{i+1}":sorted(g) for i,g in enumerate(ordered)}


def _rotate(x,y,deg):
    a=math.radians(deg); return x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)


def _auto_place(parts, width, height, margin, gap):
    # Grid placement leaves routing corridors between footprints instead of tightly packing them.
    cols = min(6, max(3, int(math.ceil(math.sqrt(len(parts) * width / height)))))
    rows = int(math.ceil(len(parts) / cols))
    cell_w = (width - 2 * margin) / cols
    cell_h = (height - 2 * margin) / max(1, rows)
    items = sorted(parts, key=lambda p: max(footprint_for(p)["body_w"], footprint_for(p)["body_h"]), reverse=True)
    out = {}
    for i, p in enumerate(items):
        fp = footprint_for(p)
        col, row = i % cols, i // cols
        if fp["body_w"] + gap > cell_w or fp["body_h"] + gap > cell_h:
            raise ValueError("برای قطعه بزرگ‌تر، ابعاد برد را افزایش دهید یا footprint مناسب انتخاب کنید.")
        out[p["id"]] = {"x_mm": margin + col * cell_w + cell_w / 2,
                         "y_mm": margin + row * cell_h + cell_h / 2,
                         "rotation_deg": 0}
    return out


def _pad_list(parts, placements):
    result=[]
    for p in parts:
        fp=footprint_for(p); pos=placements[p["id"]]
        mapping=fp.get("physical_to_logical", list(range(len(fp["pads"]))))
        physical_names=fp.get("physical_pin_names_fa", [])
        pin_numbers=fp.get("pin_numbers", list(range(1, len(fp["pads"])+1)))
        for physical_idx,(dx,dy) in enumerate(fp["pads"]):
            logical_idx=mapping[physical_idx]
            rx,ry=_rotate(dx,dy,pos.get("rotation_deg",0))
            result.append({"ref":p["id"],"pin":logical_idx,"physical_pin":pin_numbers[physical_idx],
                           "pin_name":PARTS[p["type"]].get("pins_fa", PARTS[p["type"]]["pins"])[logical_idx],
                           "package_pin_name_fa":physical_names[physical_idx] if physical_idx < len(physical_names) else f"پایه {pin_numbers[physical_idx]}",
                           "x_mm":pos["x_mm"]+rx,"y_mm":pos["y_mm"]+ry,
                           "pad_mm":fp["pad"],"drill_mm":fp["drill"],"net":None})
    return result


def _grid_point(x,y): return (int(round(x/GRID)),int(round(y/GRID)))
def _mm_point(q): return [round(q[0]*GRID,3),round(q[1]*GRID,3)]


def _astar(start, goal, blocked, max_x, max_y):
    if start==goal: return [start]
    sx,sy=start;gx,gy=goal
    if not (0<=sx<=max_x and 0<=sy<=max_y and 0<=gx<=max_x and 0<=gy<=max_y): return None
    blocked=set(blocked);blocked.discard(start);blocked.discard(goal)
    heap=[(abs(gx-sx)+abs(gy-sy),0,start,None)]
    best={(start,None):0};came={};end=None
    while heap:
        _,cost,node,direction=heapq.heappop(heap)
        state=(node,direction)
        if cost!=best.get(state):continue
        if node==goal: end=state;break
        x,y=node
        for nd,(dx,dy) in enumerate(((1,0),(-1,0),(0,1),(0,-1))):
            q=(x+dx,y+dy)
            if not (0<=q[0]<=max_x and 0<=q[1]<=max_y) or (q in blocked and q!=goal):continue
            nc=cost+1+(0.25 if direction is not None and direction!=nd else 0)
            ns=(q,nd)
            if nc<best.get(ns,1e30):
                best[ns]=nc;came[ns]=state
                h=abs(gx-q[0])+abs(gy-q[1])
                heapq.heappush(heap,(nc+h,nc,q,nd))
    if end is None:return None
    path=[];cur=end
    while cur in came:
        path.append(cur[0]);cur=came[cur]
    path.append(start);path.reverse()
    # Collapse collinear intermediate grid points.
    compact=[]
    for q in path:
        if len(compact)>=2:
            a,b=compact[-2],compact[-1]
            if (b[0]-a[0])*(q[1]-b[1])==(b[1]-a[1])*(q[0]-b[0]):compact[-1]=q;continue
        compact.append(q)
    return compact


def _inflate(cells, point, radius_cells, max_x, max_y):
    x,y=point
    for dx in range(-radius_cells,radius_cells+1):
        for dy in range(-radius_cells,radius_cells+1):
            if dx*dx+dy*dy <= radius_cells*radius_cells:
                q=(x+dx,y+dy)
                if 0<=q[0]<=max_x and 0<=q[1]<=max_y:cells.add(q)


def design(project, options=None):
    options=options or {}
    parts=project.get("parts",[])
    part_by_id={p['id']:p for p in parts}
    def fa_title(ident):
        part=part_by_id.get(ident)
        if not part:return str(ident)
        meta=PARTS[part['type']]
        return f"{meta.get('name_fa',meta['name'])} {ident}"
    if not parts: raise ValueError("برای طراحی PCB ابتدا قطعاتی به پروژه اضافه کنید.")
    if len(parts)>80: raise ValueError("حداکثر ۸۰ قطعه در طراحی PCB پشتیبانی می‌شود.")
    width=float(options.get("width_mm",160));height=float(options.get("height_mm",120))
    if not 40<=width<=300 or not 30<=height<=250: raise ValueError("ابعاد برد خارج از محدوده ۴۰×۳۰ تا ۳۰۰×۲۵۰ میلی‌متر است.")
    margin=4.0;gap=5.0
    placements=options.get("placements") or _auto_place(parts,width,height,margin,gap)
    for p in parts:
        if p["id"] not in placements: raise ValueError("جایگاه PCB برای قطعه "+p["id"]+" موجود نیست.")
        pos=placements[p["id"]]
        for key in ("x_mm","y_mm","rotation_deg"):
            if not isinstance(pos.get(key), (int,float)) or not math.isfinite(pos[key]):raise ValueError("مختصات PCB نامعتبر است.")
    pads=_pad_list(parts,placements)
    pin_net={}
    for net,pins in _nets(project).items():
        for pin in pins:pin_net[pin]=net
    for pad in pads:pad["net"]=pin_net[(pad["ref"],pad["pin"])]
    issues=[]
    package_audits=[]
    for p in parts:
        pa=audit_package(p, PARTS[p["type"]].get("pins_fa", PARTS[p["type"]]["pins"]))
        package_audits.append({"ref":p["id"],"package_id":pa["profile"]["id"],"package_name_fa":pa["profile"]["name_fa"],
                               "verified":pa["profile"].get("verified",False),"pinout_verified":pa["profile"].get("pinout_verified",False),"pin_number_kind":pa["profile"].get("pin_number_kind","generic_terminal"),
                               "pin_rows":pa["pin_rows"],"auxiliary_contacts":pa.get("auxiliary_contacts",[]),"source":pa["profile"].get("source"),
                               "source_note_fa":pa["profile"].get("source_note_fa"),"caveat_fa":pa["profile"].get("caveat_fa")})
        for issue in pa["issues"]:
            issues.append({"level":issue["level"],"code":issue["code"],"parts":[p["id"]],"message":issue["message"]})
    for p in parts:
        fp=footprint_for(p);pos=placements[p["id"]];rot=pos["rotation_deg"]%180
        bw,bh=(fp["body_w"],fp["body_h"]) if rot==0 else (fp["body_h"],fp["body_w"])
        if pos["x_mm"]-bw/2<margin or pos["x_mm"]+bw/2>width-margin or pos["y_mm"]-bh/2<margin or pos["y_mm"]+bh/2>height-margin:
            issues.append({"level":"block","code":"edge","parts":[p["id"]],"message":f"{fa_title(p['id'])}: بدنه از حاشیه امن برد خارج شده است."})
    boxes=[]
    for p in parts:
        fp=footprint_for(p);pos=placements[p["id"]];bw,bh=(fp["body_w"],fp["body_h"]) if int(pos["rotation_deg"])%180==0 else (fp["body_h"],fp["body_w"])
        boxes.append((p["id"],pos["x_mm"],pos["y_mm"],bw,bh))
    for i,a in enumerate(boxes):
        for b in boxes[i+1:]:
            if abs(a[1]-b[1])<(a[3]+b[3])/2+1.0 and abs(a[2]-b[2])<(a[4]+b[4])/2+1.0:
                issues.append({"level":"warning","code":"overlap","parts":[a[0],b[0]],"message":f"فاصله بدنه {fa_title(a[0])} و {fa_title(b[0])} کم است یا هم‌پوشانی دارند."})
    for i,a in enumerate(pads):
        for b in pads[i+1:]:
            if a["net"]!=b["net"]:
                dist=math.hypot(a["x_mm"]-b["x_mm"],a["y_mm"]-b["y_mm"])
                if dist < (a["pad_mm"]+b["pad_mm"])/2 + .35:
                    issues.append({"level":"warning","code":"pad_clearance","parts":[a["ref"],b["ref"]],"message":f"فاصله پدهای {fa_title(a['ref'])} و {fa_title(b['ref'])} برای کلیرنس معمول PCB کم است."})
    max_x=int(width/GRID);max_y=int(height/GRID)
    pad_by_net=defaultdict(list)
    for pad in pads:pad_by_net[pad["net"]].append(pad)
    track_by_layer={0:defaultdict(set),1:defaultdict(set)}
    routes=[];unrouted=[];track_width=float(options.get("track_width_mm",.7));clearance=float(options.get("clearance_mm",.2))
    if not .2<=track_width<=2.0 or not .2<=clearance<=1.5:raise ValueError("عرض مسیر یا کلیرنس نامعتبر است.")
    net_order=sorted(pad_by_net.items(),key=lambda kv:-len(kv[1]))
    for net,netpads in net_order:
        if len(netpads)<2:continue
        root=netpads[0];net_routes=[];ok=True
        for pad in netpads[1:]:
            candidates=[]
            for layer in (0,1):
                blocked=set().union(*(cells for other_net,cells in track_by_layer[layer].items() if other_net!=net))
                for other_pad in pads:
                    if other_pad["net"] != net:
                        q=_grid_point(other_pad["x_mm"],other_pad["y_mm"])
                        rad=int(math.floor((other_pad["pad_mm"]/2+clearance+track_width/2)/GRID))
                        _inflate(blocked,q,rad,max_x,max_y)
                start=_grid_point(root["x_mm"],root["y_mm"]);goal=_grid_point(pad["x_mm"],pad["y_mm"])
                path=_astar(start,goal,blocked,max_x,max_y)
                if path:candidates.append((len(path),layer,path))
            if not candidates:
                ok=False;break
            _,layer,path=min(candidates,key=lambda x:x[0])
            net_routes.append({"net":net,"layer":layer,"width_mm":track_width,"points":[_mm_point(q) for q in path]})
        if ok:
            routes.extend(net_routes)
            rad=max(1,int(math.ceil((track_width+clearance)/2/GRID)))
            for route in net_routes:
                for point in route["points"]:
                    _inflate(track_by_layer[route["layer"]][net],_grid_point(*point),rad,max_x,max_y)
        else:
            unrouted.append(net)
            issues.append({"level":"block","code":"unrouted","parts":sorted({p["ref"] for p in netpads}),"message":f"شبکه {net} بین {', '.join(fa_title(x) for x in sorted({p['ref'] for p in netpads}))} به‌صورت خودکار مسیریابی نشد؛ باید جانمایی یا اندازه برد را تغییر دهید."})
    floating=[net for net,ps in pad_by_net.items() if len(ps)==1]
    for net in floating:
        p=pad_by_net[net][0]
        issues.append({"level":"warning","code":"single_pin_net","parts":[p["ref"]],"message":f"شبکه {net} فقط یک پایه از {fa_title(p['ref'])} دارد و به پایه دیگری متصل نیست."})
    bom=[]
    for p in parts:
        fp=footprint_for(p)
        bom.append({"reference":p["id"],"value":p.get("value"),"type":p["type"],"name_fa":PARTS[p["type"]].get("name_fa",PARTS[p["type"]]["name"]),"footprint":fp.get("package_name",fp.get("id","GENERIC")),"package_name_fa":fp.get("name_fa","بسته عمومی"),"verified":fp.get("verified",False)})
    route_nets=sorted({r["net"] for r in routes})
    blocking=any(x["level"]=="block" for x in issues)
    return {"width_mm":width,"height_mm":height,"layers":2,"track_width_mm":track_width,"placements":placements,"pads":pads,"routes":routes,
            "footprints":{p["id"]:footprint_for(p) for p in parts}, "package_audits":package_audits,"bom":bom,"issues":issues,"unrouted_nets":unrouted,"floating_nets":floating,
            "routed_net_count":len(route_nets),"total_net_count":len(pad_by_net),
            "routing_complete":not blocking and not floating,
            "manufacturing_ready":False,
            "note":"Footprintها عمومی و Through-hole هستند. مسیر‌یاب شبکه‌ای دو لایه برای طرح اولیه است. حتی با کامل بودن مسیرها، این بسته تأیید ساخت نیست؛ footprint، pinout، قوانین سازنده، پلن زمین، پهنای مسیر جریان قدرت، حرارتی، DRC و Gerberها باید در KiCad یا EDA معتبر بازبینی شوند."}


def _gerber_xy(x,y):return f"X{int(round(x*10000))}Y{int(round(y*10000))}"


def export_bundle(design_data, project):
    width=design_data["width_mm"];height=design_data["height_mm"]
    def gerber(layer):
        lines=["G04 Behzad Metal Lab preliminary PCB export*","%FSLAX44Y44*%","%MOMM*%","%LPD*%",
               "%ADD10C,1.800*%","%ADD11C,2.000*%","%ADD12C,2.200*%",
               f"%ADD20C,{design_data['track_width_mm']:.3f}*%","%ADD14C,0.100*%"]
        lines.append("D10*")
        for p in design_data["pads"]:
            ap=10 if p["pad_mm"]<=1.8 else (11 if p["pad_mm"]<=2.0 else 12)
            lines.append(f"D{ap}*{_gerber_xy(p['x_mm'],p['y_mm'])}D03*")
        lines.append("D20*")
        for route in design_data["routes"]:
            if route["layer"]!=layer:continue
            pts=route["points"]
            if len(pts)<2:continue
            lines.append(_gerber_xy(*pts[0])+"D02*")
            for q in pts[1:]:lines.append(_gerber_xy(*q)+"D01*")
        lines.append("M02*")
        return "\n".join(lines)+"\n"
    outline=["G04 Board outline*","%FSLAX44Y44*%","%MOMM*%","%ADD14C,0.100*%","D14*",
             _gerber_xy(0,0)+"D02*",_gerber_xy(width,0)+"D01*",_gerber_xy(width,height)+"D01*",
             _gerber_xy(0,height)+"D01*",_gerber_xy(0,0)+"D01*","M02*"]
    drills=defaultdict(list)
    for p in design_data["pads"]:drills[round(p["drill_mm"],3)].append(p)
    drill_lines=["M48","METRIC,TZ"]
    tools={d:i+1 for i,d in enumerate(sorted(drills))}
    for d,i in tools.items():drill_lines.append(f"T{i:02d}C{d:.3f}")
    drill_lines.append("%");drill_lines.append("G90")
    for d,items in drills.items():
        drill_lines.append(f"T{tools[d]:02d}")
        for p in items:drill_lines.append(f"X{p['x_mm']:.3f}Y{p['y_mm']:.3f}")
    drill_lines.append("M30")
    bom_io=io.StringIO();w=csv.DictWriter(bom_io,fieldnames=["reference","value","type","name_fa","footprint","package_name_fa","verified"]);w.writeheader();w.writerows(design_data["bom"])
    bom_fa_io=io.StringIO();w=csv.writer(bom_fa_io);w.writerow(["شناسه قطعه","نام فارسی قطعه","مقدار","نوع فنی","فوت‌پرینت"])
    for item in design_data["bom"]:w.writerow([item["reference"],item.get("name_fa",item["type"]),item.get("value"),item["type"],item["footprint"]])
    place_io=io.StringIO();w=csv.writer(place_io);w.writerow(["reference","x_mm","y_mm","rotation_deg"])
    for ref,pos in design_data["placements"].items():w.writerow([ref,pos["x_mm"],pos["y_mm"],pos["rotation_deg"]])
    pinmap_io=io.StringIO();w=csv.writer(pinmap_io);w.writerow(["شناسه قطعه","بسته","شماره پایه/ترمینال فیزیکی","نام فیزیکی","شماره پایه منطقی","نام پایه شماتیک","گره"])
    for audit in design_data.get("package_audits",[]):
        for row in audit.get("pin_rows",[]):
            pad=next((x for x in design_data["pads"] if x["ref"]==audit["ref"] and x["physical_pin"]==row["physical_pin"]),{})
            w.writerow([audit["ref"],audit["package_name_fa"],row["physical_pin"],row["physical_name_fa"],row["logical_index"]+1,row["logical_name_fa"],pad.get("net","")])
        for row in audit.get("auxiliary_contacts",[]):
            w.writerow([audit["ref"],audit["package_name_fa"],row["physical_pin"],row["physical_name_fa"],row["logical_index"]+1,row["logical_name_fa"],"زبانه متصل به پایه منطقی؛ پد جداگانه ندارد"])
    package_manifest=json.dumps(design_data.get("package_audits",[]),ensure_ascii=False,indent=2)
    readme=("Behzad Metal Lab - preliminary PCB bundle\n"
            "Files: top_copper.gtl, bottom_copper.gbl, board_outline.gko, drill.drl, BOM.csv, BOM_FA.csv, placement.csv, PINMAP_FA.csv, package_manifest.json, netlist.json\n"
            f"Board: {width:.1f} x {height:.1f} mm\n"
            f"Routed nets: {design_data['routed_net_count']} / {design_data['total_net_count']}\n"
            f"Unrouted nets: {', '.join(design_data['unrouted_nets']) or 'none'}\n"
            f"DRC issues: {len(design_data['issues'])}\n\n"
            "IMPORTANT: Generic through-hole footprints and prototype autorouting only. This is NOT a certified manufacturing release. Verify all pinouts, pad/drill sizes, clearances, current/thermal constraints and Gerber layers in a professional EDA tool before fabrication.\n")
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("top_copper.gtl",gerber(0));z.writestr("bottom_copper.gbl",gerber(1))
        z.writestr("board_outline.gko","\n".join(outline)+"\n");z.writestr("drill.drl","\n".join(drill_lines)+"\n")
        z.writestr("BOM.csv",bom_io.getvalue());z.writestr("BOM_FA.csv","\ufeff"+bom_fa_io.getvalue());z.writestr("placement.csv",place_io.getvalue());z.writestr("PINMAP_FA.csv","\ufeff"+pinmap_io.getvalue());z.writestr("package_manifest.json",package_manifest)
        z.writestr("netlist.json",json.dumps({"nets":_nets(project),"routes":design_data["routes"]},ensure_ascii=False,indent=2))
        z.writestr("README_FA.txt",readme)
    return out.getvalue()
