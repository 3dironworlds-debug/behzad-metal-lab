"""Fixed-step implicit transient MNA, educational models, SI units.
Trapezoidal companions for C and coupled L; first step backward Euler.
No external dependency. The metal target is one shorted ring, not FEM.
"""
import math
from engine import PARTS, MATERIALS, normalized, topology, number, pot_resistances
from dc_solver import _diode_iv, _bjt_model



def _mosfet_model(kind, kp_mA_per_V2, vg, vd, vs, vth=2.5):
    """Piecewise Level-1 enhancement MOSFET model, terminal currents [D,G,S].
    kp is entered in mA/V^2; gate current, body diode and capacitances are omitted.
    """
    polarity = -1.0 if kind == "pmosfet" else 1.0
    vgs = polarity * (vg - vs)
    vds = polarity * (vd - vs)
    sign = 1.0 if vds >= 0 else -1.0
    vds_abs = abs(vds)
    beta = max(0.00001, min(2.0, kp_mA_per_V2 * 1e-3))
    lam = 0.015
    overdrive = vgs - vth
    if overdrive <= 0:
        return [0.0, 0.0, 0.0], [[0.0,0.0,0.0] for _ in range(3)], "cutoff"
    if vds_abs < overdrive:
        core = overdrive*vds_abs - 0.5*vds_abs*vds_abs
        current_mag = beta*core*(1.0+lam*vds_abs)
        gm = beta*vds_abs*(1.0+lam*vds_abs)
        gds = beta*(overdrive-vds_abs)*(1.0+lam*vds_abs)+beta*core*lam
        region = "linear"
    else:
        core = 0.5*overdrive*overdrive
        current_mag = beta*core*(1.0+lam*vds_abs)
        gm = beta*overdrive*(1.0+lam*vds_abs)
        gds = beta*core*lam
        region = "saturation"
    current = polarity*sign*current_mag
    d_d = gds
    d_g = sign*gm
    d_s = -d_d-d_g
    currents = [current, 0.0, -current]
    jac = [[d_d,d_g,d_s],[0.0,0.0,0.0],[-d_d,-d_g,-d_s]]
    return currents, jac, region

def reference_detector():
    def p(i,t,x,y,v,**kw):
        return dict(id=i,label=i,type=t,x=x,y=y,px=(x-450)/55,pz=(y-270)/50,value=v,**kw)
    parts=[p('BAT1','battery',80,70,9),p('SW1','switch',245,70,1),p('R2','resistor',425,70,470),p('ZD1','zener',425,195,3.9),p('L1','coil',120,195,1000,esr=5,radius=1.5,turns=120,winding="ferrite"),p('C1','capacitor',120,310,3.3),p('T1','bjt',285,310,200),p('L2','inductor',285,195,128.4,esr=1.8,turns=43,winding="ferrite"),p('R4','resistor',445,310,2700),p('R5','resistor',600,70,10000),p('T2','bjt',600,310,200),p('D1','diode',600,455,.7),p('C2','capacitor',770,310,47),p('R1','resistor',770,70,330),p('T3','bjt',770,195,200),p('LD1','led',770,455,1.9),p('R3','resistor',120,455,470),p('RV1','pot',285,455,2500,wiper=36),p('RV2','pot',445,455,100,wiper=50),p('BUZ1','buzzer',600,195,1000)]
    wires=[]
    def net(*pins):
        # Star within each electrical net; crossing lines do not form junctions.
        for a,b in zip(pins,pins[1:]):wires.append(dict(a=a[0],pa=a[1],b=b[0],pb=b[1]))
    net(('BAT1',0),('SW1',0))
    net(('SW1',1),('R2',0),('R1',0),('BUZ1',0))
    net(('BAT1',1),('ZD1',0),('D1',1),('C2',1),('LD1',1),('RV2',1),('RV2',2))
    net(('R2',1),('ZD1',1),('L1',0),('C1',0),('R4',0),('R5',0))
    net(('L1',1),('C1',1),('T1',1))
    net(('L2',0),('T1',0),('R4',1),('T2',0))
    net(('L2',1),('T2',2),('D1',0))
    net(('T1',2),('R3',0))
    net(('R3',1),('RV1',0))
    net(('RV1',1),('RV1',2),('RV2',0))
    net(('R5',1),('T2',1),('C2',0),('T3',0))
    net(('R1',1),('BUZ1',1),('T3',1))
    net(('T3',2),('LD1',0))
    return dict(name='فلزیاب سه ترانزیستوری – بازسازی شماتیک مرجع',parts=parts,wires=wires,frequency=87600,target=dict(material='copper',diameter=3,distance=15,offset=0,tilt=0,thickness_mm=.5),couplings=[dict(a='L1',b='L2',k=.82)],analysis='transient',transient=dict(duration_ms=1.2,step_us=.25,ramp_us=30),version=3)


def rc_demo():
    def p(i,t,x,y,v):return dict(id=i,label=i,type=t,x=x,y=y,px=(x-450)/55,pz=(y-270)/50,value=v)
    return dict(name='آزمایش شارژ خازن RC',parts=[p('BAT1','battery',130,250,5),p('R1','resistor',400,140,1000),p('C1','capacitor',680,250,100)],wires=[dict(a=a,pa=pa,b=b,pb=pb) for a,pa,b,pb in [('BAT1',0,'R1',0),('R1',1,'C1',0),('C1',1,'BAT1',1)]],frequency=100000,target=dict(material='plastic',diameter=3,distance=15,offset=0,tilt=0),analysis='transient',transient=dict(duration_ms=.6,step_us=2,ramp_us=0),version=3)


def solve_linear(A,b):
    # Real-valued Gaussian elimination with partial pivoting.
    a=[row[:]+[v] for row,v in zip(A,b)];n=len(b)
    for k in range(n):
        q=max(range(k,n),key=lambda j:abs(a[j][k]))
        if abs(a[q][k])<1e-17:raise ValueError('ماتریس گذرا تکین است؛ اتصال منابع را بررسی کنید.')
        a[q],a[k]=a[k],a[q];row=a[k];d=row[k]
        for i in range(k+1,n):
            r=a[i];f=r[k]/d
            if f:
                for j in range(k+1,n+1):r[j]-=f*row[j]
    x=[0.]*n
    for i in range(n-1,-1,-1):x[i]=(a[i][n]-sum(a[i][j]*x[j] for j in range(i+1,n)))/a[i][i]
    return x


def target_ring(part,target,f):
    rho=MATERIALS[target['material']][1]
    if rho is None:return None
    a=number(part.get('radius',5),.2,50)*.01;b=number(target['diameter'],.2,40)*.005
    h=number(target['distance'],.2,100)*.01;off=number(target['offset'],0,100)*.01;tilt=math.radians(number(target['tilt'],0,90))
    mu=4*math.pi*1e-7
    thickness=number(target.get('thickness_mm',.5),.05,20)*.001
    skin=math.sqrt(2*rho/(2*math.pi*f*mu))
    cross=b*.25*min(thickness,skin)
    r=rho*2*math.pi*b/cross
    mu_r={'copper':1.0,'aluminum':1.0,'gold':1.0,'silver':1.0,'plastic':1.0,'steel':8.0,'iron':20.0}.get(target.get('material'),1.0)
    l=mu*mu_r*b*max(.5,math.log(8*b/math.sqrt(cross/math.pi))-2)
    k=.65*(min(a,b)/max(a,b))**1.5*(1+(h/a)**2+(off/a)**2)**-1.5*math.cos(tilt)
    return r,l,min(.98,k*target.get('_soil_response',{}).get('target_factor',1))


def transient(project):
    p=normalized(project,'transient');parts,nodes,counts,nn=topology(p);n=nn-1
    opts=p.get('transient',{});dt=number(opts.get('step_us',.5),.02,100)*1e-6;duration=number(opts.get('duration_ms',1),.01,100)*1e-3
    steps=math.ceil(duration/dt-1e-9);ramp=number(opts.get('ramp_us',20),0,100000)*1e-6
    if steps>12000 or n>45:raise ValueError('حداکثر ۱۲۰۰۰ گام زمانی و ۴۵ گره در حل‌گر گذرا؛ گام را بزرگ‌تر یا زمان را کوتاه‌تر کنید.')
    f=number(p['frequency'],100,2e6);res=[];caps=[];inds=[];sources=[];diodes=[];bjts=[];mosfets=[]
    node=lambda q,j:nodes[q['id'],j]
    for q in parts:
        t=q['type'];v=q['value'];a,b=node(q,0),node(q,1)
        if t in ('resistor','buzzer','capacitor','coil','inductor','pot','led','diode','zener','schottky','mosfet','pmosfet') and v<=0:raise ValueError(q['id']+': مقدار باید مثبت باشد.')
        if t in ('battery','ac','pulse'):
            if a==b:raise ValueError(q['id']+': اتصال کوتاه منبع')
            sources.append((a,b,v,t,q))
        elif t in ('resistor','buzzer'):res.append((a,b,v))
        elif t=='switch':res.append((a,b,.05 if v>=.5 else 1e9))
        elif t=='pot':r1,r2=pot_resistances(q);res.extend([(a,b,r1),(b,node(q,2),r2)])
        elif t=='capacitor':caps.append((a,b,v*1e-9,q['id']))
        elif t in ('coil','inductor'):inds.append((a,b,v*1e-6,number(q.get('esr',1),.001,1e6),q['id']))
        elif t in ('led','diode','zener','schottky'):diodes.append((a,b,t,v,q['id']))
        elif t in ('bjt','pnp'):
            number(v,1,1000);bjts.append((b,a,node(q,2),t,v,q['id']))
        elif t in ('mosfet','pmosfet'):
            number(v,.01,1000);mosfets.append((node(q,1),node(q,0),node(q,2),t,v,number(q.get('vth',2.5),.2,10),q['id']))
        else:raise ValueError(q['id']+': مدل گذرا موجود نیست.')
    li={q[4]:i for i,q in enumerate(inds)};coupled=[];seen=set()
    for c in p.get('couplings',[]):
        if c['a'] not in li or c['b'] not in li or c['a']==c['b']:raise ValueError('تزویج باید میان دو سلف موجود باشد.')
        i,j=li[c['a']],li[c['b']];pair=tuple(sorted((i,j)))
        if pair in seen:raise ValueError('تزویج تکراری است.')
        seen.add(pair);coupled.append((i,j,number(c['k'],-.99,.99)))
    target_info=None
    coil=next((q for q in parts if q['type']=='coil'),None)
    if coil:
        soil=p['target'].get('_soil_response',{});idx=li[coil['id']]
        if soil:
            aa,bb,ll,rr,ident=inds[idx];inds[idx]=(aa,bb,ll+soil.get('delta_L_uH',0)*1e-6,rr+soil.get('delta_R_ohm',0),ident)
        ring=target_ring(coil,p['target'],f)
        if ring:
            r,l,k=ring;idx=li[coil['id']];j=len(inds);inds.append((0,0,l,r,'__target'))
            # Couple target primarily to search winding; also to its paired secondary
            # proportionally to their mutual coupling, maintaining passive L matrix.
            coupled.extend([(idx,j,k)])
            for i,h,kk in list(coupled[:-1]):
                if i==idx:coupled.append((h,j,k*kk))
                elif h==idx:coupled.append((i,j,k*kk))
            target_info=dict(k=k,R_ohm=r,L_uH=l*1e6)
    m=len(inds);L=[[0.]*m for _ in range(m)]
    for i,q in enumerate(inds):L[i][i]=q[2]
    for i,j,k in coupled:L[i][j]=L[j][i]=k*math.sqrt(L[i][i]*L[j][j])
    # Cholesky test: reject nonphysical mutual-inductance matrices.
    chol=[[0.]*m for _ in range(m)]
    for i in range(m):
        for j in range(i+1):
            z=L[i][j]-sum(chol[i][k]*chol[j][k] for k in range(j))
            if i==j:
                if z<=1e-18:raise ValueError('ماتریس اندوکتانس غیرفعال/نامعتبر؛ ضرایب تزویج را اصلاح کنید.')
                chol[i][j]=math.sqrt(z)
            else:chol[i][j]=z/chol[j][j]
    offset=n+len(sources);size=offset+m
    if size==0:raise ValueError('مدار خالی')
    def V(x,a):return x[a-1] if a else 0.
    def vd(x,a,b):return V(x,a)-V(x,b)
    def stampg(A,a,b,g):
        if a:A[a-1][a-1]+=g
        if b:A[b-1][b-1]+=g
        if a and b:A[a-1][b-1]-=g;A[b-1][a-1]-=g
    def stampi(B,a,b,i):
        if a:B[a-1]-=i
        if b:B[b-1]+=i
    def branch(A,a,b,k):
        if a:A[a-1][k]+=1;A[k][a-1]+=1
        if b:A[b-1][k]-=1;A[k][b-1]-=1
    x=[0.]*size;cp=[0.]*len(caps);ip=[0.]*m;time=[]; traces={q['id']+':'+str(j):[] for q in parts for j in range(len(PARTS[q['type']]['pins']))};currents={q['id']:[] for q in parts if q['type'] in ('led','buzzer','coil','inductor','resistor','bjt','pnp','mosfet','pmosfet')}
    tail={k:[] for k in currents};tailv={k:[] for k in traces};stride=max(1,math.ceil(steps/1800));iters=0;worst=0.
    for step in range(1,steps+1):
        t=step*dt;alpha=(1 if step==1 else 2)/dt;old=x[:]
        A0=[[0.]*size for _ in range(size)];B0=[0.]*size
        for i in range(n):A0[i][i]=1e-10
        for a,b,r in res:stampg(A0,a,b,1/r)
        for j,(a,b,c,_) in enumerate(caps):
            g=alpha*c;stampg(A0,a,b,g);stampi(B0,a,b,-g*vd(old,a,b)-(cp[j] if step>1 else 0))
        for j,(a,b,v,kind,q) in enumerate(sources,n):
            branch(A0,a,b,j)
            if kind=='battery':B0[j]=v*(min(1,t/ramp) if ramp else 1)
            elif kind=='ac':B0[j]=v*math.sin(2*math.pi*f*t)
            else:
                period=number(q.get('period_us',100),1,100000)*1e-6;duty=number(q.get('duty',25),1,99)/100
                B0[j]=v if (t%period)<period*duty else 0.
        for i,(a,b,l,r,_) in enumerate(inds):
            k=offset+i;branch(A0,a,b,k)
            for j in range(m):A0[k][offset+j]-=alpha*L[i][j]
            A0[k][k]-=r;B0[k]=-alpha*sum(L[i][j]*old[offset+j] for j in range(m))-(ip[i] if step>1 else 0)
        def linearize(x):
            A=[row[:] for row in A0];B=B0[:]
            for a,b,kind,v,_ in diodes:
                voltage=vd(x,a,b);i,g=_diode_iv(kind,v,voltage);stampg(A,a,b,g);stampi(B,a,b,i-g*voltage)
            for c,b,e,kind,beta,_ in bjts:
                ns=(c,b,e);vs=[V(x,j) for j in ns];ii,J,_=_bjt_model(kind,beta,vs[1],vs[0],vs[2])
                for j,nj in enumerate(ns):
                    if nj:
                        B[nj-1]-=ii[j]-sum(J[j][k]*vs[k] for k in range(3))
                        for k,nk in enumerate(ns):
                            if nk:A[nj-1][nk-1]+=J[j][k]
            for d,g,s,kind,kp,vth,_ in mosfets:
                ns=(d,g,s);vs=[V(x,j) for j in ns];ii,J,_=_mosfet_model(kind,kp,vs[1],vs[0],vs[2],vth)
                for j,nj in enumerate(ns):
                    if nj:
                        B[nj-1]-=ii[j]-sum(J[j][k]*vs[k] for k in range(3))
                        for k,nk in enumerate(ns):
                            if nk:A[nj-1][nk-1]+=J[j][k]
            return A,B
        for it in range(100):
            A,B=linearize(x);y=solve_linear(A,B);delta=max((abs(y[j]-x[j]) for j in range(n)),default=0);damp=min(1.,.15/max(delta,1e-30));x=[u+damp*(v-u) for u,v in zip(x,y)]
            if not all(math.isfinite(z) and abs(z)<1e8 for z in x):raise ValueError('حل گذرا واگرا شد.')
            if delta<2e-7:
                A,B=linearize(x);err=max(abs(sum(a*z for a,z in zip(row,x))-v) for row,v in zip(A,B))
                if err<2e-7:worst=max(worst,err);break
        else:raise ValueError(f'عدم همگرایی در {t*1e6:.2f} µs؛ گام زمانی را کاهش دهید یا مدار را بررسی کنید.')
        iters+=it+1
        for j,(a,b,c,_) in enumerate(caps):cp[j]=alpha*c*(vd(x,a,b)-vd(old,a,b))-(cp[j] if step>1 else 0)
        for i,(a,b,l,r,_) in enumerate(inds):ip[i]=vd(x,a,b)-r*x[offset+i]
        keep=step%stride==0 or step==steps;last=step>steps*.75
        if keep or last:
            if keep:time.append(t*1e3)
            for q in parts:
                ident=q['id'];kind=q['type'];a,b=node(q,0),node(q,1)
                for j in range(len(PARTS[kind]['pins'])):
                    key=ident+':'+str(j);v=V(x,node(q,j))
                    if keep:traces[key].append(v)
                    if last:tailv[key].append(v)
                if ident in currents:
                    if kind=='led':i=_diode_iv(kind,q['value'],vd(x,a,b))[0]
                    elif kind in ('resistor','buzzer'):i=vd(x,a,b)/q['value']
                    elif kind in ('bjt','pnp'):i=_bjt_model(kind,q['value'],V(x,a),V(x,b),V(x,node(q,2)))[0][0]
                    elif kind in ('mosfet','pmosfet'):i=_mosfet_model(kind,q['value'],V(x,node(q,0)),V(x,node(q,1)),V(x,node(q,2)),q.get('vth',2.5))[0][0]
                    else:i=x[offset+li[ident]]
                    if keep:currents[ident].append(i*1000)
                    if last:tail[ident].append(i*1000)
    mean=lambda seq:sum(seq)/len(seq) if seq else 0.
    leds={};buzz={};rows=[];devices={};stats={}
    for q in parts:
        ident=q['id'];a,b=node(q,0),node(q,1);vv=[u-v for u,v in zip(tailv[ident+':0'],tailv[ident+':1'])];i=mean(tail.get(ident,[]));rows.append(dict(id=ident,dc_V=mean(vv),dc_mA=i if ident in currents else None,ac_V=(max(vv)-min(vv))/2,ac_mA=None));stats[ident]=dict(voltage_mean=mean(vv),voltage_pp=max(vv)-min(vv),current_mA=i if ident in currents else None)
        if q['type']=='led':leds[ident]=dict(on=i>.5,current_mA=i,peak_mA=max(tail[ident]))
        if q['type']=='buzzer':buzz[ident]=dict(on=mean(vv)>=3,current_mA=i,voltage=mean(vv))
    coil_stats=None
    if coil:
        z=coil['id'];seq=[a-b for a,b in zip(tailv[z+':0'],tailv[z+':1'])];avg=mean(seq);cross=[j for j in range(1,len(seq)) if seq[j-1]<avg<=seq[j]];hz=(len(cross)-1)/((cross[-1]-cross[0])*dt) if len(cross)>=3 and max(seq)-min(seq)>.05 else None
        coil_stats=dict(id=z,pp_V=max(seq)-min(seq),frequency_Hz=hz,L_uH=inds[li[coil['id']]][2]*1e6,target=target_info)
    for d,g,s,kind,kp,vth,ident in mosfets:
        gate_seq=tailv[ident+':0'];drain_seq=tailv[ident+':1'];source_seq=tailv[ident+':2']
        vg=mean(gate_seq);vd_=mean(drain_seq);vs=mean(source_seq)
        regions={_mosfet_model(kind,kp,vg_,vdv,vsv,vth)[2] for vg_,vdv,vsv in zip(gate_seq,drain_seq,source_seq)}
        region="کلیدزنی" if len(regions)>1 else next(iter(regions))
        devices[ident]=dict(vG=vg,vD=vd_,vS=vs,vGS=vg-vs,vDS=vd_-vs,
            vGS_min=min(gate_seq)-max(source_seq),vGS_max=max(gate_seq)-min(source_seq),
            iD_mA=mean(tail.get(ident,[])),region=region,model="MOSFET آموزشی ساده")
    warnings=[]
    by_id = {p["id"]: p for p in parts}
    for ident,q in leds.items():
        if q['peak_mA']>20:warnings.append(dict(code='led_current',level='warning',message=f'{PARTS[by_id[ident]["type"]].get("name_fa","LED")} {ident}: جریان پیک حدود {q["peak_mA"]:.1f} mA است؛ احتمال اضافه‌جریان.',tip='۲۰ میلی‌آمپر فقط حد مرجع آموزشی است؛ جریان مجاز را از دیتاشیت بررسی کنید. قبل از ساخت واقعی محدودکننده جریان را بررسی کنید.',parts=[ident],wires=[]))
    if f*dt>.05:warnings.append(dict(code='time_step',level='warning',message='گام زمانی نسبت به فرکانس مرجع درشت است.',tip='برای دست‌کم ۲۰ نمونه در هر دوره، گام را کوچک‌تر کنید و نتیجه را مقایسه کنید.',parts=[],wires=[]))
    return dict(warnings=warnings,mode='transient',leds=leds,buzzers=buzz,rows=rows,devices=devices,detectors={},coils={},stats=stats,time_ms=time,traces=traces,currents_mA=currents,coil=coil_stats,steps=steps,step_us=dt*1e6,iterations=iters,max_residual=worst,messages=['حل گذرا با MNA و Newton؛ خازن و سلف با روش ذوزنقه‌ای، گام اول اویلر ضمنی.','نتایج LED و بیزر از میانگین یک‌چهارم پایانی بازه؛ بیزر مدل مقاومتی با آستانه تقریبی ۳ ولت است.','اندوکتانس، تزویج، مدل ترانزیستور و حلقه هدف تقریبی‌اند؛ نتیجه به معنی تأیید ساخت واقعی یا برد تشخیص نیست.'])



def mosfet_switch_demo():
    """A low-side NMOS switch with an ideal pulse gate driver and resistive load."""
    def p(i,t,x,y,v,**kw):
        return dict(id=i,label=i,type=t,x=x,y=y,px=(x-450)/55,pz=(y-270)/50,value=v,**kw)
    parts=[
        p("BAT1","battery",90,265,9),
        p("VP1","pulse",90,85,5,period_us=100,duty=35),
        p("RLOAD","resistor",400,180,150),
        p("Q1","mosfet",680,265,30,vth=2.5),
    ]
    wires=[
        dict(a="BAT1",pa=0,b="RLOAD",pb=0),
        dict(a="RLOAD",pa=1,b="Q1",pb=1),
        dict(a="Q1",pa=2,b="BAT1",pb=1),
        dict(a="VP1",pa=0,b="Q1",pb=0),
        dict(a="VP1",pa=1,b="BAT1",pb=1),
    ]
    return dict(name="آزمایش کلیدزنی ماسفت NMOS",parts=parts,wires=wires,frequency=10000,
        target=dict(material="plastic",diameter=3,distance=15,offset=0,tilt=0),
        analysis="transient",transient=dict(duration_ms=.5,step_us=.5,ramp_us=0),version=4)

def pulse_demo():
    p=rc_demo();p['name']='آزمایش پالس و پاسخ کویل RL';p['parts'][0].update(type='pulse',id='VP1',label='VP1',value=5,period_us=100,duty=30);p['parts'][1].update(value=47);p['parts'][2].update(type='coil',id='L1',label='L1',value=470,esr=2,radius=5)
    for w in p['wires']:
        for k in ('a','b'):w[k]={'BAT1':'VP1','C1':'L1'}.get(w[k],w[k])
    p['frequency']=10000;p['transient']=dict(duration_ms=.5,step_us=.5,ramp_us=0);return p


def transient_netlist(project):
    """Export independent simulator deck. Models are approximate, not identical to Python."""
    p=normalized(project,'transient');parts,nodes,_,_=topology(p);opts=p.get('transient',{});step=number(opts.get('step_us',.5),.02,100)*1e-6;duration=number(opts.get('duration_ms',1),.01,100)*1e-3;ramp=number(opts.get('ramp_us',20),0,100000)*1e-6;f=number(p['frequency'],100,2e6)
    lines=['Behzad Metal Lab transient - generic educational models','* Pin/node mapping follows original project. Independent SPICE models may differ.'];inds={};idx={};qtypes={q['id']:q for q in parts}
    for j,q in enumerate(parts,1):
        t=q['type'];v=q['value'];a,b=[str(nodes[q['id'],k]) for k in (0,1)];ident=q['id'];idx[ident]=j
        lines.append(f'* part {j} {ident.replace(chr(10)," ").replace(chr(13)," ")}')
        if t=='battery':lines.append(f'V{j} {a} {b} PWL(0 0 {ramp:g} {v:g})' if ramp else f'V{j} {a} {b} DC {v:g}')
        elif t=='ac':lines.append(f'V{j} {a} {b} SIN(0 {v:g} {f:g})')
        elif t=='pulse':
            per=number(q.get('period_us',100),1,100000)*1e-6;duty=number(q.get('duty',25),1,99)/100;lines.append(f'V{j} {a} {b} PULSE(0 {v:g} 0 1n 1n {per*duty:g} {per:g})')
        elif t in ('resistor','buzzer','switch'):lines.append(f'R{j} {a} {b} {(.05 if v>=.5 else 1e9) if t=="switch" else v:g}')
        elif t=='capacitor':lines.append(f'C{j} {a} {b} {v:g}n')
        elif t in ('coil','inductor'):
            r=number(q.get('esr',1),.001,1e6);lines.extend([f'Rs{j} {a} x{j} {r:g}',f'L{j} x{j} {b} {v:g}u']);inds[ident]=j
        elif t=='pot':
            r1,r2=pot_resistances(q);lines.extend([f'Ra{j} {a} {b} {r1:g}',f'Rb{j} {b} {nodes[ident,2]} {r2:g}'])
        elif t in ('led','diode','schottky','zener'):
            vf,iref,ideality=(max(.8,v),.01,2.2) if t=='led' else (max(.18,v),.01,1.25) if t=='schottky' else ((.7 if t=='zener' else max(.25,v)),.001,1.8);isat=iref*math.exp(-vf/(ideality*.025852));extra=f' Bv={v:g} Ibv=1u Rs=8' if t=='zener' else ''
            lines.extend([f'D{j} {a} {b} DM{j}',f'.model DM{j} D(Is={isat:g} N={ideality:g}{extra})'])
        elif t in ('bjt','pnp'):
            lines.extend([f'Q{j} {b} {a} {nodes[ident,2]} QM{j}',f'.model QM{j} {"NPN" if t=="bjt" else "PNP"}(Is=1e-14 Bf={v:g} Br=4)'])
        elif t in ('mosfet','pmosfet'):
            vth=number(q.get('vth',2.5),.2,10);kp=v*1e-3
            lines.extend([f'M{j} {nodes[ident,1]} {nodes[ident,0]} {nodes[ident,2]} {nodes[ident,2]} MM{j}',
                          f'.model MM{j} {"NMOS" if t=="mosfet" else "PMOS"}(LEVEL=1 VTO={vth:g} KP={kp:g} LAMBDA=0.015)'])
        else:raise ValueError('مدل SPICE گذرا موجود نیست: '+ident)
    for j,c in enumerate(p.get('couplings',[]),1):lines.append(f'K{j} L{inds[c["a"]]} L{inds[c["b"]]} {number(c["k"],-.99,.99):g}')
    coil=next((q for q in parts if q['type']=='coil'),None)
    if coil:
        ring=target_ring(coil,p['target'],f)
        if ring:
            r,l,k=ring;ident=coil['id'];lines.extend([f'Rtarget xt 0 {r:g}',f'Ltarget xt 0 {l:g}',f'Ktarget L{inds[ident]} Ltarget {k:g}'])
            for j,c in enumerate(p.get('couplings',[]),1):
                other=c['b'] if c['a']==ident else c['a'] if c['b']==ident else None
                if other:lines.append(f'Kt{j} L{inds[other]} Ltarget {k*c["k"]:g}')
    lines.extend([f'.tran {step:g} {duration:g} 0 {step:g} UIC','.end']);return '\n'.join(lines)+'\n'


def compare_target(project):
    import copy
    base=copy.deepcopy(project);base['target']['material']='plastic';r0=transient(base);r1=transient(project)
    def brief(r):return dict(coil=r['coil'],leds=r['leds'],buzzers=r['buzzers'],warnings=r['warnings'])
    return dict(baseline=brief(r0),target=brief(r1))
