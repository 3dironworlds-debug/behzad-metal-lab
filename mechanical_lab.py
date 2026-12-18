"""Local model registry, labelled pin fit, and conservative mechanical preflight."""
import math,json,os,copy
from pathlib import Path
from cad_step import get_model,binding,ROOT
from package_library import package_for
import cad_step

def registry():
 out=[]
 for directory in (cad_step.STORE,ROOT/'assets'/'cad_examples'):
  if not directory.exists():continue
  for p in sorted(directory.glob('*.json')):
   if len(p.stem)!=64:continue
   try:m,_=get_model(p.stem)
   except (ValueError,OSError):continue
   out.append({k:m.get(k) for k in ('id','filename','source','source_fa','dimensions_mm','bounds_mm')})
 return list({p['id']:p for p in out}.values())

def finite(x,lo=-1000,hi=1000):
 x=float(x)
 if not math.isfinite(x) or not lo<=x<=hi:raise ValueError('عدد مکانیکی خارج از محدوده است.')
 return x

def rotate(x,y,angle):
 c,s=math.cos(angle),math.sin(angle);return c*x-s*y,s*x+c*y

def anchor_path(key):
 get_model(key)
 return cad_step.STORE/(key+'.pins.json')

def pins_get(key):
 f=anchor_path(key)
 return json.loads(f.read_text(encoding='utf8')) if f.exists() else {}

def pins_save(key,anchors):
 mesh,_=get_model(key);b=mesh['bounds_mm']
 if not isinstance(anchors,dict) or not 1<=len(anchors)<=80:raise ValueError('پایه‌ها را با شماره فیزیکی و مختصات XYZ وارد کنید.')
 out={}
 for k,v in anchors.items():
  if not str(k).isdigit() or not isinstance(v,list) or len(v)!=3:raise ValueError('قالب پایه باید شماره: [x,y,z] باشد.')
  xyz=[finite(x) for x in v]
  if any(x<lo-.1 or x>hi+.1 for x,lo,hi in zip(xyz,*b)):raise ValueError('مختصات پایه بیرون از کادر مدل CAD است.')
  out[str(k)]=xyz
 f=anchor_path(key);f.parent.mkdir(exist_ok=True);tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(out),encoding='utf8');os.replace(tmp,f);return out

def fit_pins(part,fp,model_id,anchors,tolerance=.20,insertion=1.5):
 """Fit labelled lead-tip positions to physical holes; no automatic electrical pin identification."""
 mesh,_=get_model(model_id);tol=finite(tolerance,.01,2);insertion=finite(insertion,0,10)
 numbers=list(map(str,fp.get('pin_numbers',range(1,len(fp['pads'])+1))))
 if len(numbers)<2 or set(anchors)!=set(numbers):raise ValueError('همه شماره پایه‌های فیزیکی (حداقل دو پایه) را دقیقاً یک بار ثبت کنید.')
 # Y flips from footprint screen to CAD coordinates. Anchor is lead tip, not body seating plane.
 source=[[finite(v) for v in anchors[k]] for k in numbers]
 if any(len(v)!=3 for v in source):raise ValueError('هر پایه سه مختصات لازم دارد.')
 b=mesh['bounds_mm']
 if any(v<lo-.1 or v>hi+.1 for p in source for v,lo,hi in zip(p,*b)):raise ValueError('پایه خارج از مدل است.')
 dest=[(float(x),-float(y)) for x,y in fp['pads']];n=len(source)
 a0=[sum(v[i] for v in source)/n for i in range(3)];b0=[sum(v[i] for v in dest)/n for i in range(2)]
 dot=cross=spread=0.
 for s,t in zip(source,dest):
  x,y=s[0]-a0[0],s[1]-a0[1];u,v=t[0]-b0[0],t[1]-b0[1];dot+=x*u+y*v;cross+=x*v-y*u;spread+=x*x+y*y
 if spread<1e-8 or math.hypot(dot,cross)<1e-8:raise ValueError('مختصات پایه‌ها برای تعیین جهت کافی نیست.')
 angle=math.atan2(cross,dot);cx,cy=rotate(*a0[:2],angle);dx,dy=b0[0]-cx,b0[1]-cy;dz=-insertion-a0[2]
 rows=[]
 for num,s,t in zip(numbers,source,dest):
  x,y=rotate(*s[:2],angle);xy=math.hypot(x+dx-t[0],y+dy-t[1]);z=abs(s[2]+dz+insertion);rows.append(dict(pin=num,error_xy_mm=xy,error_z_mm=z,passed=xy<=tol and z<=tol))
 return dict(passed=all(r['passed'] for r in rows),rows=rows,transform=dict(id=model_id,package_id=fp['id'],x=dx,y=dy,z=dz,rz=math.degrees(angle)),max_error_mm=max(max(r['error_xy_mm'],r['error_z_mm']) for r in rows),note_fa='تطبیق هندسی نقاطی است که شما شماره‌گذاری کرده‌اید؛ هویت پایه‌ها، قطر و شکل واقعی پایه، جهت دیتاشیت و نشیمن بدنه مستقل تأیید نشده‌اند.')

def bounds_for(part,fp,pos):
 b=binding(part,fp);a=math.radians(pos['rotation_deg']);pts=[];kind='generic'
 if b:
  mesh,_=get_model(b['id']);lo,hi=mesh['bounds_mm'];r=math.radians(b['rz']);kind='STEP'
  # same coordinate convention as existing PCB assembly view, board top z=0
  for x in (lo[0],hi[0]):
   for y in (lo[1],hi[1]):
    for z in (lo[2],hi[2]):
     u,v=rotate(x,y,r);u,v=rotate(u+b['x'],-(v+b['y']),a);pts.append((pos['x_mm']+u,pos['y_mm']+v,z+b['z']))
 else:
  for x in (-fp['body_w']/2,fp['body_w']/2):
   for y in (-fp['body_h']/2,fp['body_h']/2):
    for z in (0,fp.get('body_height_mm',5)):
     u,v=rotate(x,y,a);pts.append((pos['x_mm']+u,pos['y_mm']+v,z))
 return {'ref':part['id'],'kind':kind,'lo':[min(p[i] for p in pts) for i in range(3)],'hi':[max(p[i] for p in pts) for i in range(3)]}

def enclosure_settings(o):
 return {k:finite(o.get(k,d),lo,hi) for k,d,lo,hi in [('width_mm',180,20,600),('depth_mm',130,20,600),('height_mm',45,10,300),('wall_mm',2,1,10),('standoff_mm',5,1,30)]}

def audit(project,design,options):
 e=enclosure_settings(options);w,d,h,t,z0=[e[k] for k in ('width_mm','depth_mm','height_mm','wall_mm','standoff_mm')]
 if w<=2*t or d<=2*t or h<=t+z0:raise ValueError('فضای داخلی محفظه نامعتبر است.')
 bw,bh=design['width_mm'],design['height_mm'];ox,oy=(w-bw)/2,(d-bh)/2;boxes=[];issues=[]
 for part in project['parts']:
  ref=part['id'];fp=design['footprints'][ref];b=bounds_for(part,fp,design['placements'][ref]);boxes.append(b)
  if b['lo'][0]<0 or b['lo'][1]<0 or b['hi'][0]>bw or b['hi'][1]>bh:issues.append({'code':'board_edge','parts':[ref],'message':f'{ref}: کادر قطعه از لبه برد بیرون می‌زند (بررسی تقریبی).'})
  if b['hi'][2]+z0+t+1.6>h:issues.append({'code':'height','parts':[ref],'message':f'{ref}: احتمال برخورد با سقف محفظه.'})
  if b['lo'][2]+z0+1.6<0:issues.append({'code':'floor','parts':[ref],'message':f'{ref}: پایه یا مدل زیر کف محفظه قرار می‌گیرد.'})
 for i,a in enumerate(boxes):
  for b in boxes[i+1:]:
   overlap=[min(a['hi'][j],b['hi'][j])-max(a['lo'][j],b['lo'][j]) for j in range(3)]
   if all(x>.05 for x in overlap):issues.append({'code':'aabb_collision','parts':[a['ref'],b['ref']],'message':f'{a["ref"]} و {b["ref"]}: کادر سه‌بعدی هم‌پوشانی دارد؛ احتمال برخورد.'})
 if bw>w-2*t or bh>d-2*t:issues.append({'code':'board_fit','parts':[],'message':'برد در فضای داخلی محفظه جا نمی‌شود.'})
 for b in boxes:
  if b['lo'][0]+ox<t or b['lo'][1]+oy<t or b['hi'][0]+ox>w-t or b['hi'][1]+oy>d-t:issues.append({'code':'wall','parts':[b['ref']],'message':b['ref']+': احتمال برخورد با دیواره.'})
 return dict(passed=not issues,issues=issues,boxes=boxes,enclosure=e,board={'width_mm':bw,'height_mm':bh,'offset_mm':[ox,oy]},note_fa='بررسی AABB محافظه‌کارانه است؛ شکل دقیق برخورد، مسیر حرکت مونتاژ، پیچ‌ها، کابل‌ها و جای قطعات بیرونی هنوز تأیید مکانیکی نمی‌شوند.')

def enclosure_obj(options):
 e=enclosure_settings(options);w,d,h,t=[e[k] for k in ('width_mm','depth_mm','height_mm','wall_mm')]
 if w<=2*t or d<=2*t or h<=t:raise ValueError('ابعاد محفظه نامعتبر است.')
 lines=['# Behzad Metal Lab enclosure draft; millimetres; five rectangular solids; open top'];index=1
 for name,x,y,z,X,Y,Z in [('base',0,0,0,w,d,t),('left',0,0,t,t,d,h),('right',w-t,0,t,w,d,h),('front',t,0,t,w-t,t,h),('back',t,d-t,t,w-t,d,h)]:
  lines.append('o '+name);vs=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
  lines.extend('v %.6f %.6f %.6f'%v for v in vs)
  for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:lines.append('f '+' '.join(str(index+i) for i in face))
  index+=8
 return '\n'.join(lines)+'\n'
