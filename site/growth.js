(() => {
  const api = '/api/board';
  const params = new URLSearchParams(location.search);
  const known = ['linkedin','facebook','instagram','tiktok','reddit','youtube','google','telegram','newsletter','social','x'];
  const host = (document.referrer && new URL(document.referrer).hostname) || "";
  const source = known.find(s => s === params.get('utm_source')) ||
    known.find(s => host === s+'.com' || host.endsWith('.'+s+'.com')) || (host?'other':'direct');
  const post = data => fetch(api, {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(data),keepalive:true});
  document.addEventListener('click', async event => {
    const link = event.target.closest('a[data-company]');
    if (link) post({action:'click',company:link.dataset.company,source}).catch(()=>{});
    const btn = event.target.closest('.copy-role');
    if (!btn) return;
    const title = btn.closest('article,tr').querySelector('h3,strong').textContent;
    try {
      await navigator.clipboard.writeText(title);
      btn.textContent='Copied!';
      setTimeout(()=>btn.textContent='Copy title',2000);
    } catch { window.prompt('Copy this job title',title); }
  });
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
