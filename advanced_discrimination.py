"""v1.9: shared RL target model, blind template matching and forward sensitivity maps.
SI internally. Independent virtual instrument, NOT the user's VLF/PI circuit.
"""
import math, cmath
from functools import lru_cache
from soil_lab import settings, response, bounded
from coil_physics import MATERIALS, MU0

FREQS=(5000,10000,20000,40000,80000)
DELAYS=(2,5,10,20,40,80,160,320)
CANDIDATES=tuple(k for k in MATERIALS if MATERIALS[k]['rho'] is not None)
NOTE='مدل تک‌حلقه RL با تحریک جریان معلوم، گیرنده مشترک و بالانس ایده‌آل خاک؛ VLF از پاسخ مختلط و PI از واپاشی همان حلقه محاسبه می‌شود. در PI انتقال خاک در ۱۰ kHz ثابت فرض شده است. مغناطش غیرخطی، پاسخ گذرای کامل خاک، نویز واقعی، شکل‌های نامنظم و مدار گیرنده واقعی حل نشده‌اند. نقشه برش، تغییر عمق فرضی هدف است نه تصویربرداری یا تخمین عمق. شباهت عددی احتمال آماری نیست.'

def loop(material,d,t):
    mat=MATERIALS[material];rho=mat['rho']
    if rho is None:return None
    a=d*.005;area=a*.25*t*.001
    R=rho*2*math.pi*a/area
    # constant R,L model for a causal single-pole approximation, no skin effect.
    L=MU0*a*max(.5,math.log(8*a/math.sqrt(area/math.pi))-2)*min(8,mat['mu_r'])
    return R,L

def coupling2(coil,diameter,depth,height,offset,tilt):
    a=coil.get('radius',5);b=diameter/2
    k=.65*(min(a,b)/max(a,b))**1.5*(1+((depth+height)/a)**2+(offset/a)**2)**-1.5*math.cos(math.radians(tilt))
    return k*k*coil['value']*1e-6 # M^2/Ltarget

def channels(material,d,t,drive,pulse_us,c2,transfer):
    rl=loop(material,d,t)
    if rl is None:return [0j]*len(FREQS),[0.]*len(DELAYS),None
    R,L=rl;tau=L/R
    z=[(2*math.pi*f)**2*c2*L/complex(R,2*math.pi*f*L)*transfer[i]**2*drive/math.sqrt(2)*1e6 for i,f in enumerate(FREQS)]
    pi=[c2*drive/tau*(-math.expm1(-pulse_us*1e-6/tau))*math.exp(-dt*1e-6/tau)*abs(transfer[1])**2*1e6 for dt in DELAYS]
    return z,pi,tau*1e6

def transfer_for(coil,s):
    out=[]
    for f in FREQS:
        r=response(coil,f,s)
        out.append(cmath.rect(r['target_factor'],math.radians(r['target_phase_deg'])))
    return out

def observe(coil,s,material,d,t,tilt,drive,pulse_us,transfer=None):
    return channels(material,d,t,drive,pulse_us,coupling2(coil,d,s['depth_cm'],s['height_cm'],s['offset_cm'],tilt),transfer if transfer is not None else transfer_for(coil,s))

def flatten(z,pi,mode):
    return ([v for x in z for v in (x.real,x.imag)] if mode!='pi' else [])+(list(pi) if mode!='vlf' else [])

@lru_cache(maxsize=32)
def templates(mode,pulse_us):
    rows=[]
    for mat in CANDIDATES:
        # Dimensions are not supplied by the hidden target to the classifier.
        for d in (1,1.5,2,2.5,3,4,5,6,8):
            for t in (.3,.5,1,1.5,2,3):
                z,pi,_=channels(mat,d,t,1,pulse_us,1e-6,[1+0j]*len(FREQS))
                rows.append((mat,d,t,tuple(flatten(z,pi,mode))))
    return tuple(rows)

def classify(z,pi,noise_vlf,noise_pi,mode,pulse_us,tolerance=.05):
    # Only observed channels enter this function: no ground truth, position or dimensions.
    obs=flatten(z,pi,mode);nv=2*len(FREQS) if mode!='pi' else 0
    peakv=max((abs(x) for x in z),default=0);peakp=max(map(abs,pi),default=0)
    snrv=peakv/noise_vlf;snrp=peakp/noise_pi
    snr=max(snrv if mode!='pi' else 0,snrp if mode!='vlf' else 0)
    if snr<5:return dict(status='weak',label='سیگنال ناکافی',candidates=[],snr_vlf=snrv,snr_pi=snrp)
    # Include model mismatch floor. Fit unknown positive coupling separately for each modality.
    sig=[math.hypot(noise_vlf,tolerance*peakv)]*nv+[math.hypot(noise_pi,tolerance*peakp)]*(len(obs)-nv)
    y=[v/s for v,s in zip(obs,sig)];best={}
    groups=[(0,nv),(nv,len(obs))] if mode=='combined' else [(0,len(obs))]
    for mat,d,t,x in templates(mode,pulse_us):
        xx=[v/s for v,s in zip(x,sig)];err=0
        for a,b in groups:
            den=sum(v*v for v in xx[a:b]);gain=max(0,sum(u*v for u,v in zip(y[a:b],xx[a:b]))/den) if den else 0
            err+=sum((u-gain*v)**2 for u,v in zip(y[a:b],xx[a:b]))
        score=math.sqrt(err/len(y))
        if mat not in best or score<best[mat]['score']:best[mat]={'key':mat,'name':MATERIALS[mat]['name'],'score':score,'template_diameter_cm':d,'template_thickness_mm':t}
    rows=sorted(best.values(),key=lambda x:x['score']);compatible=[x for x in rows if x['score']<=max(1.0,rows[0]['score']+.5)]
    status='unknown' if rows[0]['score']>2 else 'ambiguous' if len(compatible)>1 else 'candidate'
    label='خارج از مدل / نامشخص' if status=='unknown' else 'چند فلز محتمل' if status=='ambiguous' else 'نامزد: '+rows[0]['name']
    return dict(status=status,label=label,candidates=rows,compatible=[x['key'] for x in compatible],snr_vlf=snrv,snr_pi=snrp)

def run(p):
    project=p['project'];coils=[x for x in project['parts'] if x['type']=='coil']
    if len(coils)!=1:raise ValueError('برای این آزمایش یک کویل در شماتیک لازم است.')
    coil=coils[0];bounded(coil['value'],.001,1e6);bounded(coil.get('radius',5),.2,50)
    s=settings(p.get('soil',{}));material=p.get('material','copper')
    if material not in MATERIALS:raise ValueError('جنس هدف نامعتبر')
    d=bounded(p.get('diameter_cm',3),.2,12);t=bounded(p.get('thickness_mm',1),.05,10);tilt=bounded(p.get('tilt_deg',0),0,90)
    # Bound rotated disk within tank vertically.
    half=d/2*math.sin(math.radians(tilt))+t/20*math.cos(math.radians(tilt))
    if not half<=s['depth_cm']<=30-half:raise ValueError('هدف باید کاملاً داخل مخزن باشد.')
    x=bounded(p.get('x_cm',0),-30,30);y=bounded(p.get('y_cm',0),-25,25);tx=bounded(p.get('target_x_cm',0),-30+d/2,30-d/2);ty=bounded(p.get('target_y_cm',0),-25+d/2,25-d/2)
    s['offset_cm']=math.hypot(x-tx,y-ty)
    mode=p.get('mode','combined');action=p.get('action','point')
    if mode not in ('vlf','pi','combined') or action not in ('point','map'):raise ValueError('حالت نامعتبر')
    drive=bounded(p.get('current_A',.1),0,5);pulse=bounded(p.get('pulse_us',150),10,2000);nv=bounded(p.get('noise_vlf_uV',1),.001,10000);np=bounded(p.get('noise_pi_uV',1),.001,10000)
    trans=transfer_for(coil,s);z,pi,tau=observe(coil,s,material,d,t,tilt,drive,pulse,trans)
    # Match measured signal channels; templates do not receive hidden target geometry or material.
    result=classify(z,pi,nv,np,mode,pulse)
    out=dict(discrimination=result,comparison={m:classify(z,pi,nv,np,m,pulse) for m in ('vlf','pi','combined')},vlf=[dict(frequency_Hz=f,I_uV=v.real,Q_uV=v.imag,magnitude_uV=abs(v),phase_deg=math.degrees(cmath.phase(v)) if abs(v)>0 else None) for f,v in zip(FREQS,z)],pi=[dict(delay_us=dt,voltage_uV=v) for dt,v in zip(DELAYS,pi)],mode=mode,note=NOTE,coil_radius_cm=coil.get('radius',5),position=dict(x_cm=x,y_cm=y,depth_cm=s['depth_cm']),noise_vlf_uV=nv,noise_pi_uV=np)
    if action=='map':
        # Forward scan, not inverse reconstruction. Same fixed reference noise for all positions.
        count=int(bounded(p.get('count',17),5,31));xs=[-30+60*i/(count-1) for i in range(count)];ys=[-25+50*i/(count-1) for i in range(count)]
        depths=[half+(30-2*half)*i/14 for i in range(15)];slices=[]
        for depth in sorted(set(depths+[s['depth_cm']])):
            ss={**s,'depth_cm':depth};tf=transfer_for(coil,ss);zz,pp,_=channels(material,d,t,drive,pulse,1,tf)
            v0=max(map(abs,zz));p0=max(map(abs,pp));rows=[]
            for yy in ys:
                for xx in xs:
                    c2=coupling2(coil,d,depth,s['height_cm'],math.hypot(xx-tx,yy-ty),tilt)
                    rows.append(dict(x_cm=xx,y_cm=yy,vlf_uV=v0*c2,pi_uV=p0*c2,vlf_snr=v0*c2/nv,pi_snr=p0*c2/np))
            slices.append(dict(depth_cm=depth,rows=rows))
        out['map']=dict(xs=xs,ys=ys,slices=slices,actual_slice_index=next(i for i,row in enumerate(slices) if row['depth_cm']==s['depth_cm']),description='اسکن پیشرو در عمق‌های فرضی؛ هر پیکسل پاسخ هدف معلوم در موقعیت کویل است، نه تصویر واقعی زیر خاک.')
    return out
