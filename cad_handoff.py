"""Portable KiCad draft with editable connectivity schematic, local libraries and STEP assets."""
import io, json, zipfile, math, re, hashlib, xml.etree.ElementTree as ET
from collections import defaultdict
from engine import PARTS
from pcb_design import footprint_for
from cad_step import binding,get_model
from kicad_export import _uid,_esc,render_kicad_board,export_kicad_bundle
NAME='Behzad_Metal_Lab'
ROOT_UUID=_uid('v14-root-sheet')

def topology_audit(project, design):
    parts=project['parts']; ids=[p['id'] for p in parts]
    if len(set(ids))!=len(ids):raise ValueError('شناسه تکراری قطعه')
    mapping={}; errors=[]; graph={}
    for p in parts:
        fp=footprint_for(p); count=len(PARTS[p['type']]['pins'])
        logical=fp.get('physical_to_logical',list(range(count))); nums=fp.get('pin_numbers',list(range(1,count+1)))
        if sorted(logical)!=list(range(count)) or len(set(nums))!=count:raise ValueError('پین‌مپ نامعتبر: '+p['id'])
        for i,j in enumerate(logical):mapping[(p['id'],j)]=(p['id'],str(nums[i]));graph[(p['id'],j)]=set()
    for w in project['wires']:
        a=(w['a'],w['pa']);b=(w['b'],w['pb']);graph[a].add(b);graph[b].add(a)
    expected=[]; seen=set()
    for node in sorted(graph):
        if node in seen:continue
        stack=[node]; group=set()
        while stack:
            n=stack.pop()
            if n in seen:continue
            seen.add(n);group.add(mapping[n]);stack.extend(graph[n]-seen)
        expected.append(frozenset(group))
    actual=defaultdict(set); pads=set()
    for pad in design['pads']:
        pin=(pad['ref'],str(pad['physical_pin']))
        if pin in pads:errors.append('پد تکراری: '+'.'.join(pin))
        pads.add(pin); actual[str(pad['net'])].add(pin)
        if mapping.get((pad['ref'],pad['pin']))!=pin:errors.append('نگاشت پایه اشتباه: '+'.'.join(pin))
    for group in expected:
        if group not in map(frozenset,actual.values()):errors.append('شبکه متفاوت یا ناقص: '+', '.join('.'.join(x) for x in sorted(group)))
    for net,group in actual.items():
        if frozenset(group) not in expected:errors.append('شبکه PCB ناسازگار: '+net)
    if set(mapping.values())!=pads:errors.append('مجموعه پایه‌ها و پدها برابر نیست.')
    return {'passed':not errors,'errors_fa':errors,'schematic_nets':len(expected),'pcb_nets':len(actual),'physical_pins':len(mapping),'note_fa':'فقط تطابق توپولوژی پایه‌ها بررسی می‌شود؛ سلامت مسیرهای مسی، ERC و DRC مستقل هستند.'}

def sym_id(ref):return 'Part_'+hashlib.sha256(ref.encode()).hexdigest()[:12]
def sym_uuid(ref):return _uid('sch:'+ref)
def effects(size=1,extra=''):return f'(effects (font (size {size} {size})) {extra})'
def symbol_data(part,fp):
    ref=part['id'];sid=sym_id(ref);nums=fp.get('pin_numbers',list(range(1,len(fp['pads'])+1)));mapping=fp.get('physical_to_logical',list(range(len(nums))))
    names=PARTS[part['type']]['pins']; pins=[]
    for i,(num,j) in enumerate(zip(nums,mapping)):
        y=round((len(nums)-1)*1.27-i*2.54,4);pins.append((str(num),names[j],y))
    h=max(3.81,len(pins)*1.27+1.27)
    props=f'(property "Reference" "{_esc(re.match(r"[A-Za-z]+",ref).group() if re.match(r"[A-Za-z]+",ref) else "U")}" (at 0 {h+2.54} 0) {effects()}) (property "Value" "{_esc(ref)}" (at 0 {-h-2.54} 0) {effects()}) (property "Footprint" "Behzad:{sid}" (at 0 0 0) {effects(1,"hide")})'
    body=f'(symbol "{sid}_0_1" (rectangle (start -5.08 {h}) (end 5.08 {-h}) (stroke (width 0.254) (type default)) (fill (type background))))'
    pp=' '.join(f'(pin passive line (at -7.62 {y} 0) (length 2.54) (name "{_esc(n)}" {effects(.9)}) (number "{_esc(num)}" {effects(.9)}))' for num,n,y in pins)
    inner=f'(pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) {props} {body} (symbol "{sid}_1_1" {pp})'
    return sid,inner,pins,h

def schematic(project,design):
    parts=project['parts']; net={(p['ref'],str(p['physical_pin'])):p['net'] for p in design['pads']}; libs=[];inst=[];libfile=[]
    # generous fixed columns, rows based on largest symbol, all nets connected by local labels
    maxpins=max(len(footprint_for(p)['pads']) for p in parts);dy=max(30.48,(maxpins+4)*2.54); cols=5
    width=cols*63.5+25.4;height=max(210,math.ceil(len(parts)/cols)*dy+35)
    for i,p in enumerate(parts):
        ref=p['id'];sid,inner,pins,h=symbol_data(p,design['footprints'][ref]);x=38.1+(i%cols)*63.5;y=dy/2+12.7+(i//cols)*dy
        libs.append(f'(symbol "Behzad:{sid}" {inner})');libfile.append(f'(symbol "{sid}" {inner})')
        pininst=' '.join(f'(pin "{_esc(num)}" (uuid "{_uid("schpin:"+ref+":"+num)}"))' for num,_,_ in pins)
        val=f'{p["type"]} {p.get("value","")}'
        inst.append(f'(symbol (lib_id "Behzad:{sid}") (at {x:.4f} {y:.4f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{sym_uuid(ref)}") (property "Reference" "{_esc(ref)}" (at {x:.4f} {y-h-2.54:.4f} 0) {effects()}) (property "Value" "{_esc(val)}" (at {x:.4f} {y+h+2.54:.4f} 0) {effects(.8)}) (property "Footprint" "Behzad:{sid}" (at {x:.4f} {y:.4f} 0) {effects(1,"hide")}) {pininst} (instances (project "{NAME}" (path "/{ROOT_UUID}" (reference "{_esc(ref)}") (unit 1)))))')
        for num,_,py in pins:
            yy=y-py; xx=x-7.62; lx=xx-5.08; nn=net[(ref,num)]
            inst.append(f'(wire (pts (xy {lx:.4f} {yy:.4f}) (xy {xx:.4f} {yy:.4f})) (stroke (width 0) (type default)) (uuid "{_uid("wire:"+ref+":"+num)}"))')
            inst.append(f'(label "{_esc(nn)}" (at {lx:.4f} {yy:.4f} 0) {effects(.9,"(justify left bottom)")} (uuid "{_uid("label:"+ref+":"+num)}"))')
    sch=f'(kicad_sch (version 20231120) (generator "behzad") (uuid "{ROOT_UUID}") (paper "User" {width:.2f} {height:.2f}) (lib_symbols {" ".join(libs)}) '+ '\n'.join(inst)+' (sheet_instances (path "/" (page "1"))))\n'
    lib='(kicad_symbol_lib (version 20231120) (generator "behzad") '+ '\n'.join(libfile)+')\n'
    return sch,lib

def netlist_xml(project,design):
    root=ET.Element('export',version='D');components=ET.SubElement(root,'components'); nets=ET.SubElement(root,'nets')
    for p in project['parts']:
        c=ET.SubElement(components,'comp',ref=p['id']);ET.SubElement(c,'value').text=str(p.get('value',''));ET.SubElement(c,'footprint').text='Behzad:'+sym_id(p['id'])
    groups=defaultdict(list)
    for pad in design['pads']:groups[pad['net']].append(pad)
    for i,(n,ps) in enumerate(sorted(groups.items()),1):
        e=ET.SubElement(nets,'net',code=str(i),name=n)
        for p in ps:ET.SubElement(e,'node',ref=p['ref'],pin=str(p['physical_pin']))
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)

def portable_bundle(design,project,drc):
    audit=topology_audit(project,design)
    if not audit['passed']:raise ValueError('شماتیک و PCB سازگار نیستند.')
    models={}; model_files={}; report=[]
    for p in project['parts']:
        b=binding(p,design['footprints'][p['id']]);
        if b:
            mesh,src=get_model(b['id']);model_files[b['id']]=src
            models[p['id']]=b;report.append({'ref':p['id'],'filename':mesh['filename'],'source_fa':mesh['source_fa'],'dimensions_mm':mesh['dimensions_mm'],**b})
    board=render_kicad_board(design,project,models=models,linked=True)
    sch,lib=schematic(project,design)
    base=export_kicad_bundle(design,project,drc); out=io.BytesIO()
    # extract each embedded footprint into a project-local library (strip board-only net/path fields)
    from sexpr_util import split_top,footprint_library
    fps=split_top(board,'footprint')
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z, zipfile.ZipFile(io.BytesIO(base)) as src:
        for n in src.namelist():
            if n!=NAME+'.kicad_pcb':z.writestr(n,src.read(n))
        z.writestr(NAME+'.kicad_pcb',board);z.writestr(NAME+'.kicad_sch',sch);z.writestr('Behzad.kicad_sym',lib)
        z.writestr(NAME+'.kicad_pro','{}\n')
        z.writestr('sym-lib-table','(sym_lib_table (version 7) (lib (name "Behzad") (type "KiCad") (uri "${KIPRJMOD}/Behzad.kicad_sym") (options "") (descr "Behzad draft symbols")))\n')
        z.writestr('fp-lib-table','(fp_lib_table (version 7) (lib (name "Behzad") (type "KiCad") (uri "${KIPRJMOD}/Behzad.pretty") (options "") (descr "Behzad draft footprints")))\n')
        for fp in fps:
            match=re.match(r'\(footprint "Behzad:(Part_[a-f0-9]+)"',fp)
            if not match:raise ValueError('شناسه فوت‌پرینت نامعتبر')
            z.writestr('Behzad.pretty/'+match[1]+'.kicad_mod',footprint_library(fp,match[1]))
        for key,src in model_files.items():z.write(src,'models/'+key+'.step')
        z.writestr('connectivity.xml',netlist_xml(project,design));z.writestr('SCHEMATIC_PCB_AUDIT_FA.json',json.dumps(audit,ensure_ascii=False,indent=2));z.writestr('CAD_MODELS_FA.json',json.dumps(report,ensure_ascii=False,indent=2));z.writestr('project_behzad.json',json.dumps(project,ensure_ascii=False,indent=2))
        z.writestr('START_HERE_FA.txt','پیش‌نویس قابل بازبینی KiCad: فایل kicad_pro را باز کنید. شماتیک به‌صورت بلوک‌های دارای پایه فیزیکی و نام شبکه است، نه نماد استاندارد همه قطعات. ERC/DRC بومی و تطبیق دستی قطعات و مدل‌ها الزامی است. فایل STEP اصلی در models قرار دارد. هیچ فایل تولید تأییدشده نیست.')
    return out.getvalue()
