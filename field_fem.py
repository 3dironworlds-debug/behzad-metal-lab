"""Linear nodal tetrahedral FEM of magnetostatic scalar correction.
H=H0-grad(phi), H0 from discretized Biot-Savart coil. Weak form
int mur grad(phi).grad(v)=int (mur-1) H0.grad(v).
Finite box Dirichlet correction; no conductive eddy currents in this FEM.
Standard library implementation, structured 6-tetrahedron cube decomposition.
"""
import math, cmath, itertools
from soil_lab import bounded, MU0, PROFILES
from scientific_lab import layers_settings, _payload, layered_response

PERMS=list(itertools.permutations(range(3)))
NOTE='FEM مغناطیس ایستا / خطی: فقط بخش حقیقی تراوایی (μr=1+χ)، سنگ‌ها و هندسه محدود خاک. جریان کویل ورودی مستقل است. جریان گردابی، رسانایی، دی‌الکتریک، کانی غیرخطی و سیم‌پیچ فریت در این حل سه‌بعدی نیستند. مرز دور φ=0 و شبکه درشت‌اند؛ نتیجه به مدار متصل نیست. جریان حلقه معادل در بخش جداگانه AC محاسبه می‌شود.'

def loop_segments(radius,cx,cy,cz,turn_current,n=64):
    ds=[];d=2*math.pi/n;factor=turn_current/(4*math.pi)
    for i in range(n):
        a=(i+.5)*d;c=math.cos(a);s=math.sin(a)
        ds.append((cx+radius*c,cy+radius*s,cz,-radius*s*d*factor,radius*c*d*factor))
    return ds

def H_at(x,y,z,segments):
    hx=hy=hz=0.
    for sx,sy,sz,dx,dy in segments:
        a=x-sx;b=y-sy;c=z-sz;den=(a*a+b*b+c*c+2.5e-7)**1.5
        hx+=dy*c/den;hy-=dx*c/den;hz+=(dx*b-dy*a)/den
    return hx,hy,hz

def solve(p):
    _,coil,s=_payload(p);n=int(bounded(p.get('mesh',14),8,24));turns=bounded(p.get('turns',30),1,3000);current=bounded(p.get('current_A',.1),0,30)
    cx=bounded(p.get('x_cm',0),-30,30)*.01;cy=bounded(p.get('y_cm',0),-25,25)*.01;cz=s['height_cm']*.01;a=bounded(coil.get('radius',5),.2,50)*.01
    # Domain extends beyond glass tank. Expand for very large coils and high lift-off.
    pad=max(.25,a);bounds=((-max(.30+pad,abs(cx)+a+pad),max(.30+pad,abs(cx)+a+pad)),(-max(.25+pad,abs(cy)+a+pad),max(.25+pad,abs(cy)+a+pad)),(-.30-pad,cz+pad))
    h=[(b-a)/n for a,b in bounds];xyz=[[a+i*d for i in range(n+1)] for (a,b),d in zip(bounds,h)];m=n+1;N=m**3;stride=(m*m,m,1)
    def idx(i,j,k):return (i*m+j)*m+k
    def pos(i):return (xyz[0][i//(m*m)],xyz[1][i//m%m],xyz[2][i%m])
    rock=p.get('rocks',[])
    if not isinstance(rock,list) or len(rock)>5:raise ValueError('حداکثر پنج سنگ مجزا.')
    rocks=[]
    for r in rock:
        prof=r.get('profile','basalt')
        if prof not in PROFILES:raise ValueError('جنس سنگ نامعتبر.')
        radius=bounded(r.get('radius_cm',6),1,14)*.01;x=bounded(r.get('x_cm',0),-30,30)*.01;y=bounded(r.get('y_cm',0),-25,25)*.01;z=-bounded(r.get('depth_cm',15),0,30)*.01
        if abs(x)+radius>.30+1e-10 or abs(y)+radius>.25+1e-10 or z+radius>1e-10 or z-radius<-.30-1e-10:raise ValueError('سنگ باید کاملاً در مخزن قرار گیرد.')
        rocks.append((x,y,z,radius,1+bounded(r.get('chi',PROFILES[prof]['chi']),-.0001,1)))
    layer_edges=[];d=0
    for layer in s['layers']:d+=layer['thickness_cm']*.01;layer_edges.append((d,1+layer['chi']))
    def mur(x,y,z):
        if abs(x)>.30 or abs(y)>.25 or not -.30<=z<=0:return 1.,-1
        for i,(rx,ry,rz,r,mu) in enumerate(rocks):
            if (x-rx)**2+(y-ry)**2+(z-rz)**2<=r*r:return mu,i
        return next((mu,-1) for edge,mu in layer_edges if -z<=edge+1e-10)
    seg=loop_segments(a,cx,cy,cz,turns*current);V=h[0]*h[1]*h[2]/6
    # Since orthogonal staircase tetrahedra have only nearest-axis stiffness
    # couplings, store positive conductance per undirected edge.
    diag=[0.]*N;edges=[{} for _ in range(N)];rhs=[0.]*N;hits=[0]*len(rocks);soil_tets=0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                b=(xyz[0][i],xyz[1][j],xyz[2][k]);id0=idx(i,j,k)
                for perm in PERMS:
                    coord=list(b);ids=[id0];cs=[tuple(coord)]
                    for d in perm:coord[d]+=h[d];ids.append(ids[-1]+stride[d]);cs.append(tuple(coord))
                    center=tuple(sum(c[d] for c in cs)/4 for d in range(3));mu,ri=mur(*center)
                    if ri>=0:hits[ri]+=1
                    if abs(center[0])<=.30 and abs(center[1])<=.25 and -.30<=center[2]<=0:soil_tets+=1
                    H=H_at(*center,seg) if mu!=1. else (0.,0.,0.)
                    for t,d in enumerate(perm):
                        u,v=ids[t:t+2];g=mu*V/(h[d]*h[d]);diag[u]+=g;diag[v]+=g;edges[u][v]=edges[u].get(v,0.)+g;edges[v][u]=edges[v].get(u,0.)+g
                        load=(mu-1)*V*H[d]/h[d];rhs[u]-=load;rhs[v]+=load
    inside=[idx(i,j,k) for i in range(1,n) for j in range(1,n) for k in range(1,n)];iset=set(inside)
    neighbors={i:[(j,g) for j,g in edges[i].items() if j in iset] for i in inside}
    # Preconditioned conjugate gradients; Dirichlet boundary phi=0.
    sol=[0.]*N;r=rhs[:];z=[0.]*N;direction=[0.]*N
    for i in inside:z[i]=r[i]/diag[i];direction[i]=z[i]
    rz=sum(r[i]*z[i] for i in inside);norm=math.sqrt(sum(r[i]*r[i] for i in inside));rel=0. if norm==0 else 1.;its=0
    while rel>1e-8 and its<400:
        Ad={i:diag[i]*direction[i]-sum(g*direction[j] for j,g in neighbors[i]) for i in inside};den=sum(direction[i]*Ad[i] for i in inside)
        if den<=0:break
        alpha=rz/den
        for i in inside:sol[i]+=alpha*direction[i];r[i]-=alpha*Ad[i];z[i]=r[i]/diag[i]
        new=sum(r[i]*z[i] for i in inside);rel=math.sqrt(sum(r[i]*r[i] for i in inside))/norm;its+=1
        if rel<=1e-8:break
        beta=new/rz
        for i in inside:direction[i]=z[i]+beta*direction[i]
        rz=new
    points=[];maxB=0.;peak0=0.
    for i in inside:
        x,y,zp=pos(i)
        if abs(x)>.30 or abs(y)>.25 or not -.30<=zp<=0:continue
        mu,ri=mur(x,y,zp);H=H_at(x,y,zp,seg);grad=[(sol[i+stride[d]]-sol[i-stride[d]])/(2*h[d]) for d in range(3)]
        B=[MU0*1e6*mu*(H[d]-grad[d]) for d in range(3)];mag=math.sqrt(sum(v*v for v in B));air=MU0*1e6*math.sqrt(sum(v*v for v in H));maxB=max(maxB,mag);peak0=max(peak0,air)
        points.append(dict(x_cm=x*100,y_cm=y*100,z_cm=zp*100,B_uT=mag,B_air_uT=air,Bxyz_uT=B,rock=ri))
    return dict(points=points,mesh=dict(cells_per_axis=n,nodes=N,tetrahedra=6*n**3,soil_tetrahedra=soil_tets,cell_cm=[d*100 for d in h],rock_tetrahedra=hits),iterations=its,relative_residual=rel,converged=rel<=1e-8,peak_uT=maxB,peak_air_uT=peak0,ampere_turns=turns*current,coil=dict(x_cm=cx*100,y_cm=cy*100,z_cm=cz*100,radius_cm=a*100),rocks=[dict(x_cm=x*100,y_cm=y*100,depth_cm=-z*100,radius_cm=r*100,mu_r=mu) for x,y,z,r,mu in rocks],layers=s['layers'],warnings=['سنگ '+str(i+1)+' کمتر از ۱۰ المان دارد؛ شبکه ریزتر لازم است.' for i,v in enumerate(hits) if v<10],note=NOTE)

def eddy(p):
    # Same equivalent target ring used by engine.coil_impedance, with imposed current.
    from engine import MATERIALS,coil_impedance
    project,coil,s=_payload(p);f=bounded(project['frequency'],100,2e6);w=2*math.pi*f
    material=p.get('material','copper');diam=bounded(p.get('diameter_cm',3),.2,40);th=bounded(p.get('thickness_mm',1),.05,20);I=bounded(p.get('current_A',.1),0,30)
    if material not in MATERIALS:raise ValueError('جنس هدف نامعتبر.')
    rho=MATERIALS[material][1];b=diam*.005;phys=layered_response(coil,f,s)
    if rho is None:return dict(current_A=0,phase_deg=None,current_density_A_m2=0,skin_depth_mm=None,radius_cm=b*100,points=[],note='هدف غیررسانا؛ جریان حلقه معادل صفر است.')
    skin=math.sqrt(2*rho/(w*MU0));width=b*.25;thick=min(th*.001,skin);cross=width*thick;R=rho*2*math.pi*b/cross;L=MU0*b*max(.5,math.log(8*b/math.sqrt(cross/math.pi))-2)
    _,info=coil_impedance(coil,dict(material=material,diameter=diam,thickness_mm=th,distance=max(.2,s['height_cm']+s['depth_cm']),offset=s['offset_cm'],tilt=bounded(p.get('tilt_deg',0),0,90),_soil_response=phys),f)
    mutual=info['k']*math.sqrt(coil['value']*1e-6*L);i=-1j*w*mutual*I/complex(R,w*L);amp=abs(i)
    return dict(current_A=amp,phase_deg=math.degrees(cmath.phase(i)) if amp>0 else None,current_density_A_m2=amp/cross,skin_depth_mm=skin*1000,radius_cm=b*100,R_ohm=R,L_uH=L*1e6,mutual_uH=mutual*1e6,points=[dict(x_cm=b*100*math.cos(j*math.pi/12),y_cm=b*100*math.sin(j*math.pi/12),Jxyz_A_m2=[-amp/cross*math.sin(j*math.pi/12),amp/cross*math.cos(j*math.pi/12),0]) for j in range(24)],note='فازور حلقه معادل در جریان تحریک تعیین‌شده؛ جهت لحظه‌ای هر نیم‌دوره عوض می‌شود. توزیع واقعی جریان گردابی در دیسک یا سنگ حل نشده است؛ مدل با حل‌گر LC هم‌ساز است.')
