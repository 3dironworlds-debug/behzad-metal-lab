"""Layered frequency-domain coil model + bounded scans, calibration and comparative models.
Physical quantities use SI internally. Not a site calibrated solver.
"""
import math, cmath, copy
from functools import lru_cache
from soil_lab import PROFILES, MU0, EPS0, bounded, quadrature

NOTE='مدل لایه‌های تخت با پهنای نامحدود؛ کف هوا، بدون دیواره شیشه یا سنگ مجزا در حل مدار. انتقال هدف با مد فضایی غالب و حلقه معادل است. بالانس عددی گزارش است نه تغییر مدار. مدل PI فقط R/L معادل در یک فرکانس مرجع دارد.'

def layers_settings(s):
    raw=s.get('layers')
    if raw is None: return None
    if not isinstance(raw,list) or not 1<=len(raw)<=5: raise ValueError('۱ تا ۵ لایه لازم است.')
    out=[]
    for r in raw:
        k=r.get('profile','forest')
        if k not in PROFILES:raise ValueError('نوع لایه نامعتبر است.')
        p=PROFILES[k];q={'profile':k,'thickness_cm':bounded(r.get('thickness_cm',30),.1,30)}
        for a,lo,hi in [('sigma',0,10),('chi',-.0001,1),('loss',0,.5),('eps',1,100)]:q[a]=bounded(r.get(a,p[a]),lo,hi)
        out.append(q)
    if abs(sum(r['thickness_cm'] for r in out)-30)>1e-6:raise ValueError('مجموع ضخامت لایه‌ها باید دقیقاً ۳۰ سانتی‌متر باشد.')
    return out

def _modes(lam,w,layers):
    # Admittance recursion from lower half-space (air), complex e^(jwt).
    below=complex(lam);out=[]
    for r in reversed(layers):
        mur=complex(1+r['chi'],-r['loss']);mu=MU0*mur
        u=cmath.sqrt(lam*lam+1j*w*mu*r['sigma']-w*w*(mu*EPS0*r['eps']-MU0*EPS0))
        if u.real<0:u=-u
        y=u/mur;d=r['thickness_cm']*.01
        g=(y-below)/(y+below);e=cmath.exp(-2*u*d);Y=y*(1-g*e)/(1+g*e)
        out.append((u,y,d,g));below=Y
    return (lam-below)/(lam+below),list(reversed(out))

@lru_cache(maxsize=256)
def _ground(a,L,f,h,layerkey):
    layers=[dict(zip(('thickness_cm','sigma','chi','loss','eps'),r)) for r in layerkey]
    w=2*math.pi*f;integ=0j
    for x,j2,dx in quadrature():
        r,_=_modes(x/a,w,layers);integ+=j2*math.exp(-2*x*h/a)*r*dx
    dl=L*math.pi/(math.log(800)-2)*integ
    return 1j*w*dl

def layered_response(part,f,s):
    layers=layers_settings(s);a=bounded(part.get('radius',5),.2,50)*.01;L=bounded(part['value'],.001,1e6)*1e-6
    h=s['height_cm']*.01;depth=s['depth_cm']*.01;w=2*math.pi*f
    lk=tuple(tuple(r[k] for k in ('thickness_cm','sigma','chi','loss','eps')) for r in layers)
    dz=_ground(a,L,f,h,lk)
    lam=1/max(a,h+depth);r,modes=_modes(lam,w,layers);amp=1+r;remaining=depth
    for u,y,d,g in modes:
        z=min(d,max(0,remaining));amp*=(cmath.exp(-u*z)+g*cmath.exp(-u*(2*d-z)))/(1+g*cmath.exp(-2*u*d))
        remaining-=z
        if remaining<=1e-12:break
    t=amp*math.exp(lam*depth)
    # The circuit's effective coupling remains a real magnitude; phase reported separately.
    layer=layers[-1];z=0
    for row in layers:
        z+=row['thickness_cm']
        if s['depth_cm']<=z:layer=row;break
    skin=math.sqrt(2/(w*MU0*(1+layer['chi'])*layer['sigma'])) if layer['sigma'] else None
    return dict(delta_R_ohm=max(0.,dz.real),delta_L_uH=dz.imag/w*1e6,target_factor=min(1.5,abs(t)),target_phase_deg=math.degrees(cmath.phase(t)),skin_depth_m=skin,ground_Z_ohm=[dz.real,dz.imag],layers=layers)

def _payload(p):
    from soil_lab import settings
    project=p['project'];coils=[x for x in project['parts'] if x['type']=='coil']
    if len(coils)!=1:raise ValueError('یک کویل جست‌وجو در شماتیک لازم است.')
    s=settings(p.get('soil',{}));layers=layers_settings(p.get('soil',{}))
    if layers is None:layers=[{**{k:s[k] for k in ('profile','sigma','chi','loss','eps')},'thickness_cm':30}]
    s['layers']=layers
    return project,coils[0],s

def scan(p):
    from soil_lab import experiment
    project,coil,s=_payload(p)
    mode=p.get('scan_type','surface')
    if mode not in ('surface','depth','point'):raise ValueError('نوع اسکن نامعتبر است.')
    if project.get('analysis')=='transient' and mode!='point':raise ValueError('اسکن چندنقطه‌ای فعلاً برای مدار AC/LC است؛ حالت نقطه‌ای را برای مدار گذرا انتخاب کنید.')
    count=1 if mode=='point' else int(bounded(p.get('count',15),5,31));span=bounded(p.get('span_cm',25),1,30);y=bounded(p.get('y_cm',0),-25,25)
    noise=bounded(p.get('noise_mV',.1),0,1000);threshold=bounded(p.get('threshold_mV',1),.0001,10000)
    base_height=bounded(p.get('balance_height_cm',s['height_cm']),.2,30)
    q={**p,'soil':{**s,'height_cm':base_height},'material':'plastic'}
    ref=experiment(q)['baseline']['signal_V']
    if ref is None:raise ValueError('مدار باید آشکارساز دامنه قابل حل داشته باشد.')
    rows=[];th=bounded(p.get('thickness_mm',.5),.05,20);half=th/20
    for i in range(count):
        axis=(-span+2*span*i/(count-1)) if mode=='surface' else half+(30-2*half)*i/(count-1) if mode=='depth' else s['offset_cm']
        ss={**s,'offset_cm':math.hypot(axis,y) if mode=='surface' else s['offset_cm'],'depth_cm':axis if mode=='depth' else s['depth_cm']}
        r=experiment({**p,'soil':ss});a=r['baseline']['signal_V'];b=r['target']['signal_V']
        if a is None or b is None:raise ValueError('دامنه قابل اندازه‌گیری نیست.')
        residual=(b-ref)*1000;delta=(b-a)*1000;lim=max(threshold,3*noise)
        rows.append(dict(axis_cm=axis,depth_cm=ss['depth_cm'],offset_cm=ss['offset_cm'],baseline_V=a,target_V=b,ground_residual_mV=(a-ref)*1000,balanced_mV=residual,target_delta_mV=delta,software_alarm=abs(residual)>=lim,hardware_alarm=r['target_alarm'],ground_alarm=r['baseline_alarm'],led_on=any(x['on'] for x in r['target']['leds'].values()),buzzer_on=any(x['on'] for x in r['target']['buzzers'].values())))
    depths=[r['depth_cm'] for r in rows if r['hardware_alarm'] and not r['ground_alarm']]
    return dict(rows=rows,scan_type=mode,circuit_mode='transient' if project.get('analysis')=='transient' else 'ac',balance_reference_V=ref,balance_height_cm=base_height,threshold_mV=max(threshold,3*noise),noise_rms_mV=noise,maximum_sampled_hardware_depth_cm=max(depths) if depths and mode=='depth' else None,note=NOTE+(' دامنه گزارش شده Vpp کویل است.' if project.get('analysis')=='transient' else ' دامنه ورودی آشکارساز گزارش می‌شود.')+' آستانه نرم‌افزاری قدرمطلق با کف ۳σ است، نویز تصادفی تزریق نشده و خروجی واقعی LED/بیزر را تغییر نمی‌دهد.')

def compare(p):
    from soil_lab import experiment
    from engine import coil_impedance, MATERIALS
    from coil_physics import pi_advanced, MATERIALS as PM
    project,coil,s=_payload(p);f=bounded(project['frequency'],100,2e6)
    lc=experiment({**p,'soil':s})
    material=p.get('material','copper');diam=bounded(p.get('diameter_cm',3),.2,40);th=bounded(p.get('thickness_mm',1),.05,20)
    if material not in MATERIALS:raise ValueError('جنس هدف نامعتبر است.')
    tgt=dict(material=material,diameter=diam,thickness_mm=th,distance=max(.2,s['height_cm']+s['depth_cm']),offset=s['offset_cm'],tilt=bounded(p.get('tilt_deg',0),0,90))
    vlf=[]
    for ff in (5000,10000,20000,40000,80000):
        phys=layered_response(coil,ff,s);t={**tgt,'_soil_response':phys};z,_=coil_impedance(coil,t,ff);z0,_=coil_impedance(coil,{**t,'material':'plastic'},ff);d=z-z0
        vlf.append(dict(frequency_Hz=ff,delta_R_mOhm=d.real*1000,delta_X_mOhm=d.imag*1000,phase_deg=math.degrees(cmath.phase(d)) if abs(d)>1e-15 else None,ground_R_mOhm=phys['delta_R_ohm']*1000))
    # PI equivalent at a stated reference frequency, no broadband ground transient.
    pref=10000.;phys=layered_response(coil,pref,s);pi=None
    if material in PM:
        args=dict(material=material,coil_L_uH=coil['value']+phys['delta_L_uH'],coil_R_ohm=coil.get('esr',1)+phys['delta_R_ohm'],coil_radius_cm=coil.get('radius',5),coil_turns=bounded(p.get('turns',30),1,3000),diameter_cm=diam,thickness_mm=th,distance_cm=math.hypot(tgt['distance'],tgt['offset']),tilt_deg=tgt['tilt'],coupling_scale=phys['target_factor'])
        try:
            r=pi_advanced(args);pi={k:r[k] for k in ('target_component_rms_mV','sample_rms_mV','coil_peak_A','target_peak_A','threshold_effective_mV','detected','warnings')};pi['reference_Hz']=pref
        except ValueError as e:pi={'error':str(e)}
    return dict(lc={'mode':lc['mode'],'baseline_V':lc['baseline']['signal_V'],'target_V':lc['target']['signal_V'],'hardware_alarm':lc['target_alarm'],'ground_alarm':lc['baseline_alarm']},vlf=vlf,pi=pi,note=NOTE+' VLF تک‌کویل: ΔZ مختلط، نه گیرنده واقعی DD؛ PI مدل مستقل است و به خروجی مدار وصل نیست. معیارهای سه مدل هم‌واحد نیستند و رتبه‌بندی برد معتبر نیست.')

def calibrate(p):
    rows=p.get('rows',[])
    if not isinstance(rows,list) or not 3<=len(rows)<=100:raise ValueError('۳ تا ۱۰۰ زوج داده لازم است.')
    data=[(bounded(x['model'], -1e9,1e9),bounded(x['measured'],-1e9,1e9)) for x in rows]
    mx=sum(x for x,y in data)/len(data);my=sum(y for x,y in data)/len(data);den=sum((x-mx)**2 for x,y in data)
    if den<=1e-24:raise ValueError('داده‌های مدل نباید همه یکسان باشند.')
    gain=sum((x-mx)*(y-my) for x,y in data)/den;offset=my-gain*mx
    err=[y-(gain*x+offset) for x,y in data]
    return dict(gain=gain,offset=offset,rmse=math.sqrt(sum(e*e for e in err)/len(err)),rows=[dict(model=x,measured=y,fitted=gain*x+offset,residual=e) for (x,y),e in zip(data,err)],note='برازش خطی فقط روی داده‌های واردشده؛ RMSE درون نمونه است، به مدار اعمال نمی‌شود و پیش‌بینی عمق را تأیید نمی‌کند. داده مستقل برای اعتبارسنجی لازم است.')
