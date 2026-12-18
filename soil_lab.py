"""Educational frequency-domain layered ground model, SI units internally.
A finite-depth infinite-lateral slab over air; not a finite tank FEM solution.
Preset values are illustrative hypotheses, not site measurements.
"""
import math, cmath, copy
from functools import lru_cache
MU0=4*math.pi*1e-7
EPS0=8.8541878128e-12
# sigma is bulk conductivity (S/m), chi volume susceptibility SI; moisture is descriptive unless measured sigma is changed.
PROFILES={
 'sand':dict(name='ماسه خشک',sigma=.0005,chi=.0001,loss=.00001,eps=4,moisture=3,ph=7.0,salinity=.1,density=1600,color='#b99a68',composition='کوارتز غالب؛ مواد آلی کم'),
 'forest':dict(name='خاک جنگلی مرطوب',sigma=.015,chi=.0008,loss=.0001,eps=16,moisture=28,ph=5.5,salinity=.2,density=1200,color='#68503a',composition='مواد آلی، رس و سیلت؛ آب منفذی'),
 'river':dict(name='رسوبات رودخانه‌ای',sigma=.045,chi=.002,loss=.0003,eps=23,moisture=35,ph=7.2,salinity=.5,density=1750,color='#93846b',composition='ماسه، سیلت، رس و کانی‌های سنگین'),
 'mountain':dict(name='خاک سنگلاخی کوهستان',sigma=.004,chi=.004,loss=.0006,eps=8,moisture=10,ph=6.8,salinity=.1,density=1900,color='#80766b',composition='ریگ و خاک معدنی؛ کانی آهن متغیر'),
 'clay':dict(name='خاک رسی مرطوب',sigma=.12,chi=.003,loss=.0004,eps=28,moisture=40,ph=7,salinity=.7,density=1700,color='#a06b48',composition='کانی‌های رسی، آب و یون‌های جذب‌شده'),
 'salt':dict(name='ماسه شور و خیس',sigma=.8,chi=.0002,loss=.00003,eps=30,moisture=42,ph=8,salinity=20,density=1900,color='#c4b59a',composition='ماسه و آب منفذی شور'),
 'iron':dict(name='خاک سرشار از کانی آهن',sigma=.03,chi=.06,loss=.012,eps=12,moisture=15,ph=6.5,salinity=.4,density=2100,color='#8a4736',composition='اکسیدهای آهن؛ رفتار مغناطیسی وابسته به نمونه'),
 'granite':dict(name='سنگ گرانیت (همگن معادل)',sigma=.0001,chi=.001,loss=.00005,eps=6,moisture=1,ph=7,salinity=0,density=2650,color='#8c8f94',composition='کوارتز، فلدسپار، میکا'),
 'basalt':dict(name='سنگ بازالت (همگن معادل)',sigma=.002,chi=.025,loss=.004,eps=9,moisture=2,ph=7,salinity=0,density=2900,color='#50575d',composition='سیلیکات‌ها و کانی‌های آهن‌دار'),
 'limestone':dict(name='سنگ آهک (همگن معادل)',sigma=.0005,chi=.00001,loss=.000001,eps=7,moisture=3,ph=8,salinity=.1,density=2600,color='#b3ab94',composition='کربنات کلسیم؛ تخلخل متغیر'),
 'air':dict(name='هوا / مرجع',sigma=0,chi=0,loss=0,eps=1,moisture=0,ph=None,salinity=0,density=1.2,color='#7391a5',composition='بدون خاک')}
SOURCES=['https://www.mdpi.com/2072-4292/15/7/1772','https://www.epa.gov/environmental-geophysics/electrical-methods','https://www.usgs.gov/publications/electrical-and-magnetic-properties-rock-and-soil']
NOTE='مقادیر پیش‌فرض نمونه آموزشی‌اند، نه اندازه‌گیری محل واقعی. مدل لایه تخت با پهنای نامحدود و هوای زیر آن است؛ دیواره شیشه، لبه مخزن، ناهمگنی، رفتار غیرخطی کانی، اثر خاک بر سیم‌پیچ فریت و نویز محیط به‌صورت کامل حل نمی‌شوند. پاسخ هدف مدل حلقه معادل است؛ برای گذرا امپدانس خاک در فرکانس مرجع به R/L معادل تبدیل می‌شود، نه پاسخ پهن‌باند PI.'
def bounded(v,lo,hi):
 v=float(v)
 if not math.isfinite(v) or not lo<=v<=hi:raise ValueError(f'مقدار خارج از محدوده {lo} تا {hi}')
 return v

def settings(payload):
 name=payload.get('profile','forest')
 if name not in PROFILES:raise ValueError('نوع خاک ناشناخته است.')
 p=PROFILES[name]
 out={'profile':name,'height_cm':bounded(payload.get('height_cm',2),.2,30),'depth_cm':bounded(payload.get('depth_cm',29.8),0,30),'offset_cm':bounded(payload.get('offset_cm',0),0,40),'tank_depth_cm':30.0}
 for k,lo,hi in [('sigma',0,10),('chi',-.0001,1),('loss',0,.5),('eps',1,100)]:out[k]=bounded(payload.get(k,p[k]),lo,hi)
 if 'layers' in payload:
  from scientific_lab import layers_settings
  out['layers']=layers_settings(payload)
 return out

@lru_cache(maxsize=1)
def quadrature():
 # J1(x) = integral cos(theta - x sin(theta))/pi. Midpoint angular rule.
 # Integration in lambda*a, fixed upper bound 45; omit zero node.
 n=600;dx=45/n;theta=[math.pi*(j+.5)/128 for j in range(128)]
 return [(x, (sum(math.cos(t-x*math.sin(t)) for t in theta)/128)**2,dx) for x in [(i+.5)*dx for i in range(n)]]

def spectral(lam,w,s):
 mur=complex(1+s['chi'],-s['loss']);mu=MU0*mur
 # magnetoquasistatic kernel; small dielectric displacement correction retained relative to air
 u=cmath.sqrt(lam*lam+1j*w*mu*s['sigma']-w*w*(mu*EPS0*s['eps']-MU0*EPS0))
 if u.real<0:u=-u
 y=u/mur; r=(lam-y)/(lam+y)
 e=cmath.exp(-2*u*s['tank_depth_cm']*.01)
 reflection=r*(1-e)/(1-r*r*e)
 return u,r,reflection

def response(part,f,s):
 if s.get('layers'):
  from scientific_lab import layered_response
  return layered_response(part,f,s)
 a=bounded(part.get('radius',5),.2,50)*.01; L=bounded(part['value'],.001,1e6)*1e-6;w=2*math.pi*f
 h=s['height_cm']*.01; depth=s['depth_cm']*.01
 if s['sigma']==s['chi']==s['loss']==0 and s['eps']==1:return dict(delta_R_ohm=0.,delta_L_uH=0.,target_factor=1.,target_phase_deg=0.,skin_depth_m=None,ground_Z_ohm=[0.,0.])
 # Air-loop self-inductance normalization using thin-wire radius a/100;
 # effective turns inferred from input L, not measured winding. Relative correction approximate.
 integ=0j
 for x,j2,dx in quadrature():
  lam=x/a;_,_,r=spectral(lam,w,s);integ+=j2*math.exp(-2*lam*h)*r*dx
 dl=L*math.pi/(math.log(800)-2)*integ
 dz=1j*w*dl
 # dominant spatial mode for target field, finite slab transmission relative to air.
 lam=1/max(a,h+depth);u,r,_=spectral(lam,w,s);d=s['tank_depth_cm']*.01
 t=(1+r)*(1-r*cmath.exp(-2*u*(d-depth)))/(1-r*r*cmath.exp(-2*u*d))*cmath.exp(-(u-lam)*depth)
 skin=math.sqrt(2/(w*MU0*(1+s['chi'])*s['sigma'])) if s['sigma']>0 else None
 return dict(delta_R_ohm=max(0.,dz.real),delta_L_uH=dl.real*1e6,target_factor=min(1.5,abs(t)),target_phase_deg=math.degrees(cmath.phase(t)),skin_depth_m=skin,ground_Z_ohm=[dz.real,dz.imag])

def experiment(payload):
 from engine import simulate, MATERIALS
 from transient import transient
 from advisor import analyze
 from detector_discrimination import discriminate
 project=copy.deepcopy(payload['project']);s=settings(payload.get('soil',{}));p=project
 coils=[q for q in p['parts'] if q['type']=='coil']
 if not coils:raise ValueError('ابتدا کویل جست‌وجو را در شماتیک قرار دهید.')
 if len(coils)!=1:raise ValueError('این مدل خاک برای یک کویل جست‌وجو است.')
 f=bounded(p['frequency'],100,2e6);soil=response(coils[0],f,s)
 target=p['target'];target.update(distance=max(.2,s['depth_cm']+s['height_cm']),offset=s['offset_cm'],material=payload.get('material',target['material']),diameter=bounded(payload.get('diameter_cm',target['diameter']),.2,40),thickness_mm=bounded(payload.get('thickness_mm',.5),.05,20),tilt=bounded(payload.get('tilt_deg',0),0,90))
 if target['material'] not in MATERIALS:raise ValueError('جنس هدف نامعتبر است.')
 # Pass the identical ground model to both target and no-target solutions. Existing circuit topology remains unchanged.
 target['_soil_response']=soil
 baseline=copy.deepcopy(p);baseline['target']['material']='plastic'
 mode=p.get('analysis')=='transient'
 a=analyze(p)
 if a.get('blocked'):raise ValueError('مدار دارای خطای مسدودکننده است؛ ابتدا ناظر شماتیک را بررسی کنید.')
 solve=transient if mode else simulate
 if mode:
  o=p.get('transient',{}); steps=float(o.get('duration_ms',1))*1000/float(o.get('step_us',.5))
  if steps>12000:raise ValueError('تنظیمات زمانی بیش از حد حل‌گر است.')
 r=solve(p);b=solve(baseline)
 def brief(x):
  co=x.get('coil') or next(iter(x.get('coils',{}).values()),{})
  det=next(iter(x.get('detectors',{}).values()),{})
  return dict(leds=x.get('leds',{}),buzzers=x.get('buzzers',{}),signal_V=det.get('signal',co.get('pp_V')),frequency_Hz=co.get('frequency_Hz'),coil=co,detector=det,warnings=x.get('warnings',[]))
 r0,r1=brief(b),brief(r)
 alarm=lambda q:any(v.get('on') for k in ('leds','buzzers') for v in q[k].values())
 discr=discriminate(coils[0],s,target['material'],target['diameter'],target['thickness_mm'],target['tilt'])
 device_display=dict(type='virtual-instrument',line1=discr['display_line1'],line2=discr['display_line2'])
 return dict(soil=s,physics=soil,baseline=r0,target=r1,baseline_alarm=alarm(r0),target_alarm=alarm(r1),mode='transient' if mode else 'ac',discrimination=discr,device_display=device_display,note=((__import__('scientific_lab').NOTE if s.get('layers') else NOTE)+(' کویل فریت: مدل هندسی حلقه هوایی صرفاً تقریب کیفی است.' if coils[0].get('winding')=='ferrite' else '')+' '+discr['note']),distance_cm=target['distance'],sources=SOURCES)
