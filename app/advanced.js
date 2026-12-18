(() => {
'use strict';
const $ = id => document.getElementById(id);
const fmt = (v,n=3) => Number.isFinite(v) ? Number(v).toFixed(n) : '—';
let piResult=null, vlfResult=null, boardDrag=null, boardReady=false, refStudyResult=null;
const app=()=>window.BehzadApp;
async function post(path,data){
  const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const j=await r.json(); if(!r.ok) throw new Error(j.error||'خطای سرور'); return j;
}
function download(name,data,type){
  const a=document.createElement('a'),u=URL.createObjectURL(new Blob([data],{type}));
  a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1200);
}
function value(id){return Number($(id).value)}
function materials(){
  const cfg=app().getConfig();
  for(const id of ['piMaterial','vlfMaterial']){
    const el=$(id);el.replaceChildren();
    for(const [k,v] of Object.entries(cfg.materials)){const o=document.createElement('option');o.value=k;o.textContent=v;el.append(o)}
    el.value='copper';
  }
}
function tab(name){
  for(const b of document.querySelectorAll('[data-adv-tab]')) b.classList.toggle('active',b.dataset.advTab===name);
  for(const [k,id] of [['pi','piPane'],['vlf','vlfPane'],['coilPhysics','coilPhysicsPane'],['vlfMulti','vlfMultiPane'],['piAdvanced','piAdvancedPane'],['referenceDetector','referenceDetectorPane'],['pcb','pcbPane'],['assembly','assemblyPane'],['engineering','engineeringPane'],['advice','advicePane'],['spice','spicePane']]) $(id).hidden=k!==name;
}
function chart(canvasId,x,series,xLabel,yLabel){
  const c=$(canvasId),ctx=c.getContext('2d'),W=c.width,H=c.height;
  ctx.clearRect(0,0,W,H);ctx.fillStyle='#081522';ctx.fillRect(0,0,W,H);
  if(!x?.length||!series?.length)return;
  const all=series.flatMap(s=>s.values).filter(Number.isFinite);
  let lo=Math.min(...all),hi=Math.max(...all);if(hi-lo<1e-9){lo-=1;hi+=1}
  const left=65,right=W-18,top=22,bottom=H-38;
  ctx.font='12px Tahoma';ctx.direction='ltr';ctx.textAlign='right';ctx.fillStyle='#9fb5c8';ctx.strokeStyle='#29465a';
  for(let i=0;i<5;i++){const y=top+(bottom-top)*i/4,v=hi-(hi-lo)*i/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.fillText(v.toFixed(2),left-7,y+4)}
  for(let i=0;i<6;i++){const xx=left+(right-left)*i/5;ctx.beginPath();ctx.moveTo(xx,top);ctx.lineTo(xx,bottom);ctx.stroke();ctx.textAlign='center';ctx.fillText((x[0]+(x[x.length-1]-x[0])*i/5).toFixed(2),xx,H-16)}
  const colors=['#62dfc4','#f2bf70','#84b8ff','#e78aa4'];
  series.forEach((s,j)=>{ctx.beginPath();ctx.strokeStyle=colors[j%colors.length];ctx.lineWidth=2;for(let i=0;i<s.values.length;i++){const xx=left+(right-left)*i/Math.max(1,s.values.length-1),yy=top+(hi-s.values[i])/(hi-lo)*(bottom-top);if(i===0)ctx.moveTo(xx,yy);else ctx.lineTo(xx,yy)}ctx.stroke();ctx.fillStyle=colors[j%colors.length];ctx.textAlign='left';ctx.fillText(s.label, left+j*170, 13)});
  ctx.fillStyle='#9fb5c8';ctx.textAlign='right';ctx.fillText(yLabel,W-8,H-3);ctx.textAlign='left';ctx.fillText(xLabel,8,H-3);
}
async function runPI(){
  const p={voltage_V:value('piVoltage'),coil_L_uH:value('piCoilL'),coil_R_ohm:value('piCoilR'),coil_radius_cm:value('piRadius'),
    pulse_width_us:value('piWidth'),decay_us:value('piDecay'),step_us:value('piStep'),threshold_mV:value('piThreshold'),
    material:$('piMaterial').value,diameter_cm:value('piDiameter'),distance_cm:value('piDistance'),thickness_mm:value('piThickness'),tilt_deg:value('piTilt')};
  $('piRun').disabled=true;$('piResult').textContent='در حال حل مدل دو حلقه R-L کوپل‌شده...';
  try{
    piResult=await post('/api/pi',p);
    chart('piChart',piResult.time_us,[{label:'پاسخ القایی هدف (mV)',values:piResult.sense_mV}], 'زمان (µs)','mV');
    $('piResult').textContent=`${piResult.detected?'هشدار تشخیص در مدل فعال شد':'هدف از آستانه مدل عبور نکرد'}\nقله پاسخ القایی: ${fmt(piResult.peak_signal_mV,2)} mV | آستانه: ${fmt(piResult.threshold_mV,2)} mV\nجریان پیک کویل: ${fmt(piResult.coil_peak_A,3)} A | جریان پیک حلقه هدف: ${fmt(piResult.target_peak_A,3)} A\nضریب تزویج k: ${fmt(piResult.coupling_k,4)} | R هدف: ${fmt(piResult.target_R_ohm,6)} Ω\n${piResult.explanation}\nمحدودیت: ${piResult.limitations}\n${piResult.warnings.join('\n')}`;
  }catch(e){$('piResult').textContent='خطا: '+e.message}
  finally{$('piRun').disabled=false}
}
async function runVLF(){
  const p={voltage_V:value('vlfVoltage'),frequency_Hz:value('vlfFrequency'),coil_L_uH:value('vlfCoilL'),coil_R_ohm:value('vlfCoilR'),
    coil_radius_cm:value('vlfRadius'),phase_threshold_deg:value('vlfPhaseThreshold'),material:$('vlfMaterial').value,
    diameter_cm:value('vlfDiameter'),distance_cm:value('vlfDistance'),thickness_mm:value('vlfThickness'),tilt_deg:value('vlfTilt')};
  $('vlfRun').disabled=true;$('vlfResult').textContent='در حال محاسبه امپدانس و تغییر فاز...';
  try{
    vlfResult=await post('/api/vlf',p);
    chart('vlfChart',vlfResult.time_ms,[{label:'بدون هدف (mA)',values:vlfResult.baseline_wave_mA},{label:'با هدف (mA)',values:vlfResult.target_wave_mA}], 'زمان (ms)','mA');
    $('vlfResult').textContent=`${vlfResult.detected?'تغییر از آستانه عبور کرد':'تغییر از آستانه عبور نکرد'}\nتغییر فاز: ${fmt(vlfResult.phase_shift_deg,4)}° | تغییر دامنه جریان: ${fmt(vlfResult.amplitude_change_percent,3)}%\nجریان بدون هدف: ${fmt(vlfResult.baseline_current_mA,3)} mA | با هدف: ${fmt(vlfResult.target_current_mA,3)} mA\nضریب تزویج k: ${fmt(vlfResult.coupling_k,4)}\n${vlfResult.explanation}\nمحدودیت: ${vlfResult.limitations}\n${vlfResult.warnings.join('\n')}`;
  }catch(e){$('vlfResult').textContent='خطا: '+e.message}
  finally{$('vlfRun').disabled=false}
}
function csvFromResult(r,mode){
  if(!r)return;
  let rows=[];
  if(mode==='pi'){rows=[['time_us','primary_A','target_A','sense_mV'],...r.time_us.map((t,i)=>[t,r.primary_A[i],r.target_A[i],r.sense_mV[i]])]}
  else{rows=[['time_ms','baseline_current_mA','target_current_mA'],...r.time_ms.map((t,i)=>[t,r.baseline_wave_mA[i],r.target_wave_mA[i]])]}
  download(mode+'_waveform.csv','\uFEFF'+rows.map(x=>x.join(',')).join('\r\n'),'text/csv');
}
async function engineering(mode,payload,outId){
  try{
    const r=await post('/api/engineering',{mode,...payload});
    const text=mode==='ohm'?`جریان: ${fmt(r.current_mA,3)} mA | توان: ${fmt(r.power_W,4)} W`:
      mode==='led'?`مقاومت محاسبه‌شده: ${fmt(r.resistance_ohm,1)} Ω | مقدار E24 نزدیک: ${fmt(r.nearest_e24_ohm,0)} Ω | توان پیشنهادی: ${fmt(r.recommended_power_W,3)} W`:
      mode==='lc'?`فرکانس تشدید ایده‌آل: ${fmt(r.frequency_kHz,3)} kHz`:
      mode==='rc'?`ثابت زمانی: ${fmt(r.tau_ms,3)} ms | پنج ثابت زمانی: ${fmt(r.settle_5tau_s,3)} s`:
      mode==='thermal'?`${r.passed?'✓ در محدوده ورودی‌ها':'⚠ نیازمند بازبینی'}\nتوان تلفاتی: ${fmt(r.dissipated_power_W,4)} W | استفاده از توان نامی: ${fmt(r.power_utilization_percent,1)}%\nدمای پیوند تخمینی: ${fmt(r.estimated_junction_C,1)} °C | حاشیه تا حد مجاز: ${fmt(r.temperature_margin_C,1)} °C\nحد توان بر اساس حرارت: ${fmt(r.thermal_power_limit_W,3)} W | حد مؤثر: ${fmt(r.effective_power_limit_W,3)} W\n${(r.issues||[]).map(x=>(x.level==='block'?'⛔ ':'⚠ ')+x.message).join('\n')}`:
      `اندوکتانس تقریبی: ${fmt(r.inductance_uH,2)} µH | طول سیم: ${fmt(r.wire_length_m,2)} m | مقاومت مس: ${fmt(r.copper_resistance_ohm,3)} Ω | فرکانس تشدید: ${r.resonance_Hz?fmt(r.resonance_Hz/1000,3)+' kHz':'—'}`;
    $(outId).textContent=text+'\n'+r.explanation;
  }catch(e){$(outId).textContent='خطا: '+e.message}
}
async function getAdvice(){
  const p=app().getProject();$('adviceOut').textContent='در حال بررسی توپولوژی پروژه...';
  try{
    const r=await post('/api/advice',p);const box=$('adviceOut');box.replaceChildren();
    const head=document.createElement('p');head.textContent=`${r.count} پیشنهاد برای پروژه فعلی`;box.append(head);
    for(const q of r.suggestions){const card=document.createElement('div');card.className='msg';const b=document.createElement('strong');b.textContent=q.title;const d=document.createElement('p');d.textContent=q.detail;card.append(b,d);if(q.parts?.length){const s=document.createElement('small');s.textContent='قطعات مرتبط: '+q.parts.map(id=>{const p=app().getProject().parts.find(x=>x.id===id);return p?window.partTitle(p):id}).join('، ');card.append(s)}box.append(card)}
    const foot=document.createElement('small');foot.textContent=r.disclaimer;box.append(foot);
  }catch(e){$('adviceOut').textContent='خطا: '+e.message}
}
async function spiceRefresh(){
  try{const r=await fetch('/api/spice-status').then(x=>x.json());$('spiceStatus').textContent=r.message;$('spiceStatus').className='coach '+(r.available?'ok':'warn');}
  catch(e){$('spiceStatus').textContent='وضعیت ngspice خوانده نشد: '+e.message}
}
async function spiceExport(){
  try{
    const p=JSON.parse(JSON.stringify(app().getProject()));p.analysis='transient';p.transient??={duration_ms:1,step_us:.5,ramp_us:0};
    const r=await post('/api/transient-netlist',p);download('behzad-v07-transient.cir',r.netlist,'text/plain');
    $('spiceLog').textContent='نت‌لیست گذرا ساخته و دانلود شد. برای اجرا به ngspice یا نرم‌افزار SPICE سازگار نیاز دارید.';
  }catch(e){$('spiceLog').textContent='خروجی برای پروژه فعلی آماده نشد: '+e.message}
}
async function spiceRun(){
  try{
    const p=JSON.parse(JSON.stringify(app().getProject()));p.analysis='transient';p.transient??={duration_ms:1,step_us:.5,ramp_us:0};
    $('spiceLog').textContent='در حال بررسی و اجرای ngspice...';
    const r=await post('/api/spice-run',p);
    $('spiceLog').textContent=r.message+'\n'+(r.log||'');
    if(!r.available)$('spiceStatus').textContent=r.message;
  }catch(e){$('spiceLog').textContent='خطا: '+e.message}
}
function pinOffsets(n,rotation=0){
  let a=[];
  if(n<=2)a=[[-2,0],[2,0]];
  else if(n===3)a=[[0,-2],[0,0],[0,2]];
  else{const h=Math.ceil(n/2);for(let i=0;i<h;i++)a.push([-4,i-Math.floor(h/2)]);for(let i=0;i<n-h;i++)a.push([4,i-Math.floor((n-h)/2)])}
  if(rotation%180)a=a.map(([x,y])=>[-y,x]);
  return a;
}
function computeAutoLayout(parts){
  const layout={};let small=0,three=0,large=0;
  parts.forEach(p=>{
    const n=(window.findPart(p.type)?.pins||[]).length;
    let col,row;
    if(n>=4){col=15+10*(large%3);row=10;large++}
    else if(n===3){col=three%2===0?12:38;row=4+6*Math.floor(three/2);three++}
    else{col=small%2===0?3:46;row=1+2*Math.floor(small/2);small++}
    layout[p.id]={col,row,rotation:0};
  });
  return layout;
}
function autoBoardLayout(P){P.breadboard=computeAutoLayout(P.parts)}
function ensureBoardLayout(P){
  if(!P.breadboard)autoBoardLayout(P);
  else{
    const fresh=computeAutoLayout(P.parts);
    P.parts.forEach(p=>{if(!P.breadboard[p.id])P.breadboard[p.id]=fresh[p.id]});
  }
}
function boardPoint(pos,off){return {x:46+(pos.col+off[0])*23,y:75+(pos.row+off[1])*24}}
function boardDraw(){
  const P=app()?.getProject(),c=$('boardCanvas');if(!P||!c)return;
  ensureBoardLayout(P);
  const ctx=c.getContext('2d'),W=c.width,H=c.height;ctx.clearRect(0,0,W,H);
  ctx.fillStyle='#0a1a20';ctx.fillRect(0,0,W,H);
  ctx.fillStyle='#b9c9b8';ctx.strokeStyle='#6b897c';ctx.lineWidth=2;ctx.beginPath();ctx.roundRect(24,18,1190,570,18);ctx.fill();ctx.stroke();
  // Power rails
  for(let y of [34,48,555,571]){ctx.strokeStyle=y<100?'#c65e5e':'#547bc2';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(48,y);ctx.lineTo(1190,y);ctx.stroke();for(let x=0;x<50;x++){ctx.fillStyle='#647c78';ctx.beginPath();ctx.arc(46+x*23,y,2.1,0,Math.PI*2);ctx.fill()}}
  // Central trench
  ctx.fillStyle='#83998d';ctx.fillRect(31,75+9.5*24,1176,8);
  // Hole field
  for(let row=0;row<20;row++)for(let col=0;col<50;col++){
    const x=46+col*23,y=75+row*24;ctx.fillStyle='#607a70';ctx.beginPath();ctx.arc(x,y,3.2,0,Math.PI*2);ctx.fill();
    ctx.fillStyle='#d5e0d4';ctx.beginPath();ctx.arc(x,y,1.35,0,Math.PI*2);ctx.fill();
  }
  const posOf={};
  for(const p of P.parts){const pos=P.breadboard[p.id];if(!pos)continue;const offs=pinOffsets((window.findPart(p.type)?.pins||[]).length,pos.rotation||0);posOf[p.id]=offs.map(o=>boardPoint(pos,o))}
  // Electrical jumper wires from schematic connectivity
  P.wires.forEach((w,i)=>{
    const a=posOf[w.a]?.[w.pa],b=posOf[w.b]?.[w.pb];if(!a||!b)return;
    const bat=P.parts.find(x=>x.type==='battery'),col=(w.a===bat?.id&&w.pa===0)||(w.b===bat?.id&&w.pb===0)?'#d65b60':
      (w.a===bat?.id&&w.pa===1)||(w.b===bat?.id&&w.pb===1)?'#537cc2':'#dcaa57';
    const mid=(a.y+b.y)/2+(i%5-2)*9;
    ctx.strokeStyle=col;ctx.lineWidth=3.5;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(a.x,mid);ctx.lineTo(b.x,mid);ctx.lineTo(b.x,b.y);ctx.stroke();
    ctx.fillStyle=col;for(const q of [a,b]){ctx.beginPath();ctx.arc(q.x,q.y,4,0,Math.PI*2);ctx.fill()}
  });
  const boxes=[];
  for(const p of P.parts){
    const pos=P.breadboard[p.id];if(!pos)continue;
    const n=(window.findPart(p.type)?.pins||[]).length,offs=pinOffsets(n,pos.rotation||0);
    const center=boardPoint(pos,[0,0]);const w=n>3?126:(n===3?54:78),h=n>3?Math.max(50,Math.min(190,offs.length*19)):(n===3?82:32);
    const x=center.x-w/2,y=center.y-h/2;
    ctx.fillStyle=p.id===boardDrag?.id?'#d8b96d':'#263e4c';ctx.strokeStyle='#274b58';ctx.lineWidth=2;
    ctx.beginPath();ctx.roundRect(x,y,w,h,6);ctx.fill();ctx.stroke();
    ctx.fillStyle='#f0f5f4';ctx.font='bold 12px Tahoma';ctx.textAlign='center';ctx.direction='rtl';ctx.fillText(p.label||p.id,center.x,center.y+4);
    ctx.font='9px Tahoma';ctx.fillStyle='#d4e4e1';ctx.fillText(window.findPart(p.type)?.name_fa||window.findPart(p.type)?.name||p.type,center.x,center.y+h/2+13);
    const pts=offs.map(o=>boardPoint(pos,o));pts.forEach((q,j)=>{ctx.fillStyle='#e3ba69';ctx.strokeStyle='#7d5929';ctx.beginPath();ctx.arc(q.x,q.y,4.7,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.fillStyle='#22303a';ctx.font='8px Tahoma';ctx.fillText(String(j+1),q.x,q.y-7)});
    boxes.push({id:p.id,x:x-8,y:y-8,w:w+16,h:h+30});
  }
  window.__boardBoxes=boxes;
}
async function boardCheck(){
  const P=app().getProject();ensureBoardLayout(P);
  $('boardStatus').textContent='در حال بررسی نوارهای پنج‌سوراخه، تداخل بدنه و پایه‌های خارج از برد...';
  try{
    const r=await post('/api/breadboard-check',P);
    $('boardStatus').textContent=r.issues.length?r.issues.map(x=>x.message).join(' | '):'تداخل هندسی یا اتصال ناخواسته در مدل ساده‌شده پیدا نشد.';
    $('boardStatus').title=r.note;
  }catch(e){$('boardStatus').textContent='خطا: '+e.message}
}
function bindBoard(){
  $('boardView').onclick=()=>{
    $('schemPane').hidden=true;$('scenePane').hidden=true;$('breadboardPane').hidden=false;
    for(const id of ['mode2','mode3','both'])$(id).classList.remove('active');
    $('boardView').classList.add('active');boardDraw();boardCheck();
  };
  $('boardAuto').onclick=()=>{autoBoardLayout(app().getProject());boardDraw();boardCheck()};
  $('boardCheck').onclick=boardCheck;
  const c=$('boardCanvas');
  c.addEventListener('pointerdown',e=>{
    const r=c.getBoundingClientRect(),x=(e.clientX-r.left)*c.width/r.width,y=(e.clientY-r.top)*c.height/r.height;
    const hit=(window.__boardBoxes||[]).slice().reverse().find(b=>x>=b.x&&x<=b.x+b.w&&y>=b.y&&y<=b.y+b.h);
    if(!hit)return;boardDrag={id:hit.id,x,y};c.setPointerCapture(e.pointerId);app().selectPart(hit.id);
  });
  c.addEventListener('pointermove',e=>{
    if(!boardDrag)return;const P=app().getProject(),r=c.getBoundingClientRect(),x=(e.clientX-r.left)*c.width/r.width,y=(e.clientY-r.top)*c.height/r.height;
    const pos=P.breadboard[boardDrag.id];pos.col=Math.max(2,Math.min(47,Math.round((x-46)/23)));pos.row=Math.max(1,Math.min(18,Math.round((y-75)/24)));boardDrag.x=x;boardDrag.y=y;boardDraw();
  });
  c.addEventListener('pointerup',()=>{if(boardDrag){boardDrag=null;boardDraw();boardCheck()}});
  c.addEventListener('pointercancel',()=>{boardDrag=null});
}
async function runReferenceDetectorStudy(){
 $('rdRun').disabled=true;$('rdResult').textContent='در حال حل دو اجرای گذرای مدار سه‌ترانزیستوری؛ بدون هدف و با هدف...';
 const p={material:$('rdMaterial').value,diameter_cm:value('rdDiameter'),distance_cm:value('rdDistance'),thickness_mm:value('rdThickness'),offset_cm:value('rdOffset'),tilt_deg:value('rdTilt'),coil_L_uH:value('rdL'),coil_R_ohm:value('rdR'),coil_radius_cm:value('rdRadius'),coil_coupling_k:value('rdCoupling'),frequency_threshold_Hz:value('rdThreshold'),step_us:value('rdStep'),duration_ms:value('rdDuration')};
 try{
  refStudyResult=await post('/api/detector-study',p);const r=refStudyResult,b=r.baseline,t=r.target;
  chart('rdChart',[0,1],[{label:'فرکانس کویل (Hz)',values:[b.coil_frequency_Hz||0,t.coil_frequency_Hz||0]}],'بدون هدف  ←  با هدف','Hz');
  const ring=t.target_equivalent||{};
  const transistorLines=Object.entries(t.transistors||{}).map(([id,pins])=>id+': '+Object.entries(pins).map(([pin,v])=>`${pin} میانگین ${fmt(v.mean_V,3)}V، پیک‌تاپیک ${fmt(v.pp_V,3)}V`).join(' | ')).join('\n');
  $('rdResult').textContent=`فرکانس بدون هدف: ${fmt(b.coil_frequency_Hz,2)} Hz\nفرکانس با هدف: ${fmt(t.coil_frequency_Hz,2)} Hz\nتغییر فرکانس: ${fmt(r.delta_frequency_Hz,2)} Hz (${fmt(r.delta_frequency_percent,4)}%)\nتغییر دامنه کویل: ${fmt(r.delta_coil_voltage_pp_V,5)} Vpp\nضریب تزویج هدف k: ${fmt(ring.k,5)} | مقاومت حلقه معادل: ${fmt(ring.R_ohm,6)} Ω | اندوکتانس حلقه: ${fmt(ring.L_uH,5)} µH\nآستانه انتخابی: ${fmt(r.frequency_threshold_Hz,1)} Hz | امضای فرکانسی از آستانه گذشت: ${r.model_signal_above_threshold?'بله':'خیر'}\nخروجی واقعی مدل مدار: LED ${r.actual_led_on?'روشن':'خاموش'} | بیزر ${r.actual_buzzer_on?'فعال':'خاموش'}\n\nولتاژهای ترانزیستورها:\n${transistorLines}\n\n${r.explanation}\nمحدودیت‌ها: ${r.limitations}\n${r.warnings.join('\n')}`;
 }catch(e){$('rdResult').textContent='خطا: '+e.message}finally{$('rdRun').disabled=false}
}
function exportReferenceStudy(){if(!refStudyResult)return;const r=refStudyResult,rows=[['metric','baseline','target','delta'],['coil_frequency_Hz',r.baseline.coil_frequency_Hz,r.target.coil_frequency_Hz,r.delta_frequency_Hz],['coil_voltage_pp_V',r.baseline.coil_voltage_pp_V,r.target.coil_voltage_pp_V,r.delta_coil_voltage_pp_V],['model_signal_above_threshold','',r.model_signal_above_threshold?'true':'false',''],['actual_led_on','',r.actual_led_on?'true':'false',''],['actual_buzzer_on','',r.actual_buzzer_on?'true':'false','']];download('reference_detector_study.csv','\uFEFF'+rows.map(x=>x.join(',')).join('\r\n'),'text/csv')}
function bindEngineering(){
  $('calcOhm').onclick=()=>engineering('ohm',{voltage_V:value('ohmV'),resistance_ohm:value('ohmR')},'ohmOut');
  $('calcLed').onclick=()=>engineering('led',{supply_V:value('ledSupply'),led_Vf:value('ledVf'),current_mA:value('ledMa')},'ledOut');
  $('calcLc').onclick=()=>engineering('lc',{inductance_uH:value('lcL'),capacitance_nF:value('lcC')},'lcOut');
  $('calcRc').onclick=()=>engineering('rc',{resistance_ohm:value('rcR'),capacitance_uF:value('rcC')},'rcOut');
  $('calcCoil').onclick=()=>engineering('coil',{geometry:$('coilGeometry').value,turns:value('coilTurns'),inner_diameter_cm:value('coilDin'),outer_diameter_cm:value('coilDout'),diameter_cm:value('coilDout'),length_cm:value('coilLength'),wire_diameter_mm:value('coilWire'),capacitance_nF:value('coilCap')},'coilOut');
  $('calcThermal').onclick=()=>engineering('thermal',{voltage_V:value('thVoltage'),current_A:value('thCurrent'),theta_JA_C_per_W:value('thTheta'),ambient_C:value('thAmbient'),max_junction_C:value('thMaxJunction'),rated_power_W:value('thRatedPower')},'thermalOut');
  $('coilGeometry').onchange=()=>{$('coilDin').parentElement.hidden=$('coilGeometry').value!=='flat';$('coilDout').parentElement.hidden=$('coilGeometry').value!=='flat';$('coilLength').parentElement.hidden=$('coilGeometry').value!=='solenoid'};
}
function init(){
  materials();
  const rdMat=$('rdMaterial');for(const [k,v] of Object.entries(app().getConfig().materials)){const o=document.createElement('option');o.value=k;o.textContent=v;rdMat.append(o)}rdMat.value='copper';
  $('rdRun').onclick=runReferenceDetectorStudy;$('rdCsv').onclick=exportReferenceStudy;
  for(const b of document.querySelectorAll('[data-adv-tab]'))b.onclick=()=>tab(b.dataset.advTab);
  $('advancedOpen').onclick=()=>{$('advancedLab').hidden=!$('advancedLab').hidden;if(!$('advancedLab').hidden){tab('pi');$('advancedLab').scrollIntoView({behavior:'smooth',block:'start'})}};
  $('piRun').onclick=runPI;$('vlfRun').onclick=runVLF;
  $('piCsv').onclick=()=>csvFromResult(piResult,'pi');$('vlfCsv').onclick=()=>csvFromResult(vlfResult,'vlf');
  bindEngineering();bindBoard();
  $('getAdvice').onclick=getAdvice;$('spiceRefresh').onclick=spiceRefresh;$('spiceRun').onclick=spiceRun;$('spiceExport').onclick=spiceExport;
  spiceRefresh();runPI();runVLF();
  boardReady=true;
}
window.addEventListener('behzad-ready',init,{once:true});
window.addEventListener('behzad-project-updated',()=>{if(!$('breadboardPane').hidden)boardDraw()});
if(app())init();
})();