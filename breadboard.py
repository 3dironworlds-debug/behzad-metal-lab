"""Conceptual breadboard placement and electrical-strip checks.
This is a teaching abstraction, not a package-specific PCB footprint database."""
from engine import PARTS

def pin_offsets(pin_count, rotation=0):
    if pin_count<=2: offsets=[(-2,0),(2,0)]
    elif pin_count==3: offsets=[(0,-2),(0,0),(0,2)]
    else:
        half=(pin_count+1)//2
        offsets=[(-4,i-half//2) for i in range(half)]
        offsets += [(4,i-(pin_count-half)//2) for i in range(pin_count-half)]
    if rotation%180:
        offsets=[(-dy,dx) for dx,dy in offsets]
    return offsets

def auto_layout(project):
    layout={}
    small_index=0
    three_index=0
    large_index=0
    for p in project.get("parts",[]):
        n=len(PARTS[p["type"]]["pins"])
        if n>=4:
            col=15+10*(large_index%3);row=10;large_index+=1
        elif n==3:
            col=12 if three_index%2==0 else 38
            row=4+6*(three_index//2);three_index+=1
        else:
            col=3 if small_index%2==0 else 46
            row=1+2*(small_index//2);small_index+=1
        layout[p["id"]]={"col":col,"row":row,"rotation":0}
    return layout

def check_layout(project):
    parts=project.get("parts",[])
    layout=project.get("breadboard") or auto_layout(project)
    issues=[]
    occupancy={}
    bodies=[]
    for p in parts:
        ident=p["id"];meta=PARTS[p["type"]];title=f"{meta.get('name_fa',meta['name'])} {ident}";pos=layout.get(ident)
        if not pos:
            issues.append({"code":"missing","level":"warning","parts":[ident],"message":f"{title}: جایگاه روی برد تعیین نشده."})
            continue
        col=int(pos.get("col",0));row=int(pos.get("row",0));rot=int(pos.get("rotation",0))
        if col<2 or col>47 or row<1 or row>18:
            issues.append({"code":"bounds","level":"block","parts":[ident],"message":f"{title}: قطعه از محدوده بردبورد خارج شده است."})
        offsets=pin_offsets(len(PARTS[p["type"]]["pins"]),rot)
        for pin,(dx,dy) in enumerate(offsets):
            x=col+dx;y=row+dy
            if x<0 or x>49 or y<0 or y>19:
                issues.append({"code":"pin_bounds","level":"block","parts":[ident],"message":f"{title}: {meta.get('pins_fa',meta['pins'])[pin]} روی سوراخ قابل استفاده قرار نمی‌گیرد."})
            half=0 if y<10 else 1
            strip=(y,half,(x if half==0 else x)//5)
            occupancy.setdefault(strip,[]).append((ident,pin))
        n_pins=len(offsets)
        width=6 if n_pins>3 else 3 if n_pins==3 else 4
        height=max(2,min(8,round(n_pins*19/24))) if n_pins>3 else 4 if n_pins==3 else 2
        bodies.append((ident,col,row,width,height))
    # Union-find for electrical nets from schematic wires.
    parent={(p["id"],i):(p["id"],i) for p in parts for i in range(len(PARTS[p["type"]]["pins"]))}
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]];k=parent[k]
        return k
    for w in project.get("wires",[]):
        a=(w["a"],w["pa"]);b=(w["b"],w["pb"])
        if a in parent and b in parent:parent[root(a)]=root(b)
    for strip,pins in occupancy.items():
        nets={root(pin) for pin in pins}
        unique_parts={x[0] for x in pins}
        if len(pins)>1 and len(nets)>1:
            issues.append({"code":"strip_short","level":"warning","parts":sorted(unique_parts),"message":"پایه‌هایی از گره‌های الکتریکی متفاوت متعلق به «"+"، ".join(f"{PARTS[next(x['type'] for x in parts if x['id']==ident)].get('name_fa',ident)} {ident}" for ident in sorted(unique_parts))+"» روی یک نوار پنج‌سوراخه بردبورد قرار گرفته‌اند؛ احتمال اتصال ناخواسته وجود دارد."})
    for i,a in enumerate(bodies):
        for b in bodies[i+1:]:
            ia,xa,ya,wa,ha=a;ib,xb,yb,wb,hb=b
            if abs(xa-xb)<(wa+wb)/2 and abs(ya-yb)<(ha+hb)/2:
                issues.append({"code":"overlap","level":"warning","parts":[ia,ib],"message":f"بدنه {PARTS[next(x['type'] for x in parts if x['id']==ia)].get('name_fa',ia)} {ia} و {PARTS[next(x['type'] for x in parts if x['id']==ib)].get('name_fa',ib)} {ib} روی بردبورد با هم تداخل دارند."})
    return {"ok":not any(x["level"]=="block" for x in issues),"issues":issues,"layout":layout,
            "note":"چیدمان بردبورد مفهومی است؛ ریل‌ها، نوارهای پنج‌سوراخه و footprint قطعات در این نسخه به‌صورت آموزشی ساده شده‌اند."}
