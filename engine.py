"""Educational coupled-loop approximation + complex MNA + DC output MNA.
Not calibrated EM/FEM or a transistor-level SPICE solver. SI units internally."""
import math, cmath
from catalog import extend
from localization import apply_localization

PARTS = {
 'ac': dict(name='مولد سینوسی',prefix='VAC',pins=['~+','−'],value=1,unit='V peak',image='function_generator',model='power'),
 'battery': dict(name='باتری DC',prefix='BAT',pins=['+','−'],value=9,unit='V',image='battery',model='battery'),
 'resistor': dict(name='مقاومت',prefix='R',pins=['1','2'],value=4.7,unit='Ω',image='resistor',model='resistor'),
 'capacitor': dict(name='خازن',prefix='C',pins=['1','2'],value=25.33,unit='nF',image='capacitor',model='ceramic'),
 'coil': dict(name='کویل جست‌وجو',prefix='L',pins=['1','2'],value=100,unit='µH',image='coil',model='searchcoil'),
 'switch': dict(name='کلید قطع و وصل',prefix='SW',pins=['1','2'],value=1,unit='0/1',image='switch',model='switch'),
 'detector': dict(name='آشکارساز دامنه (مدل ایده‌آل)',prefix='DET',pins=['IN+','IN−','VCC','GND','OUT'],value=.72,unit='V peak',image='opamp',model='detectormodule'),
 'led': dict(name='LED قرمز',prefix='LED',pins=['A +','K −'],value=1.9,unit='Vf',image='led',model='led'),
 'buzzer': dict(name='بیزر فعال ۵ ولت (تقریبی)',prefix='BZ',pins=['+','−'],value=1000,unit='Ω eq.',image='buzzer',model='buzzer'),
}
extend(PARTS)
PARTS['detector']['modes']=['ac']
PARTS['pulse']=dict(name='مولد پالس مستطیلی',prefix='VP',pins=['+','−'],value=5,unit='V high',image='function_generator',model='power',category='منابع',desc='منبع ولتاژ ایده‌آل پالسی با دامنه، دوره و نسبت روشن قابل تنظیم؛ مدل درایور واقعی نیست.',symbol='pulse',supported=True,alias='pulse',scale=1,modes=['transient'])
for _m in PARTS.values():
 if _m.get('alias') in ('battery','ac','resistor','capacitor','coil','inductor','switch','pot','led','buzzer','diode','zener','schottky','bjt','pnp'):
  _m['modes']=list(dict.fromkeys(_m.get('modes',['ac','dc-op','spice'])+['transient']))
apply_localization(PARTS)
MATERIALS={'copper':('مس',1.68e-8),'aluminum':('آلومینیوم',2.82e-8),'gold':('طلا',2.44e-8),'silver':('نقره',1.59e-8),'steel':('فولاد',1.5e-7),'iron':('آهن',1.0e-7),'plastic':('پلاستیک',None)}

def sample():
 def p(i,t,x,y,px,pz,v=None,**kw):
  return dict(id=i,type=t,label=i,x=x,y=y,px=px,pz=pz,value=PARTS[t]['value'] if v is None else v,**kw)
 parts=[p('VAC1','ac',100,115,-6,-2.7),p('R1','resistor',270,115,-3,-2.7),p('C1','capacitor',450,115,0,-2.7),p('L1','coil',630,115,5,-1,esr=1,radius=5),p('BAT1','battery',100,340,-6,2.7),p('SW1','switch',270,340,-3,2.7),p('DET1','detector',450,340,0,1),p('R2','resistor',625,310,2.5,2.7,470),p('LED1','led',790,310,5,2.7),p('BZ1','buzzer',625,440,7,2.7)]
 def w(a,pa,b,pb):return dict(a=a,pa=pa,b=b,pb=pb)
 wires=[w('VAC1',0,'R1',0),w('R1',1,'C1',0),w('C1',1,'L1',0),w('L1',1,'VAC1',1),w('R1',0,'DET1',0),w('R1',1,'DET1',1),w('BAT1',0,'SW1',0),w('SW1',1,'DET1',2),w('BAT1',1,'DET1',3),w('VAC1',1,'BAT1',1),w('DET1',4,'R2',0),w('R2',1,'LED1',0),w('LED1',1,'BAT1',1),w('DET1',4,'BZ1',0),w('BZ1',1,'BAT1',1)]
 routes={0:[[41,157],[211,157]],3:[[689,50],[159,50]],4:[[211,210],[355,210],[355,315]],5:[[329,195],[350,195],[350,365]],6:[[41,391],[211,391]],7:[[340,340],[340,263],[450,263]],8:[[159,500],[450,500]],9:[],10:[[540,340],[540,310]],12:[[870,310],[870,515],[159,515]],13:[[550,340],[550,440]],14:[[684,500],[159,500]]}
 for i,route in routes.items():wires[i]['route']=route
 return dict(name='فلزیاب آزمایشی LC',parts=parts,wires=wires,frequency=100000,target=dict(material='copper',diameter=8,distance=15,offset=0,tilt=0),version=1)

def number(v,lo,hi):
 v=float(v)
 if not math.isfinite(v) or not lo<=v<=hi: raise ValueError('مقدار خارج از محدوده است.')
 return v

def topology(project):
 parts=project['parts']; wires=project['wires']
 if len(parts)>80 or len(wires)>350:raise ValueError('حداکثر ۸۰ قطعه و ۳۵۰ اتصال')
 ids={}; parent={}; counts={}
 for p in parts:
  i=p['id']; t=p['type']
  if not isinstance(i,str) or i in ids or t not in PARTS:raise ValueError('قطعه نامعتبر یا تکراری')
  ids[i]=p; number(p['value'],0,1e9)
  for j in range(len(PARTS[t]['pins'])):parent[i,j]=(i,j);counts[i,j]=0
 def root(k):
  while parent[k]!=k: parent[k]=parent[parent[k]];k=parent[k]
  return k
 for w in wires:
  a=(w['a'],w['pa']);b=(w['b'],w['pb'])
  if a not in parent or b not in parent or a==b:raise ValueError('پایهٔ سیم نامعتبر')
  parent[root(a)]=root(b);counts[a]+=1;counts[b]+=1
 ground=next(((p['id'],1) for p in parts if p['type']=='battery'),None) or next(((p['id'],1) for p in parts if p['type'] in ('ac','pulse')),None)
 if ground is None:raise ValueError('ابتدا منبع AC یا باتری اضافه کنید.')
 g=root(ground); roots=list(dict.fromkeys(root(k) for k in parent if root(k)!=g)); index={k:i+1 for i,k in enumerate(roots)};index[g]=0
 nodes={k:index[root(k)] for k in parent}
 return parts,nodes,counts,len(index)

def gauss(a,b):
 n=len(b);m=[list(row)+[b[i]] for i,row in enumerate(a)]
 for k in range(n):
  q=max(range(k,n),key=lambda i:abs(m[i][k]))
  if abs(m[q][k])<1e-15:raise ValueError('مدار حل نمی‌شود؛ احتمال اتصال کوتاه منابع.')
  m[k],m[q]=m[q],m[k];d=m[k][k]
  for j in range(k,n+1):m[k][j]/=d
  for i in range(k+1,n):
   d=m[i][k]
   if d:
    for j in range(k,n+1):m[i][j]-=d*m[k][j]
 x=[0j]*n
 for i in range(n-1,-1,-1):x[i]=m[i][n]-sum(m[i][j]*x[j] for j in range(i+1,n))
 return x

def coil_impedance(p,target,f):
 L=number(p['value'],.001,1e6)*1e-6; R=number(p.get('esr',1),.001,1e6); a=number(p.get('radius',5),.2,50)*.01
 b=number(target['diameter'],.2,40)*.005; h=number(target['distance'],.2,100)*.01; off=number(target['offset'],0,100)*.01; tilt=math.radians(number(target['tilt'],0,90));rho=MATERIALS[target['material']][1];w=2*math.pi*f
 reflected=0j;k=0
 if rho is not None:
  # Target is approximated as a single shorted conducting ring; not a disk FEM model.
  mu=4*math.pi*1e-7; width=b*.25; thick=min(number(target.get('thickness_mm',1),.05,20)*.001,math.sqrt(2*rho/(w*mu))); cross=width*thick; rt=rho*2*math.pi*b/cross
  req=math.sqrt(cross/math.pi);lt=mu*b*max(.5,math.log(8*b/req)-2)
  k=.65*(min(a,b)/max(a,b))**1.5*(1+(h/a)**2+(off/a)**2)**-1.5*math.cos(tilt)
  k=min(.98,k*target.get('_soil_response',{}).get('target_factor',1));M=k*math.sqrt(L*lt);reflected=(w*M)**2/complex(rt,w*lt)
 soil=target.get('_soil_response',{});z=complex(R+soil.get('delta_R_ohm',0),w*(L+soil.get('delta_L_uH',0)*1e-6))+reflected
 return z,dict(L_uH=z.imag/w*1e6,R_ohm=z.real,k=k,loss_ohm=reflected.real,delta_L_uH=reflected.imag/w*1e6)

class MNA:
 def __init__(self,n):self.n=n;self.g=[];self.v=[];self.i=[]
 def adm(self,a,b,y):
  if a!=b:self.g.append((a,b,y))
 def volt(self,a,b,v):
  if a==b:
   if abs(v)>1e-9:raise ValueError('اتصال کوتاه مستقیم منبع ولتاژ!')
   return
  self.v.append((a,b,v))
 def current(self,a,b,i):self.i.append((a,b,i))
 def solve(self):
  n=self.n-1;m=n+len(self.v);A=[[0j]*m for _ in range(m)];B=[0j]*m
  for i in range(n):A[i][i]=1e-10 # numerical reference for otherwise isolated nodes
  for a,b,y in self.g:
   if a:A[a-1][a-1]+=y
   if b:A[b-1][b-1]+=y
   if a and b:A[a-1][b-1]-=y;A[b-1][a-1]-=y
  for a,b,i in self.i:
   if a:B[a-1]-=i
   if b:B[b-1]+=i
  for k,(a,b,v) in enumerate(self.v,n):
   if a:A[a-1][k]+=1;A[k][a-1]+=1
   if b:A[b-1][k]-=1;A[k][b-1]-=1
   B[k]=v
  x=gauss(A,B);return [0j]+x[:n]

def pot_resistances(p):
 v=number(p['value'],.0001,1e9); ratio=number(p.get('wiper',50),0,100)/100
 return max(v*ratio,.001),max(v*(1-ratio),.001)

def normalized(project, mode='ac'):
 import copy
 p=copy.deepcopy(project)
 for part in p['parts']:
  m=PARTS[part['type']]
  if not m['supported']:raise ValueError(part['id']+': مدل الکتریکی این قطعه هنوز موجود نیست؛ تحلیل متوقف شد.')
  modes=m.get('modes',['ac','dc-op','spice'])
  if mode not in modes:raise ValueError(part['id']+': این قطعه در تحلیل '+mode+' پشتیبانی نمی‌شود؛ از تحلیل مناسب یا خروجی SPICE استفاده کنید.')
  part['type']=m['alias'];part['value']*=m['scale']
 return p

def simulate(project, sweep=False, *, em_impedances=None):
 project=normalized(project)
 parts,nodes,counts,n=topology(project); f=number(project['frequency'],100,2e6); target=project['target']; w=2*math.pi*f
 node=lambda p,j:nodes[p['id'],j]
 messages=[]; coils={}; led={}; buzz={}; det={}; rows=[]
 active_coil=next((p['id'] for p in parts if p['type']=='coil'),None)
 if sum(p['type']=='coil' for p in parts)>1:messages.append('هدف سه‌بعدی فقط بر اولین کویل اثر می‌گذارد؛ تزویج بین کویل‌ها در این نسخه مدل نشده است.')
 for p in parts:
  un=[PARTS[p['type']]['pins'][j] for j in range(len(PARTS[p['type']]['pins'])) if not counts[p['id'],j]]
  if un:messages.append(f"{p['id']}: پایهٔ بدون سیم: {', '.join(un)}")
  if p['type'] in ['resistor','capacitor','coil','inductor','pot','buzzer'] and p['value']<=0:raise ValueError(p['id']+': مقدار باید مثبت باشد.')
 if not any(p['type']=='coil' for p in parts):messages.append('کویل جست‌وجو وجود ندارد.')
 if not any(p['type']=='ac' for p in parts):messages.append('مولد سینوسی برای تحریک کویل لازم است.')
 def ac_solve(tgt, baseline=False):
  m=MNA(n); imped={};zmap={}
  for p in parts:
   t=p['type'];v=p['value'];a,b=node(p,0),node(p,1);z=None
   if t=='ac':m.volt(a,b,v)
   elif t=='battery':m.volt(a,b,0)
   elif t=='resistor':z=v
   elif t=='capacitor':z=1/(1j*w*v*1e-9)
   elif t=='coil':
    if em_impedances is not None and p['id']==active_coil:
     z=complex(em_impedances[1 if baseline else 0]);info=dict(L_uH=z.imag/w*1e6,R_ohm=z.real,k=0,loss_ohm=z.real-p.get('esr',1),delta_L_uH=z.imag/w*1e6-p['value'],source='volume_mqs')
    else:z,info=coil_impedance(p,tgt if p['id']==active_coil else dict(tgt,material='plastic'),f)
    imped[p['id']]=info
   elif t=='inductor':z=complex(p.get('esr',1),w*v*1e-6)
   elif t=='pot':
    r1,r2=pot_resistances(p);m.adm(a,b,1/r1);m.adm(b,node(p,2),1/r2)
   elif t=='switch':z=.05 if v>=.5 else 1e9
   if z is not None:m.adm(a,b,1/z);zmap[p['id']]=z
  return m.solve(),imped,zmap
 ac,coils,zmap=ac_solve(target);base,_,_=ac_solve(dict(target,material='plastic'),baseline=True)
 def dc_solve(drives):
  states={p['id']:False for p in parts if p['type']=='led'}
  for _ in range(40):
   m=MNA(n)
   for p in parts:
    t=p['type'];v=p['value'];a,b=node(p,0),node(p,1)
    if t=='battery':m.volt(a,b,v)
    elif t=='ac':m.volt(a,b,0)
    elif t=='resistor' or t=='buzzer':m.adm(a,b,1/v)
    elif t in ('coil','inductor'):m.adm(a,b,1/p.get('esr',1))
    elif t=='pot':r1,r2=pot_resistances(p);m.adm(a,b,1/r1);m.adm(b,node(p,2),1/r2)
    elif t=='switch':m.adm(a,b,1/(.05 if v>=.5 else 1e9))
    elif t=='led':
     if states[p['id']]:m.adm(a,b,1/15);m.current(a,b,-v/15)
     else:m.adm(a,b,1e-10)
    elif t=='detector':
     m.adm(node(p,2),node(p,3),1/10000) # modeled supply load
     if p['id'] in drives:
      out,g=node(p,4),node(p,3);m.adm(out,g,1/35);m.current(out,g,-drives[p['id']]/35)
   x=m.solve();new={p['id']:(x[node(p,0)]-x[node(p,1)]).real>p['value'] for p in parts if p['type']=='led'}
   if new==states:return x,states
   states=new
  raise ValueError('مدل تقریبی LED همگرا نشد.')
 dc0,_=dc_solve({}); drives={}
 for p in parts:
  if p['type']!='detector':continue
  ident=p['id'];sig=abs(ac[node(p,0)]-ac[node(p,1)]);ref=abs(base[node(p,0)]-base[node(p,1)]);supply=(dc0[node(p,2)]-dc0[node(p,3)]).real
  valid=all(counts[ident,j] for j in range(5)) and node(p,0)!=node(p,1) and ref>1e-5
  on=valid and supply>=4.5 and sig<p['value'];drives[ident]=min(5,max(0,supply)) if on else 0
  det[ident]=dict(signal=sig,baseline=ref,threshold=p['value'],supply=supply,trigger=on,valid=valid)
  if not valid:messages.append(ident+': ورودی سیگنال یا سیم‌بندی آشکارساز ناقص است.')
  elif supply<4.5:messages.append(ident+': تغذیه آشکارساز خاموش یا کمتر از ۴٫۵ ولت است.')
  elif ref<p['value']:messages.append(ident+': حتی بدون فلز هشدار می‌دهد؛ آستانه را کمتر از دامنه پایه تنظیم کنید.')
 dc,states=dc_solve(drives)
 for p in parts:
  i=p['id'];a,b=node(p,0),node(p,1);dv=(dc[a]-dc[b]).real; av=ac[a]-ac[b];amp=abs(av/zmap[i]) if i in zmap else None
  if p['type']=='led':
   curr=max(0,(dv-p['value'])/15) if states[i] else 0;led[i]=dict(on=curr>=.001,current_mA=curr*1000,voltage=dv)
   if curr>.025:messages.append(i+': جریان LED بیشتر از ۲۵ میلی‌آمپر؛ مقاومت سری را افزایش دهید.')
  if p['type']=='buzzer':buzz[i]=dict(on=dv>=3,voltage=dv,current_mA=dv/p['value']*1000)
  rows.append(dict(id=i,ac_V=abs(av),dc_V=dv,ac_mA=None if amp is None else amp*1000))
 if not messages:messages.append('سیم‌های همه پایه‌ها متصل‌اند؛ این بررسی جایگزین اعتبارسنجی مهندسی نیست.')
 return dict(coils=coils,detectors=det,leds=led,buzzers=buzz,rows=rows,messages=messages,node_count=n,nodes={str(j):dict(dc_V=dc[j].real,ac_V=abs(ac[j])) for j in range(n)},pin_nodes={i:{str(j):nodes[i,j] for j in range(len(PARTS[p['type']]['pins']))} for p in parts for i in [p['id']]})

def netlist(project):
 project=normalized(project)
 parts,nodes,_,_=topology(project);f=number(project['frequency'],100,2e6);lines=['* Behzad Metal Lab - RF front-end equivalent only','* Detector, LED and buzzer excluded; not a full buildable circuit.']
 active_coil=next((p['id'] for p in parts if p['type']=='coil'),None)
 for idx,p in enumerate(parts,1):
  t=p['type'];v=p['value'];a,b=nodes[p['id'],0],nodes[p['id'],1]
  if t=='ac':lines.append(f'V{idx} {a} {b} DC 0 AC {v}')
  elif t=='battery':lines.append(f'V{idx} {a} {b} DC {v} AC 0')
  elif t=='resistor':lines.append(f'R{idx} {a} {b} {v}')
  elif t=='switch':lines.append(f'Rsw{idx} {a} {b} {0.05 if v>=.5 else 1e9}')
  elif t=='capacitor':lines.append(f'C{idx} {a} {b} {v}n')
  elif t=='inductor':lines.extend([f'Rlf{idx} {a} X{idx} {p.get("esr",1)}',f'Llf{idx} X{idx} {b} {v}u'])
  elif t=='pot':
   r1,r2=pot_resistances(p);lines.extend([f'Rp{idx}a {a} {b} {r1}',f'Rp{idx}b {b} {nodes[p["id"],2]} {r2}'])
  elif t=='coil':
   _,info=coil_impedance(p,project['target'] if p['id']==active_coil else dict(project['target'],material='plastic'),f);lines.extend([f'Rcoil{idx} {a} X{idx} {info["R_ohm"]}',f'L{idx} X{idx} {b} {info["L_uH"]}u'])
 lines.extend([f'.ac lin 1 {f} {f}','.end']);return '\n'.join(lines)+'\n'
