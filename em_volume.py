"""Frequency-domain magnetoquasistatic discrete loop model (SI, exp(+jwt)).
Conducting cell graph + concentric target annuli; regularized midpoint partial
inductance. Not edge-element FEM or a calibrated physical detector.
"""
import math, copy, os
from soil_lab import MU0, PROFILES, bounded
from scientific_lab import layers_settings
from engine import MATERIALS
# Keep the optional numerical backend lightweight on desktop computers.
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
try:
    import numpy as np
except (ImportError, OSError):
    np=None

NOTE=('مدل MQS خطی با جریان‌های بسته در شبکه رسانای حجمی و حلقه‌های هم‌مرکز هدف؛ '
      'اندوکتانس جزئی با انتگرال نقطه‌میانی منظم‌شده و عمق پوستی تقریبی. '
      'تراوایی مختلط خاک فقط با تقریب مرتبه اول به پاسخ اضافه می‌شود و در جریان رسانشی کوپل نمی‌شود. '
      'میدان نمایشی شامل جریان‌های رسانشی و میدان اولیه است، نه میدان مغناطش خاک. '
      'FEM لبه‌ای، موج کامل، مغناطش غیرخطی فلز، اثر هسته فریت، خازن انگلی، شیمی و آزمون فیزیکی کامل نیست. '
      'اعداد خاک پیش‌فرض نمونه فرضی‌اند. نتیجه برای ساخت یا عمق تضمین‌شده معتبر نیست.')

def status():
    return {'available':np is not None,'backend':'NumPy' if np is not None else None,
            'version':np.__version__ if np is not None else None,
            'note':'در صورت نبود موتور عددی، install_em.bat را اجرا کنید. امکانات قبلی مستقل هستند.'}

def need():
    if np is None:raise ValueError('موتور عددی NumPy نصب نیست؛ install_em.bat را اجرا کنید.')

def cpair(z):return [float(z.real),float(z.imag)]
def cmag(z):return float(abs(z))
def phase(z):return float(math.degrees(math.atan2(z.imag,z.real))) if abs(z)>1e-30 else None

def poly(vertices,weight=1.,soft=.0005):
    v=np.asarray(vertices,dtype=float);end=np.roll(v,-1,axis=0)
    return (v+end)/2,(end-v)*weight,np.full(len(v),soft)

def combine(groups):
    if not groups:return np.zeros((0,3)),np.zeros((0,3)),np.zeros(0)
    return tuple(np.concatenate([g[i] for g in groups],axis=0) for i in range(3))

def circle(radius,center,turns=1.,normal='z',tilt=0,steps=64,soft=.0005):
    a=np.linspace(0,2*np.pi,steps,endpoint=False)
    if normal=='x':v=np.stack([a*0,radius*np.cos(a),radius*np.sin(a)],axis=1)
    else:
        t=math.radians(tilt);v=np.stack([radius*np.cos(a)*math.cos(t),radius*np.sin(a),-radius*np.cos(a)*math.sin(t)],axis=1)
    return poly(v+np.asarray(center),turns,soft)

def dloop(radius,center,side,turns,soft):
    # Arc plus subdivided straight diameter; orientation consistent (+z normal).
    a=np.linspace(-np.pi/2,np.pi/2,33) if side==1 else np.linspace(np.pi/2,3*np.pi/2,33)
    arc=np.stack([radius*np.cos(a),radius*np.sin(a),a*0],axis=1)
    straight=np.linspace(arc[-1],arc[0],17)[1:-1]
    return poly(np.concatenate([arc,straight])+np.asarray(center),turns,soft)

def geometry(kind,center,radius,turns,rx_radius,rx_turns,separation,rod_length,wire_radius):
    x,y,z=center
    if kind=='dd':
        # Two opposing D-shaped footprints. Adjustable spacing of straight edges.
        tx=dloop(radius,(x-separation/2,y,z),-1,turns,wire_radius)
        rx=dloop(rx_radius,(x+separation/2,y,z),1,rx_turns,wire_radius)
    elif kind=='ferrite':
        # Actual solenoid geometry, AIR-CORE only. No permeability multiplier.
        tx=combine([circle(radius,(x+q,y,z+radius),turns/7,normal='x',soft=wire_radius) for q in np.linspace(-rod_length/2,rod_length/2,7)])
        rx=combine([circle(rx_radius,(x+separation+q,y,z+radius),rx_turns/7,normal='x',soft=wire_radius) for q in np.linspace(-rod_length/2,rod_length/2,7)])
    else:
        tx=circle(radius,center,turns,soft=wire_radius)
        rx=tx if kind=='mono' else circle(rx_radius,(x+separation,y,z),rx_turns,soft=wire_radius)
    return tx,rx

def mutual_matrix(a,b):
    # 1/sqrt(r²+soft_a²+soft_b²) reciprocal softened Neumann kernel.
    if len(a[0])==0 or len(b[0])==0:return np.zeros((len(a[0]),len(b[0])))
    pa,da,sa=a;pb,db,sb=b
    d2=np.sum(pa*pa,axis=1)[:,None]+np.sum(pb*pb,axis=1)[None,:]-2*pa@pb.T
    den=np.sqrt(np.maximum(d2,0)+sa[:,None]**2+sb[None,:]**2)
    return 1e-7*(da@db.T)/den

def field(points,segments,amps):
    p,d,s=segments
    if not len(p):return np.zeros((len(points),3),complex)
    out=[]
    for batch in np.array_split(points,max(1,math.ceil(len(points)/128))):
        dr=batch[:,None,:]-p[None,:,:]
        den=(np.sum(dr*dr,axis=2)+s[None,:]**2)**1.5
        out.append(1e-7*np.sum(np.cross(d[None,:,:],dr)*np.asarray(amps)[None,:,None]/den[:,:,None],axis=1))
    return np.concatenate(out,axis=0) if out else np.zeros((0,3),complex)

def cycle_basis(n,edges):
    """Independent fundamental loops: B C = 0, including isolated components."""
    parent=list(range(n));tree=[[] for _ in range(n)];chords=[]
    def root(a):
        while a!=parent[a]:parent[a]=parent[parent[a]];a=parent[a]
        return a
    for e,(u,v) in enumerate(edges):
        a,b=root(u),root(v)
        if a==b:chords.append((e,u,v))
        else:parent[b]=a;tree[u].append((v,e,1));tree[v].append((u,e,-1))
    C=np.zeros((len(edges),len(chords)))
    for j,(e,u,v) in enumerate(chords):
        C[e,j]=1;prev={v:None};stack=[v]
        while stack and u not in prev:
            a=stack.pop()
            for b,k,sgn in tree[a]:
                if b not in prev:prev[b]=(a,k,sgn);stack.append(b)
        a=u
        while a!=v:
            a,k,sgn=prev[a];C[k,j]=sgn
    return C

def grid(layers,rocks,mesh):
    # The finite tank is 60x50x30 cm; cell-center graph; harmonic conductivity on each edge.
    nx,ny,nz=mesh;size=np.array([.6,.5,.3]);step=size/mesh;origin=np.array([-.3,-.25,-.3]);V=float(np.prod(step))
    pts=np.array([origin+(np.array([i,j,k])+.5)*step for i in range(nx) for j in range(ny) for k in range(nz)])
    prop=np.zeros((len(pts),3));labels=[];hits=[0]*len(rocks);lh=[0]*len(layers);cum=np.cumsum([r['thickness_cm']*.01 for r in layers])
    for i,p in enumerate(pts):
        k=min(len(layers)-1,int(np.searchsorted(cum,-p[2])));row=layers[k];lh[k]+=1;label='layer:'+str(k+1)
        for ri,r in enumerate(rocks):
            if np.linalg.norm(p-r['center'])<=r['radius']:
                row=r;hits[ri]+=1;label='rock:'+str(ri+1);break
        prop[i]=row['sigma'],row['chi'],row['loss'];labels.append(label)
    edges=[];mid=[];dl=[];soft=[];R=[];area=[]
    def ind(i,j,k):return (i*ny+j)*nz+k
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                a=ind(i,j,k)
                for axis,limit in enumerate(mesh):
                    q=[i,j,k];q[axis]+=1
                    if q[axis]>=limit:continue
                    b=ind(*q);s,t=prop[a,0],prop[b,0]
                    if min(s,t)<=1e-14:continue
                    conduct=2*s*t/(s+t);ar=V/step[axis]
                    edges.append((a,b));mid.append((pts[a]+pts[b])/2);dl.append(pts[b]-pts[a]);soft.append(.45*math.sqrt(ar/math.pi));R.append(step[axis]/(conduct*ar));area.append(ar)
    g=(np.asarray(mid).reshape(-1,3),np.asarray(dl).reshape(-1,3),np.asarray(soft))
    C=cycle_basis(len(pts),edges)
    return dict(points=pts,props=prop,labels=labels,edges=edges,segments=g,C=C,R=np.asarray(R),area=np.asarray(area),cell=step,volume=V,hits=hits,layer_hits=lh)

def target_disk(material,diameter,thickness,center,tilt,rings,f):
    rho=MATERIALS[material][1]
    if rho is None:return [],[],[],None
    a=diameter/2;dr=a/rings;skin=math.sqrt(2*rho/(2*math.pi*f*MU0));effective=min(thickness,2*skin)
    groups=[];R=[];meta=[]
    for j in range(rings):
        r=(j+.5)*dr;ar=dr*effective
        groups.append(circle(r,center,tilt=tilt,steps=64,soft=max(1e-6,.5*math.sqrt(ar/math.pi))))
        R.append(rho*2*math.pi*r/ar)
        meta.append(dict(radius_cm=r*100,cross_section_m2=ar))
    return groups,R,meta,skin

def parse(p):
    project=p['project'];coils=[x for x in project['parts'] if x['type']=='coil']
    if len(coils)!=1:raise ValueError('در شماتیک دقیقاً یک کویل جست‌وجو لازم است. گیرنده مستقل در همین آزمایشگاه تعریف می‌شود.')
    co=coils[0];s=p.get('soil',{});layers=layers_settings(s)
    if layers is None:
        from soil_lab import settings
        q=settings(s);layers=[{**{k:q[k] for k in ('profile','sigma','chi','loss','eps')},'thickness_cm':30}]
    rocks=[]
    if not isinstance(p.get('rocks',[]),list) or len(p.get('rocks',[]))>5:raise ValueError('حداکثر ۵ سنگ')
    for raw in p.get('rocks',[]):
        prof=raw.get('profile','basalt');r=PROFILES[prof];rad=bounded(raw.get('radius_cm',7),1,14)*.01
        c=np.array([bounded(raw.get('x_cm',0),-30,30),bounded(raw.get('y_cm',0),-25,25),-bounded(raw.get('depth_cm',15),0,30)])*.01
        if np.any(np.abs(c[:2])+rad>np.array([.3,.25])+1e-10) or c[2]+rad>1e-10 or c[2]-rad<-.3-1e-10:raise ValueError('سنگ باید کاملاً در مخزن باشد.')
        if any(np.linalg.norm(c-t['center'])<rad+t['radius'] for t in rocks):raise ValueError('سنگ‌ها با هم تداخل دارند.')
        rocks.append(dict(center=c,radius=rad,profile=prof,sigma=bounded(raw.get('sigma',r['sigma']),0,10),chi=bounded(raw.get('chi',r['chi']),-.0001,1),loss=bounded(raw.get('loss',r['loss']),0,.5)))
    material=p.get('material','copper')
    if material not in MATERIALS:raise ValueError('جنس هدف نامعتبر است.')
    dia=bounded(p.get('diameter_cm',3),.2,20)*.01;th=bounded(p.get('thickness_mm',1),.05,20)*.001;tilt=bounded(p.get('tilt_deg',0),0,90)
    tc=np.array([bounded(p.get('target_x_cm',0),-30,30),bounded(p.get('target_y_cm',0),-25,25),-bounded(s.get('depth_cm',5),0,30)])*.01
    angle=math.radians(tilt);extent=np.array([dia/2*math.cos(angle)+th/2*math.sin(angle),dia/2,dia/2*math.sin(angle)+th/2*math.cos(angle)])
    if abs(tc[0])+extent[0]>.3+1e-10 or abs(tc[1])+extent[1]>.25+1e-10 or tc[2]+extent[2]>1e-10 or tc[2]-extent[2]<-.3-1e-10:raise ValueError('هدف با زاویه فعلی کاملاً در مخزن قرار نمی‌گیرد.')
    kind=p.get('geometry','mono')
    if kind not in ('mono','dd','separate','ferrite'):raise ValueError('نوع کویل نامعتبر')
    radius=bounded(co.get('radius',5),.2,30)*.01;rx_radius=bounded(p.get('rx_radius_cm',radius*100),.2,30)*.01
    turns=bounded(p.get('turns',30),1,1000);rt=bounded(p.get('rx_turns',30),1,1000);sep=bounded(p.get('separation_cm',5),.1,50)*.01
    rod=bounded(p.get('rod_length_cm',8),1,30)*.01;wire=bounded(p.get('wire_diameter_mm',.5),.05,5)*.0005
    height=bounded(s.get('height_cm',2),.2,30)*.01;x=bounded(p.get('x_cm',0),-30,30)*.01;y=bounded(p.get('y_cm',0),-25,25)*.01
    f=bounded(p.get('frequency_Hz',project.get('frequency',100000)),100,500000)
    return dict(project=project,coil=co,layers=layers,rocks=rocks,material=material,diameter=dia,thickness=th,tilt=tilt,target=tc,kind=kind,radius=radius,rx_radius=rx_radius,turns=turns,rx_turns=rt,separation=sep,rod_length=rod,wire=wire,height=height,x=x,y=y,f=f,drive=bounded(p.get('current_A',.1),0,10),mesh_level=int(bounded(p.get('mesh',1),0,2)),rings=int(bounded(p.get('rings',5),2,8)))

MESHES=[(5,4,3),(7,6,4),(9,7,5)]
class Model:
    def __init__(self,c):
        self.c=c;self.g=grid(c['layers'],c['rocks'],MESHES[c['mesh_level']]);g=self.g
        groups,R,meta,skin=target_disk(c['material'],c['diameter'],c['thickness'],c['target'],c['tilt'],c['rings'],c['f'])
        self.meta=meta;self.skin=skin;self.groups=groups;self.seg=combine([g['segments']]+groups)
        self.ng=len(g['edges']);self.nc=g['C'].shape[1];self.nr=len(groups);n=self.nc+self.nr
        # Map independent closed currents to filament segments. Target rings have no radial current degrees of freedom.
        D=np.zeros((len(self.seg[0]),n));D[:self.ng,:self.nc]=g['C'];off=self.ng
        for i,grp in enumerate(groups):D[off:off+len(grp[0]),self.nc+i]=1;off+=len(grp[0])
        self.D=D;w=2*math.pi*c['f'];self.w=w
        r=np.zeros((n,n));r[:self.nc,:self.nc]=g['C'].T@(g['R'][:,None]*g['C'])
        for i,v in enumerate(R):r[self.nc+i,self.nc+i]=v
        self.R=r
        L=D.T@mutual_matrix(self.seg,self.seg)@D;L=(L+L.T)/2
        self.L=L;self.Z=r+1j*w*L
        # A passive R matrix provides a stable scaling of loop equations.
        self.scale=np.sqrt(np.maximum(np.diag(r),1e-30))
        self.Zscaled=self.Z/self.scale[:,None]/self.scale[None,:]
    def coils(self,x,y,h):
        c=self.c;return geometry(c['kind'],(x,y,h),c['radius'],c['turns'],c['rx_radius'],c['rx_turns'],c['separation'],c['rod_length'],c['wire'])
    def excite(self,positions,full_map=False):
        # Columns are coil positions, one solve for all excitations.
        c,g,w=self.c,self.g,self.w;coils=[self.coils(*p) for p in positions];txm=[];rxm=[];direct=[];mt=[];mr=[];selfL=[]
        chi=g['props'][:,1]-1j*g['props'][:,2]
        for tx,rx in coils:
            txm.append(self.D.T@mutual_matrix(self.seg,tx).sum(axis=1));rxm.append(self.D.T@mutual_matrix(self.seg,rx).sum(axis=1))
            direct.append(float(mutual_matrix(tx,rx).sum()));selfL.append(direct[-1] if rx is tx else float(mutual_matrix(tx,tx).sum()))
            Ht=field(g['points'],tx,np.ones(len(tx[0]))).real/MU0;Hr=Ht if rx is tx else field(g['points'],rx,np.ones(len(rx[0]))).real/MU0
            mt.append(MU0*g['volume']*np.sum(chi*np.sum(Ht*Ht,axis=1)))
            mr.append(MU0*g['volume']*np.sum(chi*np.sum(Ht*Hr,axis=1)))
        M=np.asarray(txm).T;Q=np.asarray(rxm).T;rhs=-1j*w*M;ng=self.nc
        def lin(n):
            if n==0:return np.zeros((0,len(positions)),complex)
            s=self.scale[:n];return np.linalg.solve(self.Zscaled[:n,:n],rhs[:n]/s[:,None])/s[:,None]
        try:Ig=lin(ng);I=lin(len(self.scale))
        except np.linalg.LinAlgError as e:raise ValueError('حل دستگاه جریان ناموفق بود؛ شبکه یا خواص مواد را بررسی کنید.') from e
        rows=[]
        for i,(x,y,h) in enumerate(positions):
            z0=1j*w*(M[:ng,i]@Ig[:,i]+mt[i]);z1=1j*w*(M[:,i]@I[:,i]+mt[i]);rx0=-1j*w*(Q[:ng,i]@Ig[:,i]+mr[i]);rx1=-1j*w*(Q[:,i]@I[:,i]+mr[i]);res=self.Z@I[:,i]-rhs[:,i]
            relative=float(np.linalg.norm(res)/max(1e-30,np.linalg.norm(rhs[:,i])))
            loss=float(np.real(np.vdot(I[:,i],self.R@I[:,i]))) # per unit peak current, factor 1/2 for power
            power_error=abs(z1.real-(loss+(1j*w*mt[i]).real))/max(1e-30,abs(z1.real),loss)
            currents=self.D@I[:,i];div=np.zeros(len(g['points']),complex)
            for j,(u,v) in enumerate(g['edges']):div[u]-=currents[j];div[v]+=currents[j]
            rows.append(dict(x_cm=x*100,y_cm=y*100,height_cm=h*100,ground_Z_ohm=cpair(z0),total_delta_Z_ohm=cpair(z1),target_delta_Z_ohm=cpair(z1-z0),rx_ground_V_per_A=cpair(rx0),rx_target_V_per_A=cpair(rx1-rx0),rx_total_secondary_V_per_A=cpair(rx1),rx_direct_V_per_A=cpair(-1j*w*direct[i]),geometry_air_L_uH=selfL[i]*1e6,relative_residual=relative,current_continuity_A_per_A=float(np.max(np.abs(div),initial=0)),power_balance_relative=float(power_error),loss_W_per_Apeak2=loss/2))
        out={'rows':rows}
        if full_map:
            i=0;currents=self.D@I[:,i]*c['drive'];tx,rx=coils[i];primary=field(g['points'],tx,np.full(len(tx[0]),c['drive']));secondary=field(g['points'],self.seg,currents)
            points=[]
            for j,(p,prop) in enumerate(zip(g['points'],g['props'])):
                points.append(dict(x_cm=float(p[0]*100),y_cm=float(p[1]*100),z_cm=float(p[2]*100),sigma=float(prop[0]),region=g['labels'][j],B_primary_uT=float(np.linalg.norm(primary[j])*1e6),B_secondary_uT=float(np.linalg.norm(secondary[j])*1e6),B_total_uT=float(np.linalg.norm(primary[j]+secondary[j])*1e6)))
            edges=[dict(x_cm=float(a[0]*100),y_cm=float(a[1]*100),z_cm=float(a[2]*100),dxyz_cm=(d*100).tolist(),current_A=cmag(v),J_A_m2=cmag(v)/float(g['area'][j]),phase_deg=phase(v),current_phasor_A=cpair(v)) for j,(a,d,v) in enumerate(zip(g['segments'][0],g['segments'][1],currents[:self.ng]))]
            rings=[{**m,'current_A':cmag(I[ng+j,i]*c['drive']),'phase_deg':phase(I[ng+j,i]*c['drive']),'J_A_m2':cmag(I[ng+j,i]*c['drive'])/m['cross_section_m2']} for j,m in enumerate(self.meta)]
            def paths(group):return [{'mid_cm':(a*100).tolist(),'vector_cm':(d*100).tolist()} for a,d in zip(group[0],group[1])]
            # Keep rendered geometry independent of turn-current weights.
            a,b=self.coils(*positions[0]);view=geometry(c['kind'],positions[0],c['radius'],1,c['rx_radius'],1,c['separation'],c['rod_length'],c['wire'])
            out.update(points=points,edges=edges,target_rings=rings,tx_path=paths(view[0]),rx_path=paths(view[1]),target_segments=[paths(x) for x in self.groups])
        return out

def _z(pair):return complex(*pair)

def circuit(c,row):
    """Use computed impedance at the exact AC frequency; never synthesize an alarm."""
    from engine import simulate, normalized
    from advisor import analyze
    p=copy.deepcopy(c['project']);p['frequency']=c['f'];p['target']={'material':'plastic','diameter':3,'distance':15,'offset':0,'tilt':0}
    if p.get('analysis') not in (None,'ac'):return {'available':False,'reason':'این اتصال فقط برای حل AC با یک کویل است؛ PI و مدار گذرا از مسیر قبلی قابل اجرا هستند.'}
    try:
        normalized(p)
        if analyze(p).get('blocked'):raise ValueError('شماتیک دارای خطای مسدودکننده است.')
        co=c['coil'];base=complex(bounded(co.get('esr',1),.001,1e6),2*math.pi*c['f']*bounded(co['value'],.001,1e6)*1e-6)
        z0=base+_z(row['ground_Z_ohm']);z1=base+_z(row['total_delta_Z_ohm'])
        if min(z0.real,z1.real)<=0 or min(z0.imag,z1.imag)<=0:raise ValueError('امپدانس معادل نامعتبر است؛ L/R واقعی و هندسه کویل را بررسی کنید.')
        a=simulate(p,em_impedances=(z0,z0));b=simulate(p,em_impedances=(z1,z0))
        def brief(r):
            d=next(iter(r['detectors'].values()),{});i=next((x.get('ac_mA') for x in r['rows'] if x['id']==co['id']),None)
            return dict(signal_V=d.get('signal'),coil_current_A=None if i is None else i/1000,leds=r['leds'],buzzers=r['buzzers'],led_on=any(x['on'] for x in r['leds'].values()),buzzer_on=any(x['on'] for x in r['buzzers'].values()))
        return {'available':True,'baseline':brief(a),'target':brief(b),'Z_ground_ohm':cpair(z0),'Z_target_ohm':cpair(z1),'note':'مدار AC واقعی نرم‌افزار با امپدانس محاسبه‌شده؛ گیرنده مجزا هنوز به شماتیک وصل نیست. L و R هوای کویل از شماتیک گرفته می‌شود.'}
    except (ValueError,KeyError,TypeError) as e:return {'available':False,'reason':str(e)}

def receiver(p,c,row,reference):
    k=1.380649e-23;temp=bounded(p.get('temperature_C',25),-20,100)+273.15
    bandwidth=bounded(p.get('bandwidth_Hz',100),.1,100000);R=bounded(p.get('rx_R_ohm',20),.001,1e6);en=bounded(p.get('amp_noise_nV_sqrtHz',10),0,100000)*1e-9;env=bounded(p.get('environment_noise_uV',1),0,1e6)*1e-6
    noise=math.sqrt((4*k*temp*R+en**2)*bandwidth+env**2);I=c['drive']
    direct=_z(row['rx_direct_V_per_A']);ground=_z(row['rx_ground_V_per_A']);target=_z(row['rx_target_V_per_A']);ref=_z(reference['rx_direct_V_per_A'])+_z(reference['rx_ground_V_per_A'])
    # Ideal reference subtraction with explicit gain/phase errors, not an actual analog circuit.
    gain_error=bounded(p.get('balance_gain_percent',0),-100,100)/100;angle=math.radians(bounded(p.get('balance_phase_deg',0),-180,180));trim=(1+gain_error)*complex(math.cos(angle),math.sin(angle));amp=bounded(p.get('receiver_gain',10),1,10000);limit=bounded(p.get('receiver_limit_V',2),.01,30)
    raw=I*(direct+ground+target);balanced=I*(direct+ground+target-trim*ref);ground_residual=I*(direct+ground-trim*ref);signal=I*target;rms=abs(signal)/math.sqrt(2);snr=20*math.log10(rms/noise) if rms>0 and noise>0 else None
    thresh=max(bounded(p.get('threshold_uV',2),0,1e9)*1e-6,3*noise);clip=amp*abs(balanced)>limit
    return dict(raw_peak_V=cpair(raw),ground_residual_peak_V=cpair(ground_residual),balanced_peak_V=cpair(balanced),target_peak_V=cpair(signal),target_rms_uV=float(rms*1e6),noise_rms_uV=noise*1e6,snr_dB=snr,threshold_rms_uV=thresh*1e6,software_alarm=bool(not clip and abs(balanced)/math.sqrt(2)>thresh),target_above_noise=bool(rms>thresh),gain_stage_peak_V=min(limit,amp*abs(balanced)),gain_stage_clipped=bool(clip),note='مدل گیرنده مدار باز با جریان تحریک مستقل؛ تفریق فازوری و محدودیت دامنه تقریبی است. هشدار عددی صدا و نور مدار را تغییر نمی‌دهد.')

def model_info(m):
    c,g=m.c,m.g;warnings=[]
    if any(v<1 for v in g['layer_hits']):warnings.append('حداقل یک لایه در نمونه‌برداری مرکز سلول دیده نشده است؛ شبکه ریزتر لازم است.')
    for i,v in enumerate(g['hits']):
        if v<4:warnings.append(f'سنگ {i+1}: فقط {v} سلول؛ تفکیک هندسی ناکافی است.')
    if max(abs(x) for x in g['props'][:,1])>.1:warnings.append('پذیرفتاری زیاد است؛ تقریب مرتبه اول مغناطش قابل اتکا نیست.')
    if c['material'] in ('iron','steel'):warnings.append('هدف آهنی فقط از نظر رسانایی مدل شده؛ مغناطش و تفکیک آهن معتبر نیست.')
    if c['kind']=='ferrite':warnings.append('سیم‌پیچ استوانه‌ای با هسته هوایی مدل شده؛ اثر هسته فریت محاسبه نشده است.')
    if c['kind']=='dd':warnings.append('هندسه DD شامل دو سیم‌پیچ D با فاصله قابل تنظیم است؛ بالانس مکانیکی واقعی باید اندازه‌گیری شود.')
    if any(r['eps']!=1 for r in c['layers']):warnings.append('گذار دی‌الکتریک در MQS صرف‌نظر شده است؛ فقط σ، χ و χ″ وارد این حل می‌شوند.')
    if m.skin and c['thickness']>2*m.skin:warnings.append('ضخامت مؤثر حلقه هدف با ۲× عمق پوستی محدود شده؛ توزیع در ضخامت حل نشده است.')
    # Rings overlap ground cells geometrically; the thin target displaces no cells in the coarse model.
    if any(r['sigma']>0 for r in c['layers']) and m.nr:warnings.append('هدف نازک به شبکه خاک افزوده شده؛ جابه‌جایی حجمی خاک و تماس الکتریکی هدف با خاک مدل نشده است.')
    if c['radius']<min(g['cell'])*.75:warnings.append('کویل نسبت به سلول خاک کوچک است؛ همگرایی شبکه را بررسی کنید.')
    if c['height']<min(g['cell'])*.25:warnings.append('ارتفاع کم در مقایسه با شبکه؛ میدان نزدیک سیم و سطح خاک ممکن است کم‌تفکیک باشد.')
    return dict(mesh=list(MESHES[c['mesh_level']]),cells=len(g['points']),edges=m.ng,independent_ground_loops=m.nc,target_rings=m.nr,cell_cm=(g['cell']*100).tolist(),rock_cells=g['hits'],layer_cells=g['layer_hits'],skin_depth_mm=None if m.skin is None else m.skin*1000,warnings=warnings)

def run(p):
    need();c=parse(p);mode=p.get('mode','point');pos=(c['x'],c['y'],c['height']);refh=bounded(p.get('balance_height_cm',c['height']*100),.2,30)*.01
    refpos=(bounded(p.get('balance_x_cm',0),-30,30)*.01,bounded(p.get('balance_y_cm',0),-25,25)*.01,refh)
    def evaluate(conf,positions,full=False,with_circuit=True):
        model=Model(conf);out=model.excite([*positions,refpos],full_map=full);ref=out['rows'].pop();out['reference']=ref
        for row in out['rows']:
            row['receiver']=receiver(p,conf,row,ref)
            if with_circuit:row['circuit']=circuit(conf,row)
        out['mesh']=model_info(model);out['frequency_Hz']=conf['f'];
        l=out['rows'][0]['geometry_air_L_uH'];measured=float(conf['coil']['value']);out['mesh']['geometry_air_L_uH']=l;out['mesh']['schematic_air_L_uH']=measured
        if abs(l-measured)/max(measured,1e-12)>.3:out['mesh']['warnings'].append('اندوکتانس هندسه تقریبی با L شماتیک بیش از ۳۰٪ اختلاف دارد؛ دور و ابعاد را با اندازه‌گیری واقعی تطبیق دهید.')
        return out
    if mode=='point':out=evaluate(c,[pos],True)
    elif mode=='map':
        span=bounded(p.get('span_cm',15),1,25)*.01;count=int(bounded(p.get('map_count',5),3,7));xs=np.linspace(max(-.3,c['x']-span),min(.3,c['x']+span),count);ys=np.linspace(max(-.25,c['y']-span),min(.25,c['y']+span),count)
        out=evaluate(c,[(float(x),float(y),c['height']) for y in ys for x in xs]);out['map_shape']=[count,count];out['map_x_cm']=(xs*100).tolist();out['map_y_cm']=(ys*100).tolist()
    elif mode=='volume':
        # Three horizontal scan maps with a target at different depths; new system per depth.
        span=bounded(p.get('span_cm',15),1,20)*.01;xs=np.linspace(max(-.3,c['x']-span),min(.3,c['x']+span),3);ys=np.linspace(max(-.25,c['y']-span),min(.25,c['y']+span),3)
        half=c['diameter']/2*math.sin(math.radians(c['tilt']))+c['thickness']/2*math.cos(math.radians(c['tilt']));depths=np.linspace(max(.01,half),min(.29,.3-half),3)
        if depths[0]>=depths[-1]:raise ValueError('هدف برای اسکن عمق بیش از اندازه بزرگ است.')
        slices=[]
        for depth in depths:
            cc={**c,'target':np.array([*c['target'][:2],-depth])};a=evaluate(cc,[(float(x),float(y),c['height']) for y in ys for x in xs]);slices.append({'depth_cm':float(depth*100),'rows':a['rows'],'mesh':a['mesh']})
        out={'rows':slices[0]['rows'],'slices':slices,'map_shape':[3,3],'map_x_cm':(xs*100).tolist(),'map_y_cm':(ys*100).tolist(),'mesh':slices[0]['mesh'],'frequency_Hz':c['f']}
    elif mode=='convergence':
        # Independent grid and annulus refinements, not a certificate of physical accuracy.
        levels=[]
        for lev,rings in [(0,3),(1,5),(2,8)]:
            a=evaluate({**c,'mesh_level':lev,'rings':rings},[pos],False);row=a['rows'][0];levels.append({'level':lev,'mesh':a['mesh'],'row':row})
        out={'rows':[x['row'] for x in levels],'levels':levels,'mesh':levels[-1]['mesh'],'frequency_Hz':c['f']}
        def change(key):
            a,b=(_z(x['row'][key]) for x in levels[-2:]);return {'absolute':cmag(b-a),'relative':cmag(b-a)/cmag(b) if abs(b)>1e-18 else None}
        out['changes']={k:change(k) for k in ('ground_Z_ohm','target_delta_Z_ohm','rx_target_V_per_A')}
    elif mode=='spectrum':
        fs=p.get('frequencies_Hz',[5000,10000,20000,40000,80000]);
        if not isinstance(fs,list) or not 1<=len(fs)<=7:raise ValueError('۱ تا ۷ فرکانس وارد کنید.')
        rows=[];mesh=None
        for f in fs:
            cc={**c,'f':bounded(f,100,500000)};a=evaluate(cc,[pos]);row=a['rows'][0];row['frequency_Hz']=cc['f'];rows.append(row);mesh=a['mesh']
        out={'rows':rows,'mesh':mesh,'frequency_Hz':None}
    else:raise ValueError('نوع آزمایش نامعتبر')
    out.update(mode=mode,geometry=c['kind'],target={'material':c['material'],'center_cm':(c['target']*100).tolist(),'diameter_cm':c['diameter']*100,'tilt_deg':c['tilt']},drive_A_peak=c['drive'],note=NOTE,sources=['https://www.sciencedirect.com/science/article/pii/S004578252200038X','https://www.sciencedirect.com/science/article/abs/pii/S0010465521001168','https://www.epa.gov/environmental-geophysics/frequency-domain-electromagnetic-fdem'])
    return out

def validate_calibration(p):
    from scientific_lab import calibrate
    train=p.get('train',[]);test=p.get('test',[])
    if not isinstance(test,list) or not 2<=len(test)<=100:raise ValueError('حداقل دو و حداکثر صد نقطه آزمون مستقل لازم است.')
    fit=calibrate({'rows':train});rows=[]
    for r in test:
        x=bounded(r['model'],-1e9,1e9);y=bounded(r['measured'],-1e9,1e9);pred=x*fit['gain']+fit['offset'];rows.append(dict(model=x,measured=y,predicted=pred,residual=y-pred))
    return dict(gain=fit['gain'],offset=fit['offset'],train_rmse=fit['rmse'],test_rmse=math.sqrt(sum(x['residual']**2 for x in rows)/len(rows)),rows=rows,note='برازش فقط از مجموعه آموزش؛ خطا روی داده آزمون جداگانه محاسبه می‌شود. مستقل بودن داده‌ها باید توسط کاربر تضمین شود؛ هیچ پارامتری به مدار اعمال نمی‌شود.')
