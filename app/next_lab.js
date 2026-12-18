(() => {
'use strict';
const $ = id => document.getElementById(id);
const fmt = (v,n=3) => Number.isFinite(v) ? Number(v).toFixed(n) : '—';
const app = () => window.BehzadApp;
let coilResult=null, multiResult=null, piAdvResult=null, pcbDesign=null, pcbOptions=null, pcbEngineeringResult=null, kicadCliInfo=null;
const cadMeshes=new Map();let cadSelection=null;
let pcbDrag=null, assemblyYaw=.62, assemblyDrag=null, lastPcbProject=null, initialized=false;
const post=async(path,data)=>{const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.error||'خطای سرور');return j};
const val=id=>Number($(id).value);
const dl=(name,data,type)=>{const a=document.createElement('a'),u=URL.createObjectURL(new Blob([data],{type}));a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1200)};
function chart(id,x,series,xLabel,yLabel){
 const c=$(id),ctx=c.getContext('2d'),W=c.width,H=c.height;ctx.clearRect(0,0,W,H);ctx.fillStyle='#081522';ctx.fillRect(0,0,W,H);
 const all=series.flatMap(s=>s.values).filter(Number.isFinite);if(!all.length)return;
 let lo=Math.min(...all),hi=Math.max(...all);if(hi-lo<1e-10){lo-=1;hi+=1}const left=62,right=W-18,top=24,bottom=H-38;
 ctx.font='12px Tahoma';ctx.direction='ltr';ctx.textAlign='right';ctx.fillStyle='#9fb5c8';ctx.strokeStyle='#29465a';
 for(let i=0;i<5;i++){const y=top+(bottom-top)*i/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.fillText((hi-(hi-lo)*i/4).toPrecision(3),left-7,y+4)}
 for(let i=0;i<6;i++){const xx=left+(right-left)*i/5;ctx.beginPath();ctx.moveTo(xx,top);ctx.lineTo(xx,bottom);ctx.stroke();ctx.textAlign='center';ctx.fillText((x[0]+(x[x.length-1]-x[0])*i/5).toPrecision(3),xx,H-16)}
 const colors=['#62dfc4','#f2bf70','#84b8ff','#e78aa4'];series.forEach((s,j)=>{ctx.beginPath();ctx.strokeStyle=colors[j%colors.length];ctx.lineWidth=2;for(let i=0;i<s.values.length;i++){const xx=left+(right-left)*i/Math.max(1,s.values.length-1),yy=top+(hi-s.values[i])/(hi-lo)*(bottom-top);if(i===0)ctx.moveTo(xx,yy);else ctx.lineTo(xx,yy)}ctx.stroke();ctx.fillStyle=colors[j%colors.length];ctx.textAlign='left';ctx.fillText(s.label,left+j*190,14)});
 ctx.fillStyle='#9fb5c8';ctx.textAlign='right';ctx.fillText(yLabel,W-8,H-3);ctx.textAlign='left';ctx.fillText(xLabel,8,H-3);
}
async function loadPhysicsMaterials(){
 try{const r=await fetch('/api/physics-materials').then(x=>x.json());for(const id of ['vmMaterial','paMaterial']){const el=$(id);el.replaceChildren();for(const [k,v] of Object.entries(r)){const o=document.createElement('option');o.value=k;o.textContent=v;el.append(o)}el.value='copper'}}catch(e){$('vmResult').textContent='خطا در دریافت فهرست مواد: '+e.message}
}
function coilPayload(){return {geometry:$('cpGeometry').value,turns:val('cpTurns'),wire_diameter_mm:val('cpWire'),spacing_mm:val('cpSpacing'),inner_diameter_cm:val('cpDin'),outer_diameter_cm:val('cpDout'),diameter_cm:val('cpDiameter'),length_cm:val('cpLength'),temperature_C:val('cpTemp'),current_A:val('cpCurrent'),frequency_Hz:val('cpFrequency'),effective_core_mu_r:val('cpCore'),capacitance_nF:val('cpCap')}}
async function runCoil(){
 $('cpRun').disabled=true;$('cpResult').textContent='در حال محاسبه هندسه، L، R، اثر پوستی و Q...';
 try{coilResult=await post('/api/coil-physics',coilPayload());const r=coilResult;
 $('cpResult').textContent=`اندوکتانس هوایی: ${fmt(r.inductance_air_uH,2)} µH\nاندوکتانس با ضریب هسته: ${fmt(r.inductance_uH,2)} µH\nطول سیم: ${fmt(r.wire_length_m,2)} m\nمقاومت DC مس: ${fmt(r.resistance_dc_ohm,3)} Ω\nمقاومت AC تقریبی: ${fmt(r.resistance_ac_ohm,3)} Ω\nعمق پوستی: ${fmt(r.skin_depth_mm,3)} mm | ضریب پوستی: ${fmt(r.skin_factor_estimate,3)}\nضریب کیفیت Q: ${fmt(r.quality_factor_Q,2)}\nمیدان مرکز در جریان انتخابی: ${fmt(r.field_center_mT,4)} mT\nافت ولتاژ: ${fmt(r.voltage_drop_V,3)} V | تلفات مس: ${fmt(r.copper_loss_W,3)} W\n${r.resonance_Hz?`تشدید با خازن خارجی: ${fmt(r.resonance_Hz/1000,3)} kHz`:'خازن تشدید خارجی تعیین نشده است.'}\n${r.explanation}\nمحدودیت: ${r.limitations}\n${(r.warnings||[]).join('\n')}`;
 }catch(e){$('cpResult').textContent='خطا: '+e.message}finally{$('cpRun').disabled=false}
}
function useCoil(){if(!coilResult){$('cpResult').textContent='ابتدا مدل کویل را محاسبه کنید.';return}const L=coilResult.inductance_uH,R=coilResult.resistance_dc_ohm;
 for(const id of ['piCoilL','vlfCoilL','vmCoilL','paL'])if($(id))$(id).value=String(Number(L.toFixed(3)));
 for(const id of ['piCoilR','vlfCoilR','vmCoilR','paR'])if($(id))$(id).value=String(Number(R.toFixed(4)));
 $('cpResult').textContent += '\nاندوکتانس و مقاومت DC به ورودی آزمایشگاه‌های PI و VLF منتقل شدند. توجه: مقاومت AC در فرکانس واقعی ممکن است بیشتر باشد.';
}
function multiPayload(){
 const frequencies=$('vmFrequencies').value.split(',').map(x=>Number(x.trim())).filter(Number.isFinite);
 return {material:$('vmMaterial').value,frequencies_Hz:frequencies,coil_L_uH:val('vmCoilL'),coil_R_ohm:val('vmCoilR'),coil_radius_cm:val('vmRadius'),coil_turns:val('vmTurns'),diameter_cm:val('vmDiameter'),thickness_mm:val('vmThickness'),distance_cm:val('vmDistance'),offset_cm:val('vmOffset'),tilt_deg:val('vmTilt')};
}
async function runMulti(){
 $('vmRun').disabled=true;$('vmResult').textContent='در حال محاسبه پاسخ فرکانسی و مقایسه بردارهای مواد...';
 try{multiResult=await post('/api/vlf-multi',multiPayload());const r=multiResult;chart('vmChart',r.frequencies_Hz,[{label:'تغییر فاز (درجه)',values:r.phase_vector_deg}], 'فرکانس (Hz)','درجه');
 const rows=r.measurements.map(x=>`${x.frequency_Hz} Hz: Δφ=${fmt(x.phase_deg,5)}° | ΔA=${fmt(x.amplitude_percent,4)}% | k=${fmt(x.k,4)}`);
 $('vmResult').textContent=`گروه مدل‌شده: ${r.classification}\nنزدیک‌ترین نمونه در کتابخانه مدل: ${r.nearest_model_material}\nاین «درصد اطمینان واقعی» نیست؛ فقط بهترین انطباق در همین مدل عددی است.\n\nپاسخ فرکانسی:\n${rows.join('\n')}\n\nمدل‌های نزدیک‌تر: ${r.candidate_models.map(x=>x.material+' ('+fmt(x.score,6)+')').join('، ')}\n\n${r.explanation}\nمحدودیت‌ها:\n${r.warnings.join('\n')}`;
 }catch(e){$('vmResult').textContent='خطا: '+e.message}finally{$('vmRun').disabled=false}
}
function piPayload(){return {voltage_V:val('paVoltage'),coil_L_uH:val('paL'),coil_R_ohm:val('paR'),drive_R_ohm:val('paDriveR'),coil_radius_cm:val('paRadius'),coil_turns:val('paTurns'),pulse_width_us:val('paWidth'),decay_us:val('paDecay'),step_us:val('paStep'),clamp_voltage_V:val('paClamp'),blanking_us:val('paBlank'),sample_delay_us:val('paDelay'),noise_rms_mV:val('paNoise'),averages:val('paAverages'),threshold_mV:val('paThreshold'),material:$('paMaterial').value,diameter_cm:val('paDiameter'),distance_cm:val('paDistance'),thickness_mm:val('paThickness'),tilt_deg:val('paTilt'),recovery_initial_mV:val('paRecovery'),recovery_tau_us:val('paRecoveryTau')}}
async function runPIAdv(){
 $('paRun').disabled=true;$('paResult').textContent='در حال حل معادلات کویل و هدف در هر گام زمانی...';
 try{piAdvResult=await post('/api/pi-advanced',piPayload());const r=piAdvResult;chart('paChart',r.time_us,[{label:'پاسخ القایی هدف (mV)',values:r.sense_mV},{label:'بازیابی ورودی (mV)',values:r.front_end_recovery_mV}], 'زمان (µs)','mV');
 const windows=r.sample_windows.map(x=>`${x.window_us[0]}–${x.window_us[1]} µs: ${fmt(x.rms_mV,4)} mV`).join('\n');
 $('paResult').textContent=`وضعیت: ${r.detected?'از آستانه مدل عبور کرد':'از آستانه مدل عبور نکرد'}\nقله القایی: ${fmt(r.peak_induced_mV,3)} mV | RMS مؤلفه هدف: ${fmt(r.target_component_rms_mV,3)} mV\nآستانه مؤثر: ${fmt(r.threshold_effective_mV,3)} mV | نویز پس از میانگین‌گیری: ${fmt(r.noise_effective_mV,3)} mV\nجریان پیک کویل: ${fmt(r.coil_peak_A,3)} A | جریان پیک هدف: ${fmt(r.target_peak_A,3)} A\nتزویج متقابل: ${fmt(r.mutual_uH,4)} µH\nپنجره‌های نمونه‌برداری:\n${windows}\nنسبت افت دیر/زود: ${fmt(r.late_early_ratio,4)}\n${r.explanation}\nمحدودیت: ${r.limitations}\n${r.warnings.join('\n')}`;
 }catch(e){$('paResult').textContent='خطا: '+e.message}finally{$('paRun').disabled=false}
}
function csvMulti(){if(!multiResult)return;const rows=[['frequency_Hz','phase_shift_deg','amplitude_change_percent','coupling_k'],...multiResult.measurements.map(x=>[x.frequency_Hz,x.phase_deg,x.amplitude_percent,x.k])];dl('vlf_multifrequency.csv','\uFEFF'+rows.map(x=>x.join(',')).join('\r\n'),'text/csv')}
function csvPI(){if(!piAdvResult)return;const r=piAdvResult,rows=[['time_us','primary_A','target_A','sense_mV','front_end_recovery_mV'],...r.time_us.map((t,i)=>[t,r.primary_A[i],r.target_A[i],r.sense_mV[i],r.front_end_recovery_mV[i]])];dl('pi_advanced_waveform.csv','\uFEFF'+rows.map(x=>x.join(',')).join('\r\n'),'text/csv')}
function circuitKey(p){return JSON.stringify({parts:p.parts.map(x=>[x.id,x.type,x.value,x.package_id||null]),wires:p.wires.map(w=>[w.a,w.pa,w.b,w.pb])})}
function boardCurrent(){if(!pcbDesign||!lastPcbProject||!pcbOptions||val('pcbWidth')!==pcbOptions.width_mm||val('pcbHeight')!==pcbOptions.height_mm||val('pcbTrack')!==pcbOptions.track_width_mm||val('pcbClearance')!==pcbOptions.clearance_mm||circuitKey(app().getProject())!==circuitKey(lastPcbProject)){ $('pcbStatus').textContent='شماتیک تغییر کرده یا برد ساخته نشده است؛ چیدمان PCB را دوباره اجرا کنید.';return false}return true}
function cadPart(){return app()?.getProject().parts.find(p=>p.id===$('cadPart').value)}
function refreshCADParts(){const el=$('cadPart'),old=el.value;el.replaceChildren();for(const id of Object.keys(pcbDesign?.placements||{})){const p=app().getProject().parts.find(x=>x.id===id);if(!p)continue;const o=document.createElement('option');o.value=id;o.textContent=id+' · '+(window.findPart(p.type)?.name_fa||p.type);el.append(o)}if([...el.options].some(o=>o.value===old))el.value=old;selectCAD()}
async function meshFor(id){if(!cadMeshes.has(id))cadMeshes.set(id,await post('/api/cad-model',{id}));return cadMeshes.get(id)}
function renderCADTriangles(ctx,mesh,transform,project,depth){const verts=mesh.vertices.map(transform);const faces=mesh.faces.map(f=>{const a=verts[f[0]],b=verts[f[1]],c=verts[f[2]],u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...n)||1;return {pts:[a,b,c],d:(depth(a)+depth(b)+depth(c))/3,shade:Math.round(92+105*Math.abs((n[0]*.35+n[1]*.45+n[2]*.82)/len))}}).sort((a,b)=>a.d-b.d);for(const f of faces){ctx.beginPath();f.pts.forEach((v,i)=>{const q=project(...v);if(!i)ctx.moveTo(q.x,q.y);else ctx.lineTo(q.x,q.y)});ctx.closePath();ctx.fillStyle=`rgb(${f.shade},${Math.min(255,f.shade+22)},${Math.min(255,f.shade+35)})`;ctx.fill()}}
function previewCAD(mesh){const c=$('cadPreview'),ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);ctx.fillStyle='#081522';ctx.fillRect(0,0,c.width,c.height);if(!mesh)return;const b=mesh.bounds_mm,center=b[0].map((x,i)=>(x+b[1][i])/2),scale=180/Math.max(...mesh.dimensions_mm,1);const project=(x,y,z)=>({x:c.width/2+(x-y)*scale*.7,y:c.height/2+(x+y)*scale*.34-z*scale*.9});renderCADTriangles(ctx,mesh,v=>v.map((x,i)=>x-center[i]),project,v=>v[0]+v[1]+v[2]*.8);ctx.fillStyle='#d5e8ec';ctx.font='13px Tahoma';ctx.textAlign='left';ctx.fillText('STEP mesh · '+mesh.dimensions_mm.map(x=>x.toFixed(2)).join(' × ')+' mm',12,c.height-12)}
async function selectCAD(){const p=cadPart(),b=p?.cad_model;cadSelection=null;previewCAD(null);for(const [field,k] of [['cadX','x'],['cadY','y'],['cadZ','z'],['cadRz','rz']])$(field).value=b?.[k]||0;if(!b){$('cadInfo').textContent='مدل STEP برای این قطعه انتخاب نشده است.';return}try{const m=await meshFor(b.id);if(cadPart()?.id!==p.id)return;cadSelection=m;showCADInfo(m,p);previewCAD(m)}catch(e){$('cadInfo').textContent=e.message}}
function showCADInfo(m,p){const fp=pcbDesign?.footprints[p.id],dim=m.dimensions_mm;const warn=fp&&(dim[0]>fp.body_w*2.5||dim[1]>fp.body_h*2.5||dim[2]>fp.body_height_mm*3)?'\n⚠ ابعاد با بدنه پروفایل تفاوت زیادی دارد؛ جهت، پایه‌ها و مقیاس را بررسی کنید.':'';$('cadInfo').textContent=m.filename+' | '+m.source_fa+'\nابعاد کلی (شامل پایه‌ها): '+dim.map(x=>x.toFixed(2)).join(' × ')+' mm | مثلث‌ها: '+m.triangle_count+warn+'\nتطبیق شماره پایه و جهت مدل با دیتاشیت همچنان دستی است.'}
function assignCAD(m){const p=cadPart();if(!p||!boardCurrent())throw Error('ابتدا قطعه و PCB را انتخاب کنید.');cadMeshes.set(m.id,m);cadSelection=m;for(const k of ['cadX','cadY','cadZ','cadRz'])$(k).value=0;applyCAD()}
function applyCAD(){const p=cadPart();if(!p||!cadSelection||!boardCurrent())return;const m=cadSelection;const fp=pcbDesign.footprints[p.id];const b={id:cadSelection.id,package_id:fp.id,x:val('cadX'),y:val('cadY'),z:val('cadZ'),rz:val('cadRz')};if(![b.x,b.y,b.z,b.rz].every(Number.isFinite)||Math.max(Math.abs(b.x),Math.abs(b.y),Math.abs(b.z))>500||Math.abs(b.rz)>360){$('cadInfo').textContent='مقادیر جایگاه خارج از محدوده است.';return}app().setCAD(p.id,b);lastPcbProject=JSON.parse(JSON.stringify(app().getProject()));cadSelection=m;showCADInfo(m,p);previewCAD(m);drawAssembly()}
async function importCAD(){if(!boardCurrent())return;const f=$('cadFile').files[0];if(!f||f.size>12*1024*1024){$('cadInfo').textContent='فایل STEP تا ۱۲ مگابایت انتخاب کنید.';return}const ref=$('cadPart').value;$('cadImport').disabled=true;try{$('cadInfo').textContent='در حال استخراج هندسه واقعی CAD…';const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(String(r.result).split(',')[1]);r.onerror=no;r.readAsDataURL(f)});const m=await post('/api/cad-import',{filename:f.name,data_b64:data});if($('cadPart').value!==ref)throw Error('قطعه انتخاب‌شده تغییر کرد؛ دوباره انتخاب کنید.');assignCAD(m)}catch(e){$('cadInfo').textContent=e.message}finally{$('cadImport').disabled=false}}
async function linkedExport(){if(!boardCurrent())return;$('pcbLinkedExport').disabled=true;try{const r=await post('/api/linked-export',{project:app().getProject(),options:pcbOptions});const raw=atob(r.data_b64),bytes=Uint8Array.from(raw,x=>x.charCodeAt(0));dl(r.filename,bytes,'application/zip');$('pcbStatus').textContent='پروژه KiCad شامل شماتیک بلوکی، برد، کتابخانه محلی و STEP ساخته شد؛ پیش‌نویس نیازمند ERC/DRC بومی است.'}catch(e){$('pcbStatus').textContent=e.message}finally{$('pcbLinkedExport').disabled=false}}
async function topologyCheck(){if(!boardCurrent())return;try{const r=await post('/api/topology-audit',{project:app().getProject(),options:pcbOptions});$('pcbIssues').textContent=(r.passed?'تطابق شبکه‌ها: موفق':'تطابق شبکه‌ها: ناموفق')+' | پایه‌های فیزیکی: '+r.physical_pins+' | شبکه‌ها: '+r.schematic_nets+'\n'+r.errors_fa.join('\n')+'\n'+r.note_fa}catch(e){$('pcbIssues').textContent=e.message}}
function bindCAD(){fetch('/api/cad-status').then(r=>r.json()).then(r=>$('cadStatus').textContent=r.note_fa).catch(()=>{$('cadStatus').textContent='وضعیت CAD دریافت نشد.'});$('cadPart').onchange=selectCAD;$('cadImport').onclick=importCAD;$('cadApply').onclick=applyCAD;$('cadRemove').onclick=()=>{const p=cadPart();if(p&&boardCurrent()){app().setCAD(p.id,null);lastPcbProject=JSON.parse(JSON.stringify(app().getProject()));selectCAD();drawAssembly()}};$('cadExample').onclick=async()=>{try{const p=cadPart();if(!p||pcbDesign?.footprints[p.id]?.shape!=='to92')throw Error('برای نمونه آموزشی ابتدا قطعه TO-92 را انتخاب کنید.');const r=await fetch('/api/cad-example').then(x=>x.json());assignCAD(await meshFor(r.id))}catch(e){$('cadInfo').textContent=e.message}};$('pcbLinkedExport').onclick=linkedExport;$('pcbTopology').onclick=topologyCheck}
function pcbPayload(){return {project:app().getProject(),options:{width_mm:val('pcbWidth'),height_mm:val('pcbHeight'),track_width_mm:val('pcbTrack'),clearance_mm:val('pcbClearance'),...(pcbDesign?.placements&&lastPcbProject&&circuitKey(app().getProject())===circuitKey(lastPcbProject)?{placements:pcbDesign.placements}:{})}}}
function currentInputSnapshot(){
 const out={};document.querySelectorAll('[data-net-current]').forEach(x=>{out[x.dataset.net]=x.value});
 document.querySelectorAll('[data-net-voltage]').forEach(x=>{out[x.dataset.net+'|V']=x.value});return out;
}
function renderPCBNetInputs(snapshot={}){
 const host=$('pcbCurrentInputs');host.replaceChildren();
 if(!pcbDesign||!pcbDesign.routes?.length){host.textContent='مسیر قابل تحلیلی وجود ندارد. ابتدا چیدمان و مسیریابی PCB را بسازید.';return}
 const nets=[...new Set(pcbDesign.routes.map(r=>String(r.net)))].sort();
 const list=document.createElement('div');list.className='net-current-list';
 for(const net of nets){
  const row=document.createElement('div');row.className='net-current-row';
  const pads=(pcbDesign.pads||[]).filter(p=>String(p.net)===net).map(p=>`${p.ref}.${p.physical_pin}`).slice(0,4);
  const title=document.createElement('strong');title.textContent=net+(pads.length?' · '+pads.join('، '):'');row.append(title);
  const currentLabel=document.createElement('label');currentLabel.textContent='جریان (A)';
  const current=document.createElement('input');current.type='number';current.min='0';current.max='1000';current.step='0.001';current.placeholder='مثلاً 0.15';current.dataset.netCurrent='';current.dataset.net=net;current.value=snapshot[net]||'';currentLabel.append(current);
  const voltageLabel=document.createElement('label');voltageLabel.textContent='ولتاژ نامی (V، اختیاری)';
  const voltage=document.createElement('input');voltage.type='number';voltage.min='0.001';voltage.max='1000';voltage.step='0.1';voltage.placeholder='مثلاً 9';voltage.dataset.netVoltage='';voltage.dataset.net=net;voltage.value=snapshot[net+'|V']||'';voltageLabel.append(voltage);
  row.append(currentLabel,voltageLabel);list.append(row);
 }
 host.append(list);
 const note=document.createElement('small');note.className='muted';note.textContent='برای هر شبکه، جریان واقعی/طراحی را وارد کنید. ولتاژ اختیاری است و فقط درصد افت ولتاژ را محاسبه می‌کند.';host.append(note);
}
function renderPCBEngineeringReport(r){
 const host=$('pcbEngineeringResult');host.replaceChildren();
 const summary=document.createElement('p');summary.textContent=`نتیجه غربالگری: ${r.passed?'بدون خطای مسدودکننده':'دارای خطای مسدودکننده'} | ${r.blocking_count} خطا | ${r.warning_count} هشدار | ${r.nets.length} شبکه تحلیل‌شده`;host.append(summary);
 if(r.nets.length){
  const scroll=document.createElement('div');scroll.className='pcb-eng-scroll';const table=document.createElement('table');table.className='pcb-eng-table';
  const heads=['شبکه','مجموع طول مس (mm)','بدترین شاخه (mm)','عرض کمینه (mm)','ظرفیت (A)','جریان (A)','افت (mV)','تلفات (W)','ΔT تخمینی (°C)','عرض پیشنهادی (mm)'];
  const thead=document.createElement('thead'),trh=document.createElement('tr');heads.forEach(h=>{const th=document.createElement('th');th.textContent=h;trh.append(th)});thead.append(trh);table.append(thead);
  const tbody=document.createElement('tbody');for(const n of r.nets){const tr=document.createElement('tr');const cells=[n.net,fmt(n.length_mm,1),fmt(n.max_branch_length_mm,1),fmt(n.min_width_mm,2),fmt(n.ampacity_at_limit_A,2),n.current_A===null?'وارد نشده':fmt(n.current_A,3),n.voltage_drop_V===null?'—':fmt(n.voltage_drop_V*1000,2),n.copper_loss_W===null?'—':fmt(n.copper_loss_W,4),n.estimated_temp_rise_C===null?'—':fmt(n.estimated_temp_rise_C,1),n.recommended_width_mm===null?'—':fmt(n.recommended_width_mm,2)];cells.forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});tbody.append(tr)}table.append(tbody);scroll.append(table);host.append(scroll);
 }
 const issues=document.createElement('div');issues.className='pcb-eng-issues';
 issues.textContent=(r.issues||[]).length?r.issues.map(x=>(x.level==='block'?'⛔ ':'⚠ ')+x.message).join('\n'):'خطای مسدودکننده یا هشدار ثبت نشد.';host.append(issues);
 const limits=document.createElement('small');limits.className='muted';limits.textContent=r.limitations_fa;host.append(limits);
}
async function analyzePCBTraces(){
 if(!pcbDesign){$('pcbEngineeringResult').textContent='ابتدا چیدمان و مسیریابی PCB را بسازید.';return}
 const currents={},voltages={};document.querySelectorAll('[data-net-current]').forEach(x=>{if(x.value.trim()!=='')currents[x.dataset.net]=Number(x.value)});document.querySelectorAll('[data-net-voltage]').forEach(x=>{if(x.value.trim()!=='')voltages[x.dataset.net]=Number(x.value)});
 $('pcbEngineeringRun').disabled=true;$('pcbEngineeringResult').textContent='در حال محاسبه مقاومت مس، ظرفیت جریان، افت ولتاژ و افزایش دما...';
 try{pcbEngineeringResult=await post('/api/pcb-engineering',{design:pcbDesign,currents,voltages,copper_oz:val('pcbCopperOz'),ambient_C:val('pcbAmbient'),max_temp_rise_C:val('pcbTempRise')});renderPCBEngineeringReport(pcbEngineeringResult)}
 catch(e){$('pcbEngineeringResult').textContent='خطا: '+e.message}finally{$('pcbEngineeringRun').disabled=false}
}
function exportPCBEngineeringCsv(){
 if(!pcbEngineeringResult){$('pcbEngineeringResult').textContent='ابتدا تحلیل جریان و حرارت را اجرا کنید.';return}
 const r=pcbEngineeringResult,rows=[['net','total_copper_length_mm','worst_branch_length_mm','min_width_mm','ampacity_A','current_A','resistance_ohm','voltage_drop_V','voltage_drop_percent','copper_loss_W','estimated_temp_rise_C','recommended_width_mm'],...r.nets.map(n=>[n.net,n.length_mm,n.max_branch_length_mm,n.min_width_mm,n.ampacity_at_limit_A,n.current_A,n.resistance_ohm,n.voltage_drop_V,n.voltage_drop_percent,n.copper_loss_W,n.estimated_temp_rise_C,n.recommended_width_mm])];
 dl('Behzad_PCB_Current_Thermal_Analysis.csv','\uFEFF'+rows.map(x=>x.join(',')).join('\r\n'),'text/csv');
}
async function loadKicadCliStatus(){
 try{kicadCliInfo=await fetch('/api/kicad-cli-status').then(r=>r.json());$('kicadNativeStatus').textContent=kicadCliInfo.available?`KiCad CLI شناسایی شد: ${kicadCliInfo.version||kicadCliInfo.path}\nDRC بومی روی فایل برد تولیدشده قابل اجراست.`:kicadCliInfo.message_fa+'\nراهنما: '+kicadCliInfo.docs_url;$('kicadNativeStatus').className='coach '+(kicadCliInfo.available?'ok':'warn')}
 catch(e){$('kicadNativeStatus').textContent='وضعیت KiCad CLI خوانده نشد: '+e.message}
}
async function runNativeKicadDrc(){
 $('pcbNativeDrc').disabled=true;$('kicadNativeStatus').textContent='در حال ساخت فایل برد و اجرای DRC بومی KiCad...';
 try{const r=await post('/api/kicad-native-drc',pcbPayload());
  if(!r.available){$('kicadNativeStatus').textContent=r.message_fa+'\nKiCad را نصب کنید یا kicad-cli.exe را به PATH اضافه کنید. راهنما: '+r.docs_url;return}
  if(!r.executed){$('kicadNativeStatus').textContent=r.message_fa+'\n'+(r.stderr||'');return}
  const pre=r.preflight_drc||{};$('kicadNativeStatus').textContent=`${r.message_fa}\nتعداد تخلف‌های گزارش‌شده: ${r.violation_count??'نامشخص'} | کد خروج: ${r.return_code}\nپیش‌بررسی داخلی: ${pre.blocking_count??'—'} خطای مسدودکننده.\nمجوز تولید: خیر؛ تأییدهای مهندسی دیگر همچنان لازم‌اند.`;
  if(r.report_json)dl('Behzad_KiCad_Native_DRC.json',JSON.stringify(r.report_json,null,2),'application/json');else if(r.report_text)dl('Behzad_KiCad_Native_DRC.txt',r.report_text,'text/plain');
  if(r.stderr)$('kicadNativeStatus').textContent+='\n'+r.stderr.slice(-1800);
 }catch(e){$('kicadNativeStatus').textContent='خطا در اجرای DRC بومی: '+e.message}
 finally{$('pcbNativeDrc').disabled=false}
}
function pcbTransform(c,d){const W=c.width,H=c.height,scale=Math.min((W-70)/d.width_mm,(H-70)/d.height_mm);return {scale,ox:(W-d.width_mm*scale)/2,oy:(H-d.height_mm*scale)/2}}
function drawPCB2D(){
 const c=$('pcbCanvas');if(!c||!pcbDesign)return;const ctx=c.getContext('2d'),d=pcbDesign,W=c.width,H=c.height,t=pcbTransform(c,d);ctx.clearRect(0,0,W,H);ctx.fillStyle='#081522';ctx.fillRect(0,0,W,H);
 ctx.fillStyle='#17634f';ctx.strokeStyle='#56a98a';ctx.lineWidth=3;ctx.fillRect(t.ox,t.oy,d.width_mm*t.scale,d.height_mm*t.scale);ctx.strokeRect(t.ox,t.oy,d.width_mm*t.scale,d.height_mm*t.scale);
 ctx.strokeStyle='rgba(190,220,210,.16)';ctx.lineWidth=1;for(let x=10;x<d.width_mm;x+=10){ctx.beginPath();ctx.moveTo(t.ox+x*t.scale,t.oy);ctx.lineTo(t.ox+x*t.scale,t.oy+d.height_mm*t.scale);ctx.stroke()}for(let y=10;y<d.height_mm;y+=10){ctx.beginPath();ctx.moveTo(t.ox,t.oy+y*t.scale);ctx.lineTo(t.ox+d.width_mm*t.scale,t.oy+y*t.scale);ctx.stroke()}
 for(const r of d.routes){const pts=r.points;if(pts.length<2)continue;ctx.beginPath();ctx.strokeStyle=r.layer===0?'#f0a36b':'#67c8e8';ctx.lineWidth=Math.max(2,r.width_mm*t.scale);ctx.lineCap='round';ctx.lineJoin='round';ctx.setLineDash(r.layer===0?[]:[7,4]);pts.forEach((p,i)=>{const x=t.ox+p[0]*t.scale,y=t.oy+p[1]*t.scale;if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y)});ctx.stroke()}ctx.setLineDash([]);
 for(const p of d.pads){const x=t.ox+p.x_mm*t.scale,y=t.oy+p.y_mm*t.scale,r=p.pad_mm*t.scale/2;ctx.beginPath();ctx.fillStyle=p.net==='N1'?'#f3c477':'#d99b4c';ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.beginPath();ctx.fillStyle='#183044';ctx.arc(x,y,Math.max(2,p.drill_mm*t.scale/2),0,Math.PI*2);ctx.fill();ctx.fillStyle='#fff0c7';ctx.font='9px Tahoma';ctx.textAlign='center';ctx.fillText(String(p.physical_pin||''),x+6,y-6)}
 for(const [id,pos] of Object.entries(d.placements)){const fp=d.footprints[id];let bw=fp.body_w,bh=fp.body_h;if(Math.round(pos.rotation_deg)%180){[bw,bh]=[bh,bw]}const x=t.ox+pos.x_mm*t.scale,y=t.oy+pos.y_mm*t.scale;ctx.save();ctx.translate(x,y);ctx.rotate(-pos.rotation_deg*Math.PI/180);ctx.fillStyle=id===pcbDrag?.id?'#e1bd73':'#1b2b3c';ctx.strokeStyle='#a5bdc9';ctx.lineWidth=2;ctx.fillRect(-bw*t.scale/2,-bh*t.scale/2,bw*t.scale,bh*t.scale);ctx.strokeRect(-bw*t.scale/2,-bh*t.scale/2,bw*t.scale,bh*t.scale);ctx.fillStyle='#f3f6f7';ctx.font='bold 12px Tahoma';ctx.textAlign='center';ctx.direction='rtl';ctx.fillText(id,0,-2);ctx.font='9px Tahoma';ctx.fillStyle='#c9e2dc';ctx.fillText((lastPcbProject?.parts||[]).find(x=>x.id===id)?(window.findPart((lastPcbProject.parts||[]).find(x=>x.id===id).type)?.name_fa||'قطعه'): 'قطعه',0,11);ctx.font='8px Tahoma';ctx.fillStyle='#9dc4d3';ctx.fillText(fp.package_name||'بسته عمومی',0,22);ctx.restore()}
 ctx.fillStyle='#d5e4e9';ctx.font='12px Tahoma';ctx.textAlign='left';ctx.fillText(`${d.width_mm} × ${d.height_mm} mm | ${d.routes.length} مسیر`,16,H-14);
}
function issueText(d){const base=(d.issues||[]).map(x=>`${x.level==='block'?'⛔':'⚠'} ${x.message}`);const drc=d.preflight_drc;if(drc){base.push(`\nپیش‌بررسی DRC: ${drc.status_fa} | خطاهای مسدودکننده: ${drc.blocking_count} | هشدارها: ${drc.warning_count}`);for(const x of (drc.issues||[]))base.push(`${x.level==='block'?'⛔':'⚠'} ${x.message}`);base.push(drc.note_fa||'')}if(!base.length)return 'در پیش‌بررسی اولیه خطایی گزارش نشد؛ DRC بومی KiCad هنوز باید اجرا شود.';return base.join('\n')}
async function runPCB(){
 const currentSnapshot=currentInputSnapshot();
 $('pcbAuto').disabled=true;$('pcbStatus').textContent='در حال تبدیل شماتیک به footprint، محاسبه گره‌ها و مسیریابی دو لایه...';
 try{const payload=pcbPayload();lastPcbProject=JSON.parse(JSON.stringify(payload.project));pcbOptions=payload.options;pcbDesign=await post('/api/pcb-design',payload);pcbOptions.placements=JSON.parse(JSON.stringify(pcbDesign.placements));drawPCB2D();refreshCADParts();for(const p of lastPcbProject.parts){if(p.cad_model)meshFor(p.cad_model.id).then(drawAssembly).catch(()=>{})}drawAssembly();renderPCBNetInputs(currentSnapshot);
 const d=pcbDesign;const pre=d.preflight_drc;$('pcbStatus').textContent=`چیدمان ساخته شد. پدها: ${d.pads.length} | شاخه‌های مسیر: ${d.routes.length} | شبکه‌های مسیریابی‌شده: ${d.routed_net_count}/${d.total_net_count} | شبکه‌های بدون مسیر: ${d.unrouted_nets.length}.\n${d.routing_complete?'مسیریابی الگوریتم کامل است.':'مسیریابی کامل نیست؛ جانمایی/اندازه برد را تغییر دهید.'}\nپیش‌بررسی DRC: ${pre?.blocking_count??'—'} خطای مسدودکننده و ${pre?.warning_count??'—'} هشدار.`;
 $('pcbIssues').textContent=issueText(d)+'\n\n'+d.note;$('assemblyStatus').textContent=`${Object.keys(d.placements).length} قطعه | ${d.pads.length} پد | ${d.routes.length} مسیر`;
 }catch(e){$('pcbStatus').textContent='خطا: '+e.message;$('pcbIssues').textContent=e.message}finally{$('pcbAuto').disabled=false}
}
function boardCoords(evt){const c=$('pcbCanvas'),r=c.getBoundingClientRect(),x=(evt.clientX-r.left)*c.width/r.width,y=(evt.clientY-r.top)*c.height/r.height,t=pcbTransform(c,pcbDesign);return {x:(x-t.ox)/t.scale,y:(y-t.oy)/t.scale}}
function drawAssembly(){
 const c=$('pcb3dCanvas');if(!c||!pcbDesign)return;const ctx=c.getContext('2d'),d=pcbDesign,W=c.width,H=c.height;ctx.clearRect(0,0,W,H);ctx.fillStyle='#081522';ctx.fillRect(0,0,W,H);
 const ca=Math.cos(assemblyYaw),sa=Math.sin(assemblyYaw),scale=Math.min(2.5,Math.min((W-170)/(d.width_mm+d.height_mm),(H-180)/(d.width_mm+d.height_mm)*1.5));
 const project=(x,y,z=0)=>{const X=x-d.width_mm/2,Y=y-d.height_mm/2,rx=X*ca-Y*sa,ry=X*sa+Y*ca;return {x:W/2+(rx-ry)*scale*.72,y:H/2+(rx+ry)*scale*.36-z*scale*.9}};
 const poly=(pts,fill,stroke='#234b40',lw=1.2)=>{ctx.beginPath();pts.forEach((p,i)=>{const q=project(...p);if(i===0)ctx.moveTo(q.x,q.y);else ctx.lineTo(q.x,q.y)});ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=lw;ctx.stroke()}};
 const line=(a,b,color='#c5d0d5',width=2)=>{const A=project(...a),B=project(...b);ctx.beginPath();ctx.moveTo(A.x,A.y);ctx.lineTo(B.x,B.y);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke()};
 const ellipse=(x,y,z,rx,ry,fill,stroke='#9aabb5')=>{const pts=[];for(let i=0;i<32;i++){const a=i*Math.PI*2/32;pts.push([x+rx*Math.cos(a),y+ry*Math.sin(a),z])}poly(pts,fill,stroke,1)};
 const local=(pos,rot,x,y,z)=>{const X=x*Math.cos(rot)-y*Math.sin(rot),Y=x*Math.sin(rot)+y*Math.cos(rot);return [pos.x_mm+X,pos.y_mm+Y,z]};
 function prism(pos,bw,bh,z0,z1,rot,color,shape='rect'){
  let pts;
  if(shape==='rounded')pts=[[-bw/2+.6,-bh/2], [bw/2-.6,-bh/2],[bw/2,-bh/2+.6],[bw/2,bh/2-.6],[bw/2-.6,bh/2],[-bw/2+.6,bh/2],[-bw/2,bh/2-.6],[-bw/2,-bh/2+.6]];
  else pts=[[-bw/2,-bh/2],[bw/2,-bh/2],[bw/2,bh/2],[-bw/2,bh/2]];
  const base=pts.map(q=>local(pos,rot,q[0],q[1],z0)),top=pts.map(q=>local(pos,rot,q[0],q[1],z1));
  for(let i=0;i<base.length;i++){const j=(i+1)%base.length;poly([base[i],base[j],top[j],top[i]],shade(color,-22));}
  poly(top,color,'#9fb5c4',1.3);return {base,top};
 }
 const corners=[[0,0],[d.width_mm,0],[d.width_mm,d.height_mm],[0,d.height_mm]],top=corners.map(p=>[p[0],p[1],2]),bottom=corners.map(p=>[p[0],p[1],0]);
 poly([bottom[0],bottom[1],top[1],top[0]],'#104338');poly([bottom[1],bottom[2],top[2],top[1]],'#0c3a31');poly(top,'#17634f','#64ad8d');
 // Copper routes on both sides; physical package pin numbering is shown on the top pads.
 for(const r of d.routes){const pts=r.points;if(pts.length<2)continue;ctx.beginPath();ctx.strokeStyle=r.layer===0?'#e8a45f':'#65c5df';ctx.lineWidth=Math.max(2,r.width_mm*scale*.8);ctx.lineCap='round';pts.forEach((p,i)=>{const q=project(p[0],p[1],r.layer===0?2.12:2.08);if(i===0)ctx.moveTo(q.x,q.y);else ctx.lineTo(q.x,q.y)});ctx.stroke()}
 for(const p of d.pads){const q=project(p.x_mm,p.y_mm,2.18),r=Math.max(3,p.pad_mm*scale*.48);ctx.beginPath();ctx.fillStyle=p.net==='N1'?'#f3c477':'#d99b4c';ctx.arc(q.x,q.y,r,0,Math.PI*2);ctx.fill();ctx.beginPath();ctx.fillStyle='#102536';ctx.arc(q.x,q.y,Math.max(1.7,p.drill_mm*scale*.38),0,Math.PI*2);ctx.fill();ctx.fillStyle='#fff0c7';ctx.font='9px Tahoma';ctx.textAlign='center';ctx.fillText(String(p.physical_pin||''),q.x+7,q.y-7)}
 for(const [id,pos] of Object.entries(d.placements)){
  const fp=d.footprints[id],part=(lastPcbProject?.parts||[]).find(x=>x.id===id),type=part?.type||'',shape=fp.shape||'generic';
  const bw=Number(fp.body_w)||7,bh=Number(fp.body_h)||5,h=Number(fp.body_height_mm)||4,z0=2.2,rot=pos.rotation_deg*Math.PI/180,z1=z0+h;
  const pads=d.pads.filter(p=>p.ref===id);
  const bind=part?.cad_model,mesh=bind&&bind.package_id===fp.id?cadMeshes.get(bind.id):null;
  if(mesh){const a=(bind.rz||0)*Math.PI/180;const tr=v=>{const x=v[0]*Math.cos(a)-v[1]*Math.sin(a)+(bind.x||0),y=v[0]*Math.sin(a)+v[1]*Math.cos(a)+(bind.y||0);return local(pos,rot,x,-y,2+v[2]+(bind.z||0))};renderCADTriangles(ctx,mesh,tr,project,v=>(v[0]-d.width_mm/2)*(ca+sa)+(v[1]-d.height_mm/2)*(ca-sa)+v[2]*.8);const q=project(pos.x_mm,pos.y_mm,2+mesh.bounds_mm[1][2]+(bind.z||0)+2);ctx.fillStyle='#b9e6d9';ctx.font='11px Tahoma';ctx.textAlign='center';ctx.fillText(id+' · STEP',q.x,q.y);continue}
  // Leads are drawn from each physical pad, retaining the package's physical numbering.
  for(const pad of pads){if(['do35','axial'].includes(shape))continue;line([pad.x_mm,pad.y_mm,2.15],[pad.x_mm,pad.y_mm,-2.0],'#c4cbd0',Math.max(1.4,(fp.lead_width_mm||.5)*scale*.45))}
  let body='#26394a';if(type==='resistor')body='#c59a52';else if(type==='capacitor'||type==='electrolytic'||type==='filmcap')body='#315d8a';else if(type.includes('led'))body='#8c3439';else if(type==='bjt'||type==='pnp'||type==='mosfet'||type==='pmosfet')body='#202a32';else if(type==='coil'||type==='inductor')body='#9a6b39';else if(type==='battery'||type==='dc')body='#b58d2b';else if(type==='buzzer')body='#3b4651';
  if(shape==='do35'||shape==='do41'||shape==='axial'){
    const left=local(pos,rot,-bw/2,0,z0+h*.5),right=local(pos,rot,bw/2,0,z0+h*.5);
    for(const pad of pads){const q=[pad.x_mm,pad.y_mm,z0+h*.5];const nearer=Math.hypot(q[0]-left[0],q[1]-left[1])<Math.hypot(q[0]-right[0],q[1]-right[1])?left:right;line(q,nearer,'#bfc9ce',Math.max(1.2,(fp.lead_width_mm||.45)*scale*.5))}
    line(left,right,shape==='do41'?'#3d4145':shape==='do35'?'#c98662':'#c6a15c',Math.max(4,h*scale*.55));
    if(shape==='do35'||shape==='do41'||type==='diode'||type==='diode4007'||type==='zener'||type==='schottky'){
      const kLogical=fp.cathode_band_logical_pin??1,kPhysical=(fp.physical_to_logical||[]).indexOf(kLogical),bandX=kPhysical===0?-bw*.30:bw*.30;const band=local(pos,rot,bandX,0,z0+h*.5);const q=project(...band);ctx.beginPath();ctx.arc(q.x,q.y,Math.max(2,h*scale*.30),0,Math.PI*2);ctx.fillStyle='#20242b';ctx.fill();
    }else{
      for(const f of [-.22,-.06,.12,.27]){const q=local(pos,rot,bw*f,0,z0+h*.5),v=project(...q);ctx.beginPath();ctx.arc(v.x,v.y,Math.max(1.5,h*scale*.22),0,Math.PI*2);ctx.fillStyle=['#7b392f','#d4b14e','#9a4e36','#6d5031'][Math.round((f+.22)/.16)]||'#8a5638';ctx.fill()}
    }
  }else if(shape==='led5'){
    const r=bw/2;ellipse(pos.x_mm,pos.y_mm,z0,r,r,'#a8aeb5','#d7e0e6');
    ellipse(pos.x_mm,pos.y_mm,z1,r*.92,r*.92,part?.type==='ledblue'?'#438fd4':'#d75b65','#f3c8c8');
    const q=project(pos.x_mm,pos.y_mm,z1);ctx.beginPath();ctx.ellipse(q.x,q.y,Math.max(3,r*scale*.75),Math.max(2,r*scale*.35),0,0,Math.PI*2);ctx.fillStyle=part?.type==='ledblue'?'#6dbfff':'#ff9da3';ctx.fill();
  }else if(shape==='radial_cap'){
    ellipse(pos.x_mm,pos.y_mm,z0,bw*.5,bh*.5,'#1d4b83','#8ab1d1');
    const q=project(pos.x_mm,pos.y_mm,z1);ctx.beginPath();ctx.ellipse(q.x,q.y,bw*scale*.36,bh*scale*.24,0,0,Math.PI*2);ctx.fillStyle='#9caeb9';ctx.fill();ctx.strokeStyle='#e2edf2';ctx.stroke();
    const stripe=local(pos,rot,bw*.28,0,z1);const v=project(...stripe);ctx.fillStyle='#d5dce1';ctx.fillRect(v.x-2,v.y-7,4,14);
  }else if(shape==='to220'){
    const mainH=Math.min(7,h*.48);prism(pos,bw,bh,z0,z0+mainH,rot,'#202a32','rounded');
    const tabH=Math.max(3,h-mainH);prism(pos,bw*.96,bh*.98,z0+mainH,z1,rot,'#9ca8af','rounded');
    const hole=local(pos,rot,0,0,z1+.02),hq=project(...hole);ctx.beginPath();ctx.ellipse(hq.x,hq.y,Math.max(3,1.8*scale*.55),Math.max(2,1.8*scale*.3),0,0,Math.PI*2);ctx.fillStyle='#152332';ctx.fill();ctx.strokeStyle='#d4dde2';ctx.stroke();
  }else if(shape==='dip'){
    prism(pos,bw,bh,z0,z1,rot,'#202832','rounded');
    const notch=local(pos,rot,0,bh/2,z1+.02),nq=project(...notch);ctx.beginPath();ctx.ellipse(nq.x,nq.y,Math.max(4,bw*scale*.10),Math.max(2,bw*scale*.045),0,Math.PI,Math.PI*2);ctx.strokeStyle='#7f929f';ctx.lineWidth=2;ctx.stroke();
    const mark=local(pos,rot,-bw*.34,bh*.34,z1+.03),mq=project(...mark);ctx.beginPath();ctx.arc(mq.x,mq.y,3,0,Math.PI*2);ctx.fillStyle='#e8e2c7';ctx.fill();
  }else if(shape==='to92'){
    prism(pos,bw,bh,z0,z1,rot,'#202832','rounded');
    const face=local(pos,rot,0,bh*.48,z1+.02),fq=project(...face);ctx.beginPath();ctx.ellipse(fq.x,fq.y,Math.max(3,bw*scale*.18),Math.max(2,bw*scale*.07),0,0,Math.PI*2);ctx.fillStyle='#111b25';ctx.fill();
  }else if(shape==='terminal'){
    prism(pos,bw,bh,z0,z1,rot,'#236c54','rounded');
    for(const pad of pads){const q=project(pad.x_mm,pad.y_mm,z1+.03);ctx.beginPath();ctx.arc(q.x,q.y,Math.max(2,scale*.65),0,Math.PI*2);ctx.fillStyle='#c9a15c';ctx.fill()}
  }else{
    prism(pos,bw,bh,z0,z1,rot,body,'rounded');
  }
  const label=project(pos.x_mm,pos.y_mm,z1+1.6);ctx.fillStyle='#f3f7fa';ctx.font='bold 12px Tahoma';ctx.textAlign='center';ctx.direction='rtl';ctx.fillText(id,label.x,label.y-8);ctx.font='9px Tahoma';ctx.fillStyle='#d2e8e1';ctx.fillText(window.findPart(type)?.name_fa||'قطعه',label.x,label.y+5);
  ctx.font='8px Tahoma';ctx.fillStyle='#a9c4d2';ctx.fillText(fp.package_name||'بسته عمومی',label.x,label.y+16);if(fp.tab_name_fa){ctx.fillStyle='#d5dde2';ctx.fillText(fp.tab_name_fa,label.x,label.y+27)}
 }
 ctx.fillStyle='#c8dce6';ctx.font='13px Tahoma';ctx.textAlign='left';ctx.fillText('مونتاژ سه‌بعدی | مدل STEP واردشده یا هندسه آموزشی بسته',18,H-18);
}

function shade(hex,delta){const n=parseInt(hex.slice(1),16),r=Math.max(0,Math.min(255,(n>>16)+delta)),g=Math.max(0,Math.min(255,((n>>8)&255)+delta)),b=Math.max(0,Math.min(255,(n&255)+delta));return '#'+(r<<16|g<<8|b).toString(16).padStart(6,'0')}
async function exportPCB(){
 if(!boardCurrent())return
 $('pcbExport').disabled=true;$('pcbStatus').textContent='در حال تولید Gerber، Drill، BOM و مختصات قطعات...';
 try{const payload={project:lastPcbProject,options:pcbOptions};const r=await post('/api/pcb-export',payload);const raw=atob(r.data_b64),bytes=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);dl(r.filename,bytes,'application/zip');$('pcbStatus').textContent=`بسته خروجی ساخته شد. تکمیل مسیریابی: ${r.routing_complete?'بله':'خیر'}؛ تأیید ساخت: خیر. فایل‌ها را قبل از ساخت در KiCad بازبینی کنید.`}
 catch(e){$('pcbStatus').textContent='خطا در خروجی: '+e.message}finally{$('pcbExport').disabled=false}
}

async function exportKiCad(){
 if(!boardCurrent())return
 $('pcbExportKicad').disabled=true;$('pcbStatus').textContent='در حال ساخت فایل بومی KiCad، قواعد DRC و گزارش پیش‌بررسی...';
 try{const r=await post('/api/kicad-export',{project:lastPcbProject,options:pcbOptions});const raw=atob(r.data_b64),bytes=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);dl(r.filename,bytes,'application/zip');const d=r.preflight_drc;$('pcbStatus').textContent=`بسته KiCad ساخته شد. پیش‌بررسی: ${d?.blocking_count??'—'} خطای مسدودکننده، ${d?.warning_count??'—'} هشدار. تأیید ساخت: خیر؛ فایل را در KiCad باز و DRC بومی را اجرا کنید.`;$('pcbIssues').textContent=issueText({...pcbDesign,preflight_drc:d});}
 catch(e){$('pcbStatus').textContent='خطا در خروجی KiCad: '+e.message}finally{$('pcbExportKicad').disabled=false}
}
async function runPackageAudit(){
 $('packageAuditResult').textContent='در حال تطبیق پایه‌های منطقی شماتیک با شماره پایه‌های فیزیکی بسته...';
 try{const r=await post('/api/package-audit',app().getProject());const lines=[];
  for(const part of r.parts){lines.push(`${part.component_name_fa} ${part.ref} — ${part.package_name_fa} (${part.verified&&part.pinout_verified?'دیتاشیت‌محور':'عمومی / نیازمند بررسی'})`);if(part.pin_number_kind==='footprint_terminal')lines.push('  توجه: شماره‌های ۱ و ۲، شماره ترمینال فوت‌پرینت هستند و شماره‌گذاری سازنده نیستند.');
   for(const pin of part.pin_rows){lines.push(`  پایه فیزیکی ${pin.physical_pin} (${pin.physical_name_fa}) ← ${pin.logical_name_fa}${pin.connected_to.length?' ← '+pin.connected_to.join('، '):' — بدون اتصال'}`)}
   for(const aux of (part.auxiliary_contacts||[]))lines.push(`  تماس کمکی فیزیکی ${aux.physical_pin}: ${aux.physical_name_fa} ← ${aux.logical_name_fa}`);
   if(part.source_note_fa)lines.push(`  یادداشت بسته: ${part.source_note_fa}`);if(part.source)lines.push(`  منبع: ${part.source}`);if(part.caveat_fa)lines.push(`  احتیاط: ${part.caveat_fa}`);
   for(const issue of part.issues)lines.push(`  ⚠ ${issue.message}`);
  }
  $('packageAuditResult').textContent=`بسته‌های دارای پین‌مپ تأییدشده: ${r.verified_profiles} | عمومی یا تأییدنشده: ${r.unverified_profiles}

${lines.join('\n')}

${r.note}`;
 }catch(e){$('packageAuditResult').textContent='خطا: '+e.message}
}
function bindPCB(){
 $('packageAudit').onclick=runPackageAudit;$('pcbAuto').onclick=runPCB;$('pcbCheck').onclick=runPCB;$('pcbExport').onclick=exportPCB;$('pcbExportKicad').onclick=exportKiCad;$('pcbNativeDrc').onclick=runNativeKicadDrc;$('pcbEngineeringRun').onclick=analyzePCBTraces;$('pcbEngineeringCsv').onclick=exportPCBEngineeringCsv;
 const c=$('pcbCanvas');c.addEventListener('pointerdown',e=>{if(!pcbDesign)return;const q=boardCoords(e);let hit=null;for(const [id,p] of Object.entries(pcbDesign.placements)){const fp=pcbDesign.footprints[id],rot=Math.round(p.rotation_deg)%180,bw=rot?fp.body_h:fp.body_w,bh=rot?fp.body_w:fp.body_h;if(Math.abs(q.x-p.x_mm)<=bw/2+1&&Math.abs(q.y-p.y_mm)<=bh/2+1){hit=id;break}}if(!hit)return;pcbDrag={id:hit};c.setPointerCapture(e.pointerId)});
 c.addEventListener('pointermove',e=>{if(!pcbDrag||!pcbDesign)return;const q=boardCoords(e),p=pcbDesign.placements[pcbDrag.id];p.x_mm=Math.max(3,Math.min(pcbDesign.width_mm-3,q.x));p.y_mm=Math.max(3,Math.min(pcbDesign.height_mm-3,q.y));drawPCB2D();drawAssembly()});
 c.addEventListener('pointerup',()=>{if(pcbDrag){pcbDrag=null;runPCB()}});c.addEventListener('pointercancel',()=>{pcbDrag=null});
 $('pcbWidth').onchange=()=>{pcbDesign=null};$('pcbHeight').onchange=()=>{pcbDesign=null};
 $('assemblyReset').onclick=()=>{assemblyYaw=.62;drawAssembly()};const a=$('pcb3dCanvas');a.addEventListener('pointerdown',e=>{assemblyDrag={x:e.clientX,y:e.clientY};a.setPointerCapture(e.pointerId)});a.addEventListener('pointermove',e=>{if(!assemblyDrag)return;assemblyYaw+=(e.clientX-assemblyDrag.x)*.008;assemblyDrag={x:e.clientX,y:e.clientY};drawAssembly()});a.addEventListener('pointerup',()=>assemblyDrag=null);a.addEventListener('pointercancel',()=>assemblyDrag=null);
}
function init(){
 if(initialized)return;initialized=true;
 loadKicadCliStatus();loadPhysicsMaterials();$('cpRun').onclick=runCoil;$('cpUse').onclick=useCoil;$('vmRun').onclick=runMulti;$('vmCsv').onclick=csvMulti;$('paRun').onclick=runPIAdv;$('paCsv').onclick=csvPI;bindPCB();bindCAD();
 $('cpGeometry').onchange=()=>{const flat=$('cpGeometry').value==='flat';$('cpDin').parentElement.hidden=!flat;$('cpDout').parentElement.hidden=!flat;$('cpDiameter').parentElement.hidden=flat;$('cpLength').parentElement.hidden=flat};
 runCoil();
}
window.addEventListener('behzad-project-updated',()=>{if(!pcbDesign||!lastPcbProject)return;const p=app().getProject();if(circuitKey(p)!==circuitKey(lastPcbProject)){ $('pcbStatus').textContent='شماتیک تغییر کرده است؛ پیش از خروجی دوباره چیدمان بسازید.';return}lastPcbProject=JSON.parse(JSON.stringify(p));for(const part of p.parts)if(part.cad_model)meshFor(part.cad_model.id).then(drawAssembly).catch(()=>{});drawAssembly();});
window.addEventListener('behzad-ready',init,{once:true});
if(app())init();
window.BehzadBoard={snapshot:()=>boardCurrent()?{design:JSON.parse(JSON.stringify(pcbDesign)),options:JSON.parse(JSON.stringify(pcbOptions))}:null};
})();

