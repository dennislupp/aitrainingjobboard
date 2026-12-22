(() => {
  const api = '/api/board';
  const params = new URLSearchParams(location.search);
  const known = ['linkedin','facebook','instagram','tiktok','reddit','youtube','google','bing','telegram','newsletter','email','social','x','direct','other'];
  const read = (storage,key) => {try{return window[storage].getItem(key)}catch{return null}};
  const write = (storage,key,value) => {try{window[storage].setItem(key,value)}catch{}};
  const marker=params.get('internal');
  if(marker==='1'||marker==='0') write('localStorage','atjb-internal',marker);
  const internal=marker==='1'||(marker!=='0'&&read('localStorage','atjb-internal')==='1');
  let host='';
  try{host=new URL(document.referrer).hostname.toLowerCase()}catch{}
  const tagged=known.includes(params.get('utm_source'))?params.get('utm_source'):null;
  const sameSite=/^(www\.)?aitrainingjobboard\.com$/.test(host);
  const match=(domain)=>host===domain||host.endsWith('.'+domain);
  const from=match('t.co')?'x':match('t.me')?'telegram':
    /(^|\.)google\.[a-z.]+$/.test(host)?'google':
    known.find(s=>match(s+'.com'))||(host?'other':'direct');
  const previous=read('sessionStorage','atjb-source');
  const source=tagged||(sameSite&&known.includes(previous)?previous:from);
  write('sessionStorage','atjb-source',source);
  const post = data => fetch(api, {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(data),keepalive:true});
  const track=(event,extra={})=>post({action:'traffic',event,source,internal,...extra}).catch(()=>{});
  let seen=false,interacted=false;
  const visible=()=>{if(!seen&&document.visibilityState==='visible'){seen=true;track('pageview')}};
  visible();
  document.addEventListener('visibilitychange',visible);
  const engage=event=>{
    if(!event.isTrusted||document.visibilityState!=='visible') return;
    visible();
    if(interacted) return;
    interacted=true;
    const key='atjb-engagement-'+(internal?'internal':'external');
    // Approximate engaged tab session: one signal per 30-minute window, not a unique person.
    const last=Number(read('sessionStorage',key)||0);
    if(Date.now()-last>=30*60*1000){write('sessionStorage',key,String(Date.now()));track('engaged',{interacted:true})}
  };
  for(const event of ['pointerdown','keydown','touchstart','wheel']) document.addEventListener(event,engage,{passive:true});
  const clickHandler=async event=>{
    engage(event);
    const link = event.target.closest('a[data-company]');
    if (link) track('referral',{company:link.dataset.company,interacted:!!event.isTrusted});
    const btn = event.target.closest('.copy-role');
    if (!btn) return;
    const title = btn.closest('article,tr').querySelector('h3,strong').textContent;
    try {
      await navigator.clipboard.writeText(title);
      btn.textContent='Copied!';
      setTimeout(()=>btn.textContent='Copy title',2000);
    } catch { window.prompt('Copy this job title',title); }
  };
  document.addEventListener('click',clickHandler);
  document.addEventListener('auxclick',event=>{if(event.button===1)clickHandler(event)});
  const form = document.querySelector('#subscribe');
  if (!form) return;
  fetch(api).then(r=>r.json()).then(data=>{
    if(data.enabled) document.querySelector('#alerts').hidden=false;
  }).catch(()=>{});
  form.onsubmit=async e=>{
    e.preventDefault();
    const button=form.querySelector('button'), status=form.querySelector('[role=status]');
    button.disabled=true;
    const prefs=Object.fromEntries(['mField','mWhere','mExp','mHrs'].map(k=>[k,document.getElementById(k).value]));
    try {
      const response=await post({...Object.fromEntries(new FormData(form)),...prefs,action:'subscribe'});
      if(!response.ok) throw Error();
      status.textContent='Check your inbox to confirm your preferences.';
      form.reset();
    } catch {status.textContent='Could not request alerts. Check your details or try again later.';}
    finally {button.disabled=false;}
  };
})();

