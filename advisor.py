"""Topology-based electrical rule checks, distinct from simulation and physical placement."""
from engine import PARTS, number
from collections import defaultdict, deque
import math

def analyze(project):
 parts=project['parts']; wires=project['wires']; by={p['id']:p for p in parts}; parent={}; counts=defaultdict(int); issues=[]
 if len(parts)>80 or len(wires)>350 or len(by)!=len(parts):raise ValueError('تعداد یا شناسه قطعات نامعتبر است.')
 for p in parts:
  for j in range(len(PARTS[p['type']]['pins'])):parent[p['id'],j]=(p['id'],j)
 def root(k):
  while k!=parent[k]:parent[k]=parent[parent[k]];k=parent[k]
  return k
 def issue(code,level,msg,tip,ids=(),ws=()):issues.append(dict(code=code,level=level,message=msg,tip=tip,parts=list(ids),wires=list(ws)))
 for i,w in enumerate(wires):
  a=(w['a'],w['pa']);b=(w['b'],w['pb'])
  if a not in parent or b not in parent or a==b:raise ValueError('سیم یا پایه نامعتبر')
  if root(a)==root(b):issue('redundant','info','سیم تکراری یا مسیر موازی بدون قطعه.','وجود سیم اضافی الزاماً خطا نیست؛ مسیر را بررسی کنید.',[a[0],b[0]],[i])
  parent[root(a)]=root(b);counts[a]+=1;counts[b]+=1
 nets=defaultdict(list)
 for pin in parent:nets[root(pin)].append(pin)
 def n(p,j):return root((p['id'],j))
 def aliases(p):return PARTS[p['type']]['alias']
 def netw(r):return [i for i,w in enumerate(wires) if root((w['a'],w['pa']))==r]
 def attached(r):return list(dict.fromkeys(i for i,j in nets[r]))
 sources=[p for p in parts if aliases(p) in ('battery','ac','pulse')]; dc=[p for p in sources if aliases(p)=='battery']; det=[p for p in parts if p['type']=='detector']
 plus={n(p,0) for p in dc}; minus={n(p,1) for p in dc}; switched=set(plus); outputs={n(p,4) for p in det}; signals=set()
 for p in parts:
  if aliases(p) in ('ac','coil','capacitor','inductor'):signals.update(n(p,j) for j in range(2))
 for _ in parts:
  for p in parts:
   if aliases(p)=='switch' and p['value']>=.5:
    a,b=n(p,0),n(p,1)
    if a in switched or b in switched:switched.update((a,b))
 def role(r):
  if r in plus and r in minus:return 'short'
  if r in minus:return 'ground'
  if r in outputs:return 'output'
  if r in switched:return 'power'
  if r in signals or any(by[i]['type']=='detector' and j in (0,1) for i,j in nets[r]):return 'signal'
  return 'other'
 names={'short':'اتصال کوتاه','ground':'مرجع / برگشت','output':'خروجی آشکارساز','power':'تغذیه مثبت','signal':'سیگنال AC حسگر','other':'اتصال مشترک'}
 explain={'short':'این گره هم به مثبت و هم به منفی تغذیه وصل شده است.','ground':'این سیم پایه‌ها را به مرجع مشترک تغذیه وصل می‌کند؛ در مدار DC معمولاً مسیر برگشت جریان است.','output':'این گره نتیجه آشکارسازی را به بارهای متصل منتقل می‌کند.','power':'این گره انرژی DC را از منبع یا کلید بسته به مصرف‌کننده می‌رساند.','signal':'این گره بخشی از شبکه سیگنال متناوب حسگر است؛ جریان AC جهت ثابتی ندارد.','other':'دو یا چند پایه روی یک گره الکتریکی مشترک قرار گرفته‌اند؛ نقش دقیق تابع مدار است.'}
 relations=[]
 for i,w in enumerate(wires):
  r=root((w['a'],w['pa']));k=role(r);a=by[w['a']];b=by[w['b']];pa=PARTS[a['type']]['pins'][w['pa']];pb=PARTS[b['type']]['pins'][w['pb']]
  desc=explain[k]
  if {aliases(a),aliases(b)}=={'resistor','led'}:desc+=' مقاومت در یک اتصال مستقیم با LED دیده می‌شود؛ سری بودن واقعی به سایر شاخه‌های گره وابسته است.'
  ma,mb=PARTS[a['type']],PARTS[b['type']]
  pfa=ma.get('pins_fa',ma['pins'])[w['pa']];pfb=mb.get('pins_fa',mb['pins'])[w['pb']]
  relations.append(dict(index=i,role=k,title=names[k],text=f"{ma.get('name_fa',ma['name'])} {a['id']} ({pfa}) ↔ {mb.get('name_fa',mb['name'])} {b['id']} ({pfb}) — {desc}",node=attached(r),related=netw(r)))
 if not sources:issue('source','warning','مدار منبع تغذیه یا مولد ندارد.','ابتدا منبع مناسب اضافه کنید.')
 for p in parts:
  m=PARTS[p['type']];i=p['id'];t=aliases(p);v=number(p['value'],0,1e9)
  if not m['supported']:issue('unsupported','block',m.get('name_fa',m['name'])+' '+i+' فقط مدل طراحی و آموزشی دارد.','برای شبیه‌سازی این قطعه به مدل الکتریکی معتبر نیاز است؛ نتیجه عملکرد صادر نمی‌شود.',[i])
  mode=project.get('analysis') or ('dc-op' if any(q['type'] in ('bjt','pnp','diode','zener','schottky') for q in parts) else 'ac')
  if m['supported'] and m.get('modes') and mode not in m['modes']:issue('mode_unsupported','block',m.get('name_fa',m['name'])+' '+i+' برای تحلیل '+mode+' مدل ندارد.','حالت تحلیل را به یکی از حالت‌های پشتیبانی‌شده قطعه تغییر دهید یا مدل مناسب انتخاب کنید.',[i])
  if project.get('analysis')=='transient' and m['supported'] and 'transient' not in m.get('modes',[]):issue('time_unsupported','block',m.get('name_fa',m['name'])+' '+i+' : مدل زمانی این قطعه موجود نیست.','از مدار نمونه زمانی یا قطعه دارای مدل زمانی استفاده کنید.',[i])
  free=[m.get('pins_fa',m['pins'])[j] for j in range(len(m['pins'])) if not counts[i,j]]
  if free:issue('open','warning',m.get('name_fa',m['name'])+' '+i+' : پایه بدون سیم '+ '، '.join(free),'بررسی کنید آیا این پایه در طراحی باید وصل شود. بعضی پایه‌ها عمداً آزاد هستند.',[i])
  if t in ('battery','ac','pulse') and n(p,0)==n(p,1) and v>0:issue('short','block',m.get('name_fa',m['name'])+' '+i+' : اتصال کوتاه مستقیم منبع!','سیم میان مثبت و منفی را حذف یا مسیر بار را اصلاح کنید.',[i],netw(n(p,0)))
  if t in ('resistor','capacitor','coil','inductor','pot','buzzer') and v<=0:issue('value','block',m.get('name_fa',m['name'])+' '+i+' : مقدار صفر نامعتبر است.','یک مقدار مثبت وارد کنید.',[i])
  if t=='switch' and v not in (0,1):issue('switch_value','warning',m.get('name_fa',m['name'])+' '+i+' : مقدار کلید باید ۰ یا ۱ باشد.','۰ باز و ۱ بسته است.',[i])
  if len(m['pins'])==2 and t not in ('battery','ac','pulse','switch') and n(p,0)==n(p,1):issue('bypass','warning',m.get('name_fa',m['name'])+' '+i+' : دو پایه در یک گره‌اند.','قطعه دور زده شده و اختلاف ولتاژ مؤثر ندارد.',[i],netw(n(p,0)))
  if p['type']=='detector':
   if n(p,2)==n(p,3):issue('det_power','block',m.get('name_fa',m['name'])+' '+i+' : تغذیه و زمین آشکارساز یکی شده‌اند.','VCC و GND باید دو گره جدا باشند.',[i],netw(n(p,2)))
   elif n(p,2) in minus and n(p,3) in switched:issue('det_reverse','block',m.get('name_fa',m['name'])+' '+i+' : تغذیه آشکارساز برعکس است.','VCC را به مثبت و GND را به منفی وصل کنید.',[i])
   if n(p,0)==n(p,1):issue('det_input','warning',m.get('name_fa',m['name'])+' '+i+' : ورودی‌های آشکارساز اتصال مشترک دارند.','دو ورودی را به دو سر نقطه اندازه‌گیری وصل کنید.',[i],netw(n(p,0)))
  if t in ('led','diode','schottky') or p['type']=='electrolytic' or t=='buzzer':
   if n(p,0) in minus and (n(p,1) in switched|outputs or any(aliases(r)=='resistor' and ((n(r,0)==n(p,1) and n(r,1) in switched|outputs) or (n(r,1)==n(p,1) and n(r,0) in switched|outputs)) for r in parts)):issue('reverse','warning',m.get('name_fa',m['name'])+' '+i+' : احتمال اتصال معکوس قطعه قطب‌دار.','پایه مثبت یا آند را به سمت ولتاژ بالاتر وصل کنید.',[i])
  if t in ('diode','schottky','led') and v<=0:
   issue('junction_value','block',m.get('name_fa',m['name'])+' '+i+' : مقدار افت مستقیم دیود نامعتبر است.','Vf را مثبت وارد کنید و برای قطعه واقعی به دیتاشیت رجوع کنید.',[i])
  if t=='zener' and v<1:
   issue('zener_value','block',m.get('name_fa',m['name'])+' '+i+' : ولتاژ زنر نامعتبر است.','ولتاژ نامی شکست معکوس را به ولت وارد کنید.',[i])
  if t in ('bjt','pnp') and not 1<=v<=1000:
   issue('beta_value','block',m.get('name_fa',m['name'])+' '+i+' : بتای ترانزیستور خارج از محدوده مدل است.','ضریب بتای مدل را بین ۱ تا ۱۰۰۰ قرار دهید؛ مقدار واقعی از دیتاشیت/اندازه‌گیری می‌آید.',[i])
  if t in ('bjt','pnp'):
   base_net=n(p,0)
   base_resistor=(base_net not in switched|minus) and any(aliases(r)=='resistor' and (n(r,0)==base_net or n(r,1)==base_net) for r in parts if r['id']!=i)
   if not base_resistor:
    issue('base_resistor','warning',m.get('name_fa',m['name'])+' '+i+' : در مسیر پایه B (بیس) مقاومت محدودکننده دیده نشد.','معمولاً پایه ترانزیستور باید از طریق مقاومت بایاس شود تا جریان پایه محدود بماند. مقدار را با ولتاژ و دیتاشیت بررسی کنید.',[i])
   if n(p,1)==n(p,2):
    issue('bjt_ce_short','block',m.get('name_fa',m['name'])+' '+i+' : کلکتور C و امیتر E به یک گره وصل شده‌اند.','اتصال پایه‌های C و E را بررسی کنید؛ این اتصال ترانزیستور را دور می‌زند.',[i],netw(n(p,1)))
  if t=='led':
   # Detect obvious direct drive (no series element on either side); not proof of adequate current limiting.
   if (n(p,0) in switched|outputs and n(p,1) in minus) or (n(p,1) in switched|outputs and n(p,0) in minus):issue('led_limit','warning',m.get('name_fa',m['name'])+' '+i+' : LED مستقیماً بین تغذیه/خروجی و برگشت است.','در این مدار مقاومت محدودکننده سری اضافه کنید؛ مقدار با ولتاژ و جریان مجاز تعیین می‌شود.',[i],netw(n(p,0))+netw(n(p,1)))
  if t=='resistor' and v<1:issue('low_r','info',m.get('name_fa',m['name'])+' '+i+' : مقاومت کمتر از ۱ اهم است.','ممکن است برای حس جریان مناسب باشد؛ توان و جریان را بررسی کنید.',[i])
 # Mutual links are not wires; verify their endpoints and coefficient.
 seen=set()
 for c in project.get('couplings',[]):
  a,b=c.get('a'),c.get('b');pair=tuple(sorted((str(a),str(b))))
  if a==b or a not in by or b not in by or any(aliases(by[x]) not in ('coil','inductor') for x in (a,b)):
   issue('couple_endpoint','block','اتصال مغناطیسی به دو سلف معتبر نیاز دارد.','سلف‌های صحیح را در پنل تزویج انتخاب کنید.',[x for x in (a,b) if x in by]);continue
  try:k=number(c.get('k'),-.99,.99)
  except (ValueError,TypeError):issue('couple_value','block','ضریب تزویج خارج از محدوده است.','ضریب بین −۰٫۹۹ تا ۰٫۹۹ وارد کنید.',[a,b]);continue
  if pair in seen:issue('couple_duplicate','block','تزویج تکراری بین دو سلف.','فقط یک ضریب بین هر زوج مجاز است.',[a,b])
  seen.add(pair)
  if k==0:issue('couple_zero','info','تزویج صفر است؛ انتقال مغناطیسی این زوج وجود ندارد.','اگر سیم‌پیچ بازخورد است، مقدار و جهت را بررسی کنید.',[a,b])
 # Approximate resonance for the clearly identified single series RLC front end only.
 coils=[p for p in parts if p['type']=='coil']; caps=[p for p in parts if aliases(p)=='capacitor']; acs=[p for p in parts if aliases(p)=='ac']
 if len(coils)==len(caps)==len(acs)==1:
  l,c=coils[0],caps[0]; shared={n(l,0),n(l,1)}&{n(c,0),n(c,1)}
  if len(shared)==1 and len(nets[next(iter(shared))])==2 and l['value']>0 and c['value']>0:
   f0=1/(2*math.pi*math.sqrt(l['value']*1e-6*c['value']*PARTS[c['type']]['scale']*1e-9));f=number(project['frequency'],100,2e6)
   if abs(f-f0)/f0>.15:issue('resonance','warning',f'فرکانس تحریک با تشدید تقریبی {f0/1000:.1f} kHz فاصله دارد.','اگر هدف مدار سری RLC تشدید است، مقدار خازن یا فرکانس را بررسی کنید.',[l['id'],c['id'],acs[0]['id']])
 # Approximate physical overlap based on model centres, not PCB clearance or package dimensions.
 for i,a in enumerate(parts):
  for b in parts[i+1:]:
   ra=a.get('radius',5)*.34 if a['type']=='coil' else .42;rb=b.get('radius',5)*.34 if b['type']=='coil' else .42
   if math.hypot(a['px']-b['px'],a['pz']-b['pz'])<ra+rb:issue('placement','info',a['id']+' و '+b['id']+' در نمای سه‌بعدی بسیار نزدیک‌اند.','جای قطعات را روی میز بررسی کنید؛ این کنترل تقریبی است، نه کنترل فاصله PCB.',[a['id'],b['id']])
 return dict(issues=issues,relations=relations,blocked=any(x['level']=='block' for x in issues),net_count=len(nets))
