'use strict';
/* Standalone WebGL1 renderer. Geometry primitives and all part meshes are written here.
   Works with no Three.js, remote assets, dependencies, WebGL extensions, or 3D imports. */
(function(){
const rgb=hex=>{if(Array.isArray(hex))return hex;let x=hex.replace('#','');return [parseInt(x.slice(0,2),16)/255,parseInt(x.slice(2,4),16)/255,parseInt(x.slice(4,6),16)/255]};
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const mul=(a,b)=>{const out=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++){let v=0;for(let k=0;k<4;k++)v+=a[k*4+r]*b[c*4+k];out[c*4+r]=v}return out};
const clamp=(a,min,max)=>Math.min(max,Math.max(min,a));
class Mesh{
 constructor(){this.vertices=[];this.origin={x:0,y:0,z:0,angle:0,sx:1,sy:1,sz:1}}
 setOrigin(p){const s=p.scale||{};this.origin={x:p.x||0,y:p.y||0,z:p.z||0,angle:(p.angle||0)*Math.PI/180,sx:s.x||1,sy:s.y||1,sz:s.z||1};}
 tr(p){let a=this.origin.angle,c=Math.cos(a),s=Math.sin(a),x=p[0]*this.origin.sx,z=p[2]*this.origin.sz,y=p[1]*this.origin.sy;return [this.origin.x+x*c+z*s,y+this.origin.y,this.origin.z-x*s+z*c]}
 tn(n){let a=this.origin.angle,c=Math.cos(a),s=Math.sin(a),v=[n[0]/this.origin.sx,n[1]/this.origin.sy,n[2]/this.origin.sz],l=Math.hypot(...v)||1;v=v.map(x=>x/l);return [v[0]*c+v[2]*s,v[1],-v[0]*s+v[2]*c]}
 tri(a,b,c,n,color){let pts=[a,b,c],co=rgb(color),nn=this.tn(n);for(let p of pts){this.vertices.push(...this.tr(p),...nn,...co)}}
 face(a,b,c,d,color){let n=norm(cross(sub(b,a),sub(d,a)));this.tri(a,b,c,n,color);this.tri(a,c,d,n,color)}
 box(x,y,z,w,h,d,color){let X=x-w/2,Y=y-h/2,Z=z-d/2,xx=x+w/2,yy=y+h/2,zz=z+d/2;
 this.face([X,yy,Z],[X,yy,zz],[xx,yy,zz],[xx,yy,Z],color);
 this.face([X,Y,zz],[X,Y,Z],[xx,Y,Z],[xx,Y,zz],color);
 this.face([X,Y,zz],[xx,Y,zz],[xx,yy,zz],[X,yy,zz],color);
 this.face([xx,Y,Z],[X,Y,Z],[X,yy,Z],[xx,yy,Z],color);
 this.face([X,Y,Z],[X,Y,zz],[X,yy,zz],[X,yy,Z],color);
 this.face([xx,Y,zz],[xx,Y,Z],[xx,yy,Z],[xx,yy,zz],color);
 }
 tube(a,b,r,color,sides=10){const start=a,end=b,axis=norm(sub(end,start)),ref=Math.abs(dot(axis,[0,1,0]))>.87?[1,0,0]:[0,1,0],u=norm(cross(axis,ref)),v=norm(cross(axis,u));const c=rgb(color);
 for(let i=0;i<sides;i++){let t=i*2*Math.PI/sides,q=(i+1)*2*Math.PI/sides;let p=(s,k)=>s.map((n,j)=>n+r*(u[j]*Math.cos(k)+v[j]*Math.sin(k)));let A=p(start,t),B=p(start,q),C=p(end,q),D=p(end,t);let normal=norm(cross(sub(B,A),sub(D,A)));this.tri(A,B,C,normal,c);this.tri(A,C,D,normal,c);this.tri(start,B,A,axis.map(x=>-x),c);this.tri(end,D,C,axis,c)}
 }
 cyl(x,y,z,r,h,color,sides=14){this.tube([x,y-h/2,z],[x,y+h/2,z],r,color,sides)}
 sphere(x,y,z,r,color,lat=8,lon=12){let C=rgb(color);for(let j=0;j<lat;j++){let a=j*Math.PI/lat,b=(j+1)*Math.PI/lat;for(let k=0;k<lon;k++){let f=k*2*Math.PI/lon,g=(k+1)*2*Math.PI/lon;let p=(th,ph)=>[x+r*Math.sin(th)*Math.cos(ph),y+r*Math.cos(th),z+r*Math.sin(th)*Math.sin(ph)];let A=p(a,f),B=p(b,f),D=p(a,g),E=p(b,g);let n=norm(sub(A,[x,y,z]));this.tri(A,B,E,n,C);this.tri(A,E,D,n,C)}}}
 ring(x,y,z,major,minor,color,segments=18){for(let i=0;i<segments;i++){let a=i*2*Math.PI/segments,b=(i+1)*2*Math.PI/segments;let A=[x+major*Math.cos(a),y,z+major*Math.sin(a)];let B=[x+major*Math.cos(b),y,z+major*Math.sin(b)];this.tube(A,B,minor,color,6)}}
 pinPair(n=2,spread=.75,depth=0,color='#a8cce0'){for(let i=0;i<n;i++){let x=n===1?0:(i-(n-1)/2)*spread;this.tube([x,.18,depth],[x,.7,depth],.055,color,8)}}
 model(part,selected){let id=part.type,m=window.findPart(id),typ=m?m.model:'resistor';let accent=selected?'#65e9fb':'#3dcaec';let gold='#d3a45e',silver='#a4b9cc',dark='#101a28',black='#171f2d',copper='#d88940';
 switch(typ){
 case 'fuse': {
   this.tube([-1,.46,0],[-.61,.46,0],.065,silver);this.tube([.61,.46,0],[1,.46,0],.065,silver);
   this.tube([-.57,.46,0],[.57,.46,0],.18,'#b6dce6',14);this.tube([-.59,.46,0],[-.4,.46,0],.195,'#e7e7df');this.tube([.4,.46,0],[.59,.46,0],.195,'#e7e7df');
   this.tube([-.41,.46,.03],[.41,.46,.03],.018,'#c68442');break;}
 case 'jumper':{
   this.tube([-.85,.38,-.33],[-.68,.44,-.1],.07,'#182c45');this.tube([-.68,.44,-.1],[.68,.65,.17],.07,'#e55b61');this.tube([.68,.65,.17],[.85,.38,.32],.07,'#e55b61');
   for(let x of [-.92,.92])this.box(x,.39,x>0?.32:-.33,.21,.27,.19,'#161e28');
   this.tube([-.92,.22,-.33],[-.92,.07,-.33],.055,gold);this.tube([.92,.22,.32],[.92,.07,.32],.055,gold);break;}
 case 'dcjack':{
   this.box(0,.48,0,1.35,.84,1.12,'#171e2b');this.cyl(0,.51,.6,.42,.17,'#667584');
   this.cyl(0,.52,.71,.28,.19,'#10131b');this.cyl(0,.53,.84,.105,.2,'#bccbd7');this.pinPair(3,.35,-.33);break;}
 case 'bridge':{
   this.box(0,.52,0,1.45,.55,1.34,'#18202c');this.box(0,.83,0,1.37,.05,1.25,'#263240');
   for(let x of [-.47,.47])for(let z of [-.47,.47])this.box(x,.18,z,.12,.49,.14,'#aeb8c8');this.cyl(-.55,.87,-.53,.07,.03,'#41b2d5');break;}
 case 'ledblue': {
   this.cyl(0,.68,0,.36,.48,part.on?'#258eff':'#163c75');this.sphere(0,.94,0,.36,part.on?'#60bbff':'#24508a',10,16);this.cyl(0,.43,0,.43,.08,'#a8bfd3');this.pinPair(2,.2,0);break;}
 case 'dipswitch':{
   this.box(0,.40,0,1.65,.5,.83,'#1861a3');for(let x of [-.54,-.18,.18,.54])this.box(x,.71,0,.20,.11,.31,'#e1e8ed');
   for(let x of [-.55,-.18,.18,.55])for(let z of [-.45,.45])this.box(x,.16,z,.12,.32,.12,silver);break;}
 case 'servo':{
   this.box(0,.6,0,1.5,.95,1.15,'#245999');this.box(0,1.12,0,1.24,.13,.93,'#94adce');
   this.cyl(.33,1.27,0,.36,.24,'#b7cad3');this.box(.33,1.44,0,1.2,.1,.22,'#e1e9eb');
   this.tube([-.7,.45,-.65],[-1,.45,-.88],.045,'#d95368');this.tube([-.7,.35,-.65],[-1,.35,-.88],.045,'#2b332f');break;}
 case 'ultrasonic':{
   this.box(0,.25,0,2.25,.17,1.2,'#1261a3');for(let x of [-.65,.65]){this.cyl(x,.54,0,.47,.44,'#bccbd0');this.cyl(x,.79,0,.36,.025,'#243c49');this.cyl(x,.81,0,.28,.02,'#334a5d')}
   for(let x of [-.75,-.25,.25,.75])this.box(x,.12,.53,.13,.22,.13,gold);break;}
 case 'panelmeter':{
   this.box(0,.60,0,2.05,.86,1.18,'#161b2a');this.box(0,1.05,0,1.66,.08,.86,'#182b37');
   for(let x of [-.53,0,.53])this.box(x,1.10,0,.38,.035,.22,'#fd4c55');this.pinPair(2,.65,-.58);break;}
 case 'multimeter':{
   this.box(0,.43,0,1.44,.44,2.15,'#e19e2d');this.box(0,.68,-.40,1.04,.06,.86,'#9daeb0');
   this.box(0,.70,-.40,.85,.03,.48,'#394b4d');this.cyl(0,.73,.38,.43,.1,'#263441');this.cyl(0,.79,.38,.2,.07,'#3b485a');
   for(let x of [-.42,.42])this.cyl(x,.70,.85,.08,.03,x<0?'#e54d59':'#222e3b');break;}
 case 'oscilloscope':{
   this.box(0,.65,0,2.5,1.12,1.45,'#b3c2d3');this.box(0,.7,.78,2.23,.89,.12,'#28394a');
   this.box(-.37,.76,.86,1.25,.60,.04,'#0a223e');for(let k=0;k<7;k++)this.box(-.90+k*.16,.77,.90,.025,.035,.025,k%2?'#42ddef':'#86c7e5');
   for(let x of [.60,.92])for(let y of [.45,.8])this.cyl(x,y,.88,.13,.12,'#b8c4d0');
   for(let x of [.55,.9])this.cyl(x,.28,.89,.095,.07,x<.8?'#2ca4da':'#e6a540');break;}
 case 'pinheader':case 'femaleheader':{
   this.box(0,.29,0,2.55,.34,.38,'#1c2635');for(let i=0;i<8;i++){let x=(i-3.5)*.29;
   if(typ==='femaleheader'){this.box(x,.51,0,.23,.23,.24,'#253241');this.box(x,.64,0,.11,.025,.11,'#0a1624')}
   else this.box(x,.68,0,.13,.85,.13,'#d6b266');}break;}
 case 'fan':{
   this.box(0,.48,0,1.75,.18,1.75,'#252d3d');this.ring(0,.59,0,.64,.08,'#455063');
   this.cyl(0,.64,0,.19,.14,'#0d1828');for(let a=0;a<5;a++){let t=a*2*Math.PI/5;this.box(.38*Math.cos(t),.65,.38*Math.sin(t),.58,.07,.23,'#526779');}break;}
 case 'searchcoil': {if(part.winding==='ferrite'){this.tube([-.85,.48,0],[.85,.48,0],.18,'#343c43');for(let i=0;i<24;i++)this.tube([-.68+i*.055,.48,0],[-.65+i*.055,.48,0],.24,'#c4813c',14);this.tube([-1.0,.35,0],[-.76,.48,0],.045,silver);this.tube([.76,.48,0],[1,.35,0],.045,silver);break}let r=part.radius||5; r=r*.34;this.ring(0,.35,0,r,.14,'#343a45',40);for(let i=0;i<5;i++)this.ring(0,.32+i*.052,0,r,.045,'#e1a15c',40);this.tube([-r,.35,0],[-r-.28,.2,0],.06,silver);this.tube([r,.35,0],[r+.28,.2,0],.06,silver);break;}
 case 'target': {let r=part.diameter*.17;let col=part.material==='copper'?'#d38a51':part.material==='gold'?'#dbb447':part.material==='plastic'?'#4287af':'#b6c3c9';let tilt=(part.tilt||0)*Math.PI/180;let a=[0,-Math.cos(tilt)*.085,-Math.sin(tilt)*.085],b=[0,Math.cos(tilt)*.085,Math.sin(tilt)*.085];this.tube(a,b,r,col,48);break;}
 case 'detectormodule':this.box(0,.25,0,2.2,.24,1.45,'#187765');this.box(0,.52,0,.9,.32,.7,'#252e3c');for(let x of [-.7,0,.7])this.cyl(x,.43,.65,.08,.14,gold);for(let x of [-.7,.7])this.cyl(x,.43,-.65,.08,.14,gold);break;
 case 'resistor':this.tube([-1,.42,0],[-.51,.42,0],.065,silver);this.tube([.51,.42,0],[1,.42,0],.065,silver);this.tube([-.58,.42,0],[.58,.42,0],.26,'#dab985');for(let [x,color] of [[-.38,'#8f493a'],[-.17,'#28272b'],[.07,'#a0482a'],[.34,'#c7a047']])this.tube([x-.05,.42,0],[x+.05,.42,0],.277,color,12);break;
 case 'power':this.box(0,.51,0,1.65,.98,1.33,'#cedbe5');this.box(0,.62,.68,1.3,.44,.08,'#10243a');this.box(-.2,.64,.73,.53,.2,.04,'#28d8a4');this.cyl(.57,.2,.69,.13,.1,'#bd3e4c');this.cyl(-.55,.2,.69,.13,.1,'#254f6d');this.box(0,.97,0,1.4,.08,1.16,'#e6f1f7');break;
 case 'ceramic':this.cyl(0,.57,0,.42,.28,'#d3843e');if(part.on){this.ring(0,1.02,0,.83,.045,'#6ee7d4',32);this.ring(0,1.20,0,1.02,.035,'#6ee7d4',32)}this.pinPair(2,.48,0);break;
 case 'film':this.box(0,.62,0,1.12,.85,.52,'#d7a34a');this.pinPair(2,.72,0);break;
 case 'electrolytic':this.cyl(0,.89,0,.4,1.37,'#163e86');this.cyl(0,1.59,0,.38,.055,'#c8d5db');this.box(.34,.89,0,.035,1.2,.42,'#9fb6d8');this.pinPair(2,.42,.05);break;
 case 'film':this.box(0,.65,0,1.03,.71,.6,'#e9a734');this.box(0,1.01,0,.96,.04,.56,'#e4c675');this.pinPair(2,.52,0);break;
 case 'inductor':if(part.winding==='ferrite'){this.tube([-.66,.48,0],[.66,.48,0],.18,'#343c43');for(let i=0;i<10;i++)this.tube([-.47+i*.10,.48,0],[-.42+i*.10,.48,0],.23,'#d7a162',14);this.tube([-1,.35,0],[-.55,.48,0],.045,silver);this.tube([.55,.48,0],[1,.35,0],.045,silver);break}this.ring(0,.42,0,.49,.22,'#856b44');for(let i=0;i<16;i++){let t=i*Math.PI*2/16;let x=.48*Math.cos(t),z=.48*Math.sin(t);this.tube([x,.25,z],[x,.62,z],.065,'#e89a49',7)}this.pinPair(2,1.0,0);break;
 case 'coil':this.tube([-.54,.5,0],[.54,.5,0],.2,'#4b5c6a');for(let i=0;i<10;i++)this.tube([-.48+i*.1,.5,0],[-.43+i*.1,.5,0],.25,'#c77b34');this.tube([-1,.5,0],[-.54,.5,0],.045,silver);this.tube([.54,.5,0],[1,.5,0],.045,silver);break;
 case 'diode':{
   const sh=part.packageProfile?.shape;
   if(sh==='do35'||sh==='do41'){
     const body=sh==='do41'?'#3a3b3d':'#9a6b55';
     this.tube([-1,.42,0],[-.47,.42,0],.055,silver);
     this.tube([.47,.42,0],[1,.42,0],.055,silver);
     this.tube([-.49,.42,0],[.49,.42,0],sh==='do41'?.26:.19,body,16);
     this.tube([.26,.42,0],[.34,.42,0],sh==='do41'?.27:.20,'#d7dce0',12);
   }else{
     this.tube([-1,.4,0],[1,.4,0],.055,silver);
     this.tube([-.45,.4,0],[.45,.4,0],.22,'#46586e');
     this.tube([.23,.4,0],[.32,.4,0],.23,id==='zener'?'#d2aa4e':'#d1d7e0');
   }break;
 }
 case 'led':case 'ledgreen':case 'rgbled': {let color=typ==='led'?(part.on?'#ff3248':'#681e2d'):typ==='ledgreen'?(part.on?'#31e7a0':'#174e3a'):(part.on?'#ad78ff':'#493760');this.cyl(0,.68,0,.36,.48,color);this.sphere(0,.94,0,.36,color,9,14);this.cyl(0,.43,0,.43,.08,'#c5a4a5');if(part.on){this.ring(0,1.02,0,.47,.045,'#ffb0a4',28);this.ring(0,1.02,0,.60,.025,'#ff7370',28)}this.pinPair(typ==='rgbled'?4:2,.18,0);break;}
 case 'bjt':{
   if(part.packageProfile?.shape==='to92'){
     this.cyl(0,.82,0,.43,.78,'#202b36',18);
     this.box(0,.82,.34,.80,.78,.12,'#17232e');
     for(let x of [-.31,0,.31])this.tube([x,.44,0],[x,.06,0],.035,silver,8);
     this.box(-.20,.84,.405,.06,.40,.018,'#263746');
   }else{
     this.cyl(0,.8,0,.44,.63,'#1c2735');this.box(0,.8,.38,.77,.63,.14,'#202a38');this.pinPair(3,.31,0);
   }break;
 }
 case 'mosfet':{
   if(part.packageProfile?.shape==='to220'){
     this.box(0,.70,0,1.12,.92,.30,'#202a32');
     this.box(0,1.34,0,1.10,.42,.16,'#aab5bc');
     this.cyl(0,1.36,.10,.17,.025,'#273746');
     for(let x of [-.32,0,.32])this.tube([x,.25,0],[x,.02,0],.045,silver,8);
   }else{
     this.box(0,.82,0,1.12,1.05,.3,'#27303a');this.box(0,1.42,0,1.09,.35,.15,'#bec9d1');this.cyl(0,1.47,.1,.15,.03,'#33495c');this.pinPair(3,.32,0);
   }break;
 }
 case 'regulator':{
   this.box(0,.70,0,1.12,.92,.30,'#202a32');
   this.box(0,1.34,0,1.10,.42,.16,'#aab5bc');
   this.cyl(0,1.36,.10,.17,.025,'#273746');
   for(let x of [-.32,0,.32])this.tube([x,.25,0],[x,.02,0],.045,silver,8);
   break;
 }
 case 'ic8':case 'ic16':{let n=part.type==='microcontroller'?14:typ==='ic8'?4:8,w=n*.30+.25;this.box(0,.58,0,w,.48,1.07,'#1b2733');this.box(0,.84,0,w-.14,.04,.95,'#2c3641');for(let i=0;i<n;i++){let x=(i-(n-1)/2)*.3;for(let z of [-.61,.61])this.box(x,.33,z,.16,.19,.29,silver)}this.cyl(-w/2+.18,.88,-.35,.06,.03,'#bec4ca');break;}
 case 'qfp':this.box(0,.49,0,1.5,.32,1.5,'#202936');for(let i=0;i<8;i++){let v=(i-3.5)*.18;this.box(v,.26,-.86,.10,.09,.3,silver);this.box(v,.26,.86,.10,.09,.3,silver);this.box(-.86,.26,v,.3,.09,.10,silver);this.box(.86,.26,v,.3,.09,.10,silver)}this.cyl(-.48,.68,-.49,.06,.02,'#e7ecf5');break;
 case 'pot':this.box(0,.43,0,1.1,.52,1.0,'#2762a6');this.cyl(0,.97,0,.34,.62,'#a6adb5');this.cyl(0,1.31,0,.47,.1,'#303a44');this.pinPair(3,.28,.16);break;
 case 'trimpot':this.box(0,.44,0,1.17,.5,1.1,'#276eb4');this.cyl(0,.75,0,.27,.12,'#c7cfda');this.box(0,.83,0,.39,.03,.08,'#526679');this.pinPair(3,.28,.22);break;
 case 'switch':this.box(0,.37,0,1.22,.35,.8,'#293849');this.cyl(0,.6,0,.28,.16,'#bdcdd6');this.tube([0,.63,0],[.28,1.37,0],.1,'#ccd9e0');this.pinPair(2,.6,0);break;
 case 'button':this.box(0,.33,0,.92,.45,.92,'#283a4c');this.cyl(0,.67,0,.32,.16,'#e44c5a');for(let x of [-.4,.4])for(let z of [-.4,.4])this.box(x,.12,z,.1,.3,.1,silver);break;
 case 'relay':this.box(0,.64,0,1.75,.91,1.2,'#205c8a');this.box(0,1.14,0,1.62,.08,1.1,'#3b86b0');for(let x of [-.59,0,.59])for(let z of [-.37,.37])this.box(x,.13,z,.12,.36,.12,silver);break;
 case 'breadboard':this.box(0,.17,0,4.3,.28,2.4,'#e1e6e6');this.box(0,.33,0,4.13,.05,.12,'#b9bfc8');for(let x=-1.91;x<2;x+=.19)for(let z=-.91;z<1;z+=.23)this.cyl(x,.33,z,.038,.028,'#6c7787',6);this.box(0,.34,1.08,4.01,.035,.035,'#ed5657');this.box(0,.34,-1.08,4.01,.035,.035,'#3977cd');break;
 case 'pcb':this.box(0,.22,0,3.2,.18,2.0,'#167452');for(let i=0;i<5;i++){this.box(-1.15+i*.55,.34,.15,.11,.018,1.05,'#d1ab5b');this.cyl(-1.2+i*.55,.33,-.64,.1,.02,'#e4ba69')}for(let x of [-1.42,1.42])for(let z of [-.75,.75])this.cyl(x,.33,z,.1,.02,'#d7ded4');break;
 case 'devboard':this.box(0,.22,0,3.2,.15,1.58,'#2365ae');this.box(0,.44,0,1.1,.29,.75,'#253b44');this.box(1.25,.45,0,.45,.3,.6,'#d2e0e7');for(let i=0;i<12;i++)for(let z of [-.58,.58])this.cyl(-1.27+i*.22,.33,z,.045,.05,'#d5ae6d',7);break;
 case 'buzzer':this.cyl(0,.48,0,.64,.7,'#202b37');this.cyl(0,.85,0,.35,.045,'#090e18');this.cyl(0,.86,0,.14,.06,'#151e2c');if(part.on){this.ring(0,1.02,0,.83,.045,'#6ee7d4',32);this.ring(0,1.20,0,1.02,.035,'#6ee7d4',32)}this.pinPair(2,.48,0);break;
 case 'speaker':this.box(0,.57,0,1.55,.96,1.05,'#1e2835');this.cyl(0,1.08,0,.64,.1,'#364b62');this.cyl(0,1.15,0,.43,.13,'#161f2d');this.cyl(0,1.23,0,.14,.11,'#34475c');break;
 case 'mic':this.cyl(0,.58,0,.48,.74,'#c8d3d8');this.cyl(0,.98,0,.45,.045,'#555c62');for(let x of [-.22,0,.22])for(let z of [-.21,0,.21])this.cyl(x,1,z,.042,.021,'#192936',7);this.pinPair(2,.36,0);break;
 case 'display7':this.box(0,.5,0,1.14,.45,1.7,'#222734');for(let i=0;i<7;i++){let x= [0,0,0,-.28,.28,-.28,.28][i],z=[-.54,0,.54,-.26,-.26,.26,.26][i];let vert=i>=3;this.box(x,.76,z,vert?.13:.65,.04,vert?.47:.12,'#f24d54')}break;
 case 'lcd':this.box(0,.25,0,2.9,.18,1.45,'#1d6d9d');this.box(0,.39,0,2.48,.12,1.1,'#1a5b66');this.box(0,.46,0,2.28,.03,.94,'#65baad');for(let i=0;i<7;i++)this.box(-.9+i*.29,.48,.15,.13,.02,.27,'#2a857f');for(let i=0;i<12;i++)this.cyl(-1.24+i*.22,.36,-.59,.04,.05,'#dfbf7a');break;
 case 'ldr':this.cyl(0,.5,0,.49,.23,'#c9ae70');for(let i=0;i<6;i++){let z=-.29+i*.11;this.box((i%2?.11:-.11),.64,z,.45,.021,.031,'#935b37')}this.pinPair(2,.52,0);break;
 case 'sensor':this.box(0,.21,0,1.7,.13,1.14,'#17677a');this.cyl(0,.48,0,.45,.34,'#e4cdb6');this.cyl(0,.67,0,.17,.04,'#7b8d96');for(let i=0;i<3;i++)this.box(-.45+i*.45,.13,.45,.12,.2,.12,'#d3b87f');break;
 case 'transformer':this.box(0,.47,0,1.85,.65,1.38,'#39454a');for(let x of [-.42,.42]){this.cyl(x,.83,0,.39,.33,'#85562f');for(let z of [-.24,-.11,.03,.16])this.box(x,.9,z,.58,.05,.06,'#db974a')}this.box(0,1.15,0,1.65,.12,1.34,'#47515d');break;
 case 'crystal':this.box(0,.52,0,.93,.67,.44,'#b6c2ca');this.cyl(0,.88,0,.17,.02,'#e1e5e7');this.pinPair(2,.47,0);break;
 case 'terminal':this.box(0,.49,0,1.6,.72,1.07,'#258454');for(let x of [-.4,.4]){this.cyl(x,.87,0,.25,.08,'#a9b7c1');this.box(x,.92,0,.34,.025,.07,'#4b5865');this.box(x,.44,.56,.34,.25,.11,'#1d4037')}break;
 case 'usb':this.box(0,.41,0,1.15,.59,1.14,'#9faeb8');this.box(0,.45,.58,.89,.34,.05,'#22313b');this.box(0,.38,.61,.65,.07,.05,'#101f31');break;
 case 'battery':this.tube([-1,.42,0],[1,.42,0],.33,'#c99a27');this.tube([.96,.42,0],[1.09,.42,0],.16,'#dedcdb');this.tube([-.99,.42,0],[-.88,.42,0],.345,'#263a52');break;
 default:this.box(0,.5,0,1,1,1,'#4077a5');
 }
 if(selected){this.ring(0,.035,0,1.18,.035,accent,30);for(let p of [-1,1])this.box(p*1.17,.09,0,.08,.15,.08,'#59dfff')}
 }
}
const vertexShader=`attribute vec3 aPos;attribute vec3 aNormal;attribute vec3 aColor;uniform mat4 uMvp;uniform vec3 uCamera;varying vec3 vColor;varying float vFog;void main(){vec3 L=normalize(vec3(-0.55,1.0,0.65));float lit=0.36+0.64*max(0.0,dot(normalize(aNormal),L));vColor=aColor*lit+0.065*aColor;vFog=clamp(length(aPos-uCamera)/70.0,0.0,0.48);gl_Position=uMvp*vec4(aPos,1.0);}`;
const fragmentShader=`precision mediump float;varying vec3 vColor;varying float vFog;void main(){gl_FragColor=vec4(mix(vColor,vec3(0.035,0.092,0.16),vFog),1.0);}`;
function compile(gl,type,source){let s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));return s}
class BehzadRenderer{
 constructor(canvas){this.canvas=canvas;this.gl=canvas.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});this.software=this.gl?null:canvas.getContext('2d');if(!this.gl&&!this.software)throw Error('3D display unavailable');if(this.gl){let gl=this.gl;let program=gl.createProgram();gl.attachShader(program,compile(gl,gl.VERTEX_SHADER,vertexShader));gl.attachShader(program,compile(gl,gl.FRAGMENT_SHADER,fragmentShader));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));this.program=program;this.buffer=gl.createBuffer();this.attributes={pos:gl.getAttribLocation(program,'aPos'),normal:gl.getAttribLocation(program,'aNormal'),color:gl.getAttribLocation(program,'aColor')};this.uMvp=gl.getUniformLocation(program,'uMvp');this.uCamera=gl.getUniformLocation(program,'uCamera');}this.yaw=-.40;this.pitch=.83;this.distance=21.0;this.target=[0,0,0];this.grid=true;this.parts=[];this.wires=[];this.selectedId=null;this.draftId=null;this.resize();window.addEventListener('resize',()=>this.resize());this.redraw()}
 resize(){let r=this.canvas.getBoundingClientRect(),d=Math.min(window.devicePixelRatio||1,2);this.canvas.width=Math.max(1,Math.round(r.width*d));this.canvas.height=Math.max(1,Math.round(r.height*d));this.redraw()}
 camera(){let yaw=this.yaw,p=this.pitch,dist=this.distance;let eye=[this.target[0]+dist*Math.cos(p)*Math.sin(yaw),this.target[1]+dist*Math.sin(p),this.target[2]+dist*Math.cos(p)*Math.cos(yaw)];let forward=norm(sub(this.target,eye)),right=norm(cross(forward,[0,1,0])),up=norm(cross(right,forward));let view=new Float32Array([right[0],up[0],-forward[0],0,right[1],up[1],-forward[1],0,right[2],up[2],-forward[2],0,-dot(right,eye),-dot(up,eye),dot(forward,eye),1]);let f=1/Math.tan(Math.PI*47/360),aspect=this.canvas.width/Math.max(this.canvas.height,1),near=.1,far=135;let proj=new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0]);return {eye,forward,right,up,mvp:mul(proj,view)}}
 project(p){let cam=this.camera(),M=cam.mvp,x=p[0],y=p[1],z=p[2];let W=M[3]*x+M[7]*y+M[11]*z+M[15];if(W<=0)return null;let X=(M[0]*x+M[4]*y+M[8]*z+M[12])/W,Y=(M[1]*x+M[5]*y+M[9]*z+M[13])/W;let r=this.canvas.getBoundingClientRect();return {x:(X+1)*r.width/2,y:(1-Y)*r.height/2,visible:Math.abs(X)<1.3&&Math.abs(Y)<1.3}}
 groundPoint(px,py){let r=this.canvas.getBoundingClientRect(),a=r.width/Math.max(r.height,1),nx=2*px/r.width-1,ny=1-2*py/r.height,cam=this.camera(),t=Math.tan(Math.PI*47/360),dir=norm(cam.forward.map((v,i)=>v+nx*a*t*cam.right[i]+ny*t*cam.up[i]));if(Math.abs(dir[1])<1e-4)return null;let k=-cam.eye[1]/dir[1];return [clamp(cam.eye[0]+k*dir[0],-7.6,7.6),0,clamp(cam.eye[2]+k*dir[2],-4.6,4.6)]}
 orbit(dx,dy){this.yaw-=dx*.008;this.pitch=clamp(this.pitch+dy*.008,.22,1.43);this.redraw()}
 pan(dx,dy){let cam=this.camera(),k=this.distance*.0016;this.target[0]+=(-dx*cam.right[0]+dy*cam.up[0])*k;this.target[2]+=(-dx*cam.right[2]+dy*cam.up[2])*k;this.target[1]=clamp(this.target[1]+dy*cam.up[1]*k,-2,3);this.redraw()}
 zoom(delta){this.distance=clamp(this.distance*Math.exp(delta*.0012),8,47);this.redraw()}
 resetView(){this.yaw=-.40;this.pitch=.83;this.distance=21.0;this.target=[0,0,0];this.redraw()}
 setScene(parts,wires,selected,draft,grid){this.parts=parts||[];this.wires=wires||[];this.selectedId=selected;this.draftId=draft;this.grid=grid;this.redraw()}
 hitTest(x,y){let best=null,dist=38;for(let p of this.parts){let v=this.project([p.x,.6,p.z]);if(v){let d=Math.hypot(x-v.x,y-v.y);if(d<dist){dist=d;best=p}}}return best}
 getPinPos(p,idx){let a=(p.angle||0)*Math.PI/180,c=Math.cos(a),s=Math.sin(a),x=idx===0?-.84:.84,z=0,y=.35,m=window.findPart(p.type),n=m?.pins?.length||2;
 if(p.type==='detector'){[x,z]=[[-.7,-.65],[.7,-.65],[-.7,.65],[0,.65],[.7,.65]][idx]||[0,0];y=.43}
 else if(p.type==='coil'){x=(idx===0?-1:1)*(p.winding==='ferrite'?1:(p.radius||5)*.34+.28);if(p.winding==='ferrite')x=idx===0?-1:1}
 else{const pkg=window.findPackage?.(p.type,p.package_id);const map=pkg?.physical_to_logical,pads=pkg?.pads;const physical=Array.isArray(map)?map.indexOf(idx):-1;if(pads&&physical>=0&&pads[physical]){x=pads[physical][0]*.25;z=pads[physical][1]*.25;y=.18}else if(n>2){let h=Math.ceil(n/2);if(['npn','pnp','mosfet','pot'].includes(m?.symbol)){x=(idx-1)*.31;z=0;y=.18}else{let side=idx<h?-1:1,k=idx<h?idx:idx-h,cnt=idx<h?h:n-h;x=(k-(cnt-1)/2)*Math.min(.30,1.5/Math.max(1,cnt-1));z=side*.66;y=.18}}else if(p.type==='led'||p.type==='capacitor'||p.type==='buzzer')x=idx===0?-.24:.24}
 return [p.x+x*c+z*s,y,p.z-x*s+z*c]}

 redraw(){if(!this.canvas.width)return;let gl=this.gl,g=new Mesh();g.box(0,-.48,0,17.5,.42,11,'#0b1c33');let base0=g.vertices.length;g.box(0,-.21,0,17.1,.13,10.65,'#183955');let base1=g.vertices.length;g.box(0,-.14,0,16.5,.03,10.25,'#11283c');let base2=g.vertices.length;g.box(0,-.38,5.36,17.5,.2,.09,'#189fb9');g.box(-8.77,-.38,0,.09,.2,11,'#118aa5');
 for(let x of [-8,8])for(let z of [-4.6,4.6])g.cyl(x,-.78,z,.29,.22,'#1d3649');
 if(this.grid){for(let x=-8;x<=8;x+=.5)g.box(x,-.111,0,x%2===0?.016:.008,.015,10.0,x%2===0?'#376178':'#274657');for(let z=-5;z<=5;z+=.5)g.box(0,-.11,z,16.0,.015,z%2===0?.016:.008,z%2===0?'#376178':'#274657');for(let x=-8;x<=8;x+=2)for(let z=-4;z<=4;z+=2)g.cyl(x,-.08,z,.05,.012,'#3b6079',6)}
 const baseVertexEnd=g.vertices.length;for(let p of this.parts){g.setOrigin(p);g.model(p,p.id===this.selectedId||p.id===this.draftId)}g.setOrigin({x:0,z:0,angle:0});
 for(let w of this.wires){let a=this.parts.find(p=>p.id===w.a),b=this.parts.find(p=>p.id===w.b);if(!a||!b)continue;let p0=this.getPinPos(a,w.pa),p1=this.getPinPos(b,w.pb),h=.5+Math.min(1.3,Math.hypot(p0[0]-p1[0],p0[2]-p1[2])*.18),col=w.color||'#33b8d9';let midA=[p0[0],p0[1]+h,p0[2]],midB=[p1[0],p1[1]+h,p1[2]];for(let [u,v] of [[p0,midA],[midA,midB],[midB,p1]])g.tube(u,v,.038,col,7);g.sphere(...p0,.10,'#d7e9ef',6,9);g.sphere(...p1,.10,'#d7e9ef',6,9)}
 let data=new Float32Array(g.vertices);if(!gl){this.drawSoftware(data,[base0,base1,base2,baseVertexEnd]);this.vertexCount=data.length/9;return;}gl.viewport(0,0,this.canvas.width,this.canvas.height);gl.clearColor(.035,.081,.145,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.disable(gl.CULL_FACE);gl.useProgram(this.program);gl.bindBuffer(gl.ARRAY_BUFFER,this.buffer);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);for(let [key,off] of [['pos',0],['normal',3],['color',6]]){let loc=this.attributes[key];gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,3,gl.FLOAT,false,36,off*4)}let cam=this.camera();gl.uniformMatrix4fv(this.uMvp,false,cam.mvp);gl.uniform3fv(this.uCamera,cam.eye);gl.drawArrays(gl.TRIANGLES,0,data.length/9);this.vertexCount=data.length/9}
 drawSoftware(data,bounds){let ctx=this.software,cv=this.canvas,W=cv.width,H=cv.height,cam=this.camera(),M=cam.mvp;ctx.fillStyle='#091a2b';ctx.fillRect(0,0,W,H);let grad=ctx.createRadialGradient(W*.52,H*.4,10,W*.52,H*.5,W*.8);grad.addColorStop(0,'#193b52');grad.addColorStop(1,'#071322');ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);let faces=[];function projection(i){let x=data[i],y=data[i+1],z=data[i+2],w=M[3]*x+M[7]*y+M[11]*z+M[15];if(w<=.01)return null;return [(1+(M[0]*x+M[4]*y+M[8]*z+M[12])/w)*W/2,(1-(M[1]*x+M[5]*y+M[9]*z+M[13])/w)*H/2,w]};for(let i=0;i<data.length;i+=27){let a=projection(i),b=projection(i+9),c=projection(i+18);if(!a||!b||!c)continue;let nx=data[i+3],ny=data[i+4],nz=data[i+5],light=Math.max(0,nx*(-.42)+ny*.79+nz*.53)*.64+.40,dist=1-Math.min(.36,a[2]/110);let R=Math.round(data[i+6]*light*dist*255),G=Math.round(data[i+7]*light*dist*255),B=Math.round(data[i+8]*light*dist*255);faces.push({a,b,c,layer:i<bounds[0]?0:i<bounds[1]?1:i<bounds[2]?2:i<bounds[3]?3:4,depth:(a[2]+b[2]+c[2])/3,color:'rgb('+R+','+G+','+B+')'})}faces.sort((a,b)=>a.layer-b.layer||b.depth-a.depth);for(let f of faces){ctx.beginPath();ctx.moveTo(f.a[0],f.a[1]);ctx.lineTo(f.b[0],f.b[1]);ctx.lineTo(f.c[0],f.c[1]);ctx.closePath();ctx.fillStyle=f.color;ctx.fill()} }
}
window.BehzadRenderer=BehzadRenderer;
})();
