/* Display-only English preview; solver inputs and API values stay unchanged. */
(() => {
  const en = new URLSearchParams(location.search).get('lang') === 'en';
  const dict = window.MetalEnglish || {};
  const has = s => /[\u0600-\u06ff]/.test(s);
  function tr(s) {
    if (typeof s !== 'string' || !has(s)) return s;
    const t=s.trim();
    if (Object.prototype.hasOwnProperty.call(dict,t)) return s.replace(t,dict[t]);
    // Only translate explicitly delimited display fragments, not arbitrary words in data.
    const issues=t.match(/^(\d+) مانع · (\d+) هشدار · (\d+) نکته$/);if(issues)return `${issues[1]} blockers · ${issues[2]} warnings · ${issues[3]} notes`;
    if (t.includes(' · ')) return s.replace(t,t.split(' · ').map(tr).join(' · '));
    if (t.includes('\n')) return s.replace(t,t.split('\n').map(tr).join('\n'));
    const m=t.match(/^(نامزد|خطا|چراغ|بیزر):\s*(.*)$/);
    if(m) return s.replace(t,({نامزد:'Candidate',خطا:'Error',چراغ:'Lamp',بیزر:'Buzzer'})[m[1]]+': '+tr(m[2]));
    const count=t.match(/^(\d+) نوع قطعه$/);if(count)return count[1]+' component types';
    const score=t.match(/^خطا\s+([\d.]+)$/);if(score)return 'Error '+score[1];
    return s;
  }
  window.MetalLocale={lang:en?'en':'fa',t:s=>en?tr(s):s};
  const switcher=document.createElement('a');switcher.id='languageSwitch';switcher.className='lang-switch';switcher.href='index.html?lang='+(en?'fa':'en');switcher.target='_blank';switcher.rel='noopener';switcher.textContent=en?'فارسی ↗':'English preview ↗';
  document.querySelector('header .actions').append(switcher);
  if(!en)return;
  document.documentElement.lang='en';document.documentElement.dir='ltr';
  const notice=document.createElement('div');notice.className='locale-notice';notice.textContent='English interface preview · Some live reports, schematic labels, tutorials and exports retain Persian. Language links open a separate session; save your project before switching.';document.querySelector('.notice').after(notice);
  const attrs=['title','aria-label','placeholder','alt'];
  function visit(node) {
    if(node.nodeType===3){const p=node.parentElement;if(!p||p.closest('script,style,textarea,code,#languageSwitch'))return;const next=tr(node.data);if(next!==node.data){const option=p.closest('option');if(option&&!option.hasAttribute('value'))option.value=option.value;node.data=next;}return;}
    if(node.nodeType!==1)return;
    if(node.matches('script,style,textarea,code,#languageSwitch'))return;
    if(node.tagName==='DIALOG' && node.dir!=='ltr')node.dir='ltr';
    for(const a of attrs){const v=node.getAttribute(a);if(v){const next=tr(v);if(v!==next)node.setAttribute(a,next);}}
    for(const child of node.childNodes)visit(child);
  }
  visit(document.documentElement);
  new MutationObserver(records=>{for(const r of records){if(r.type==='characterData'||r.type==='attributes')visit(r.target);else for(const n of r.addedNodes)visit(n);}}).observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:attrs});
})();
