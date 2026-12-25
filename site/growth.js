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
  // Keep a single optional search on this browser. Never store campaign tags.
  const results = document.querySelector('#jobs #list');
  if (results) {
    const key = 'aitjb.savedSearch.v1';
    const bar = document.createElement('div');
    bar.className='tools';
    bar.innerHTML=`<button type="button" class="tog">Save search on device</button>
      <button type="button" class="tog">Share search</button>
      <a class="tog" style="display:inline-flex;align-items:center">Open saved search</a>
      <button type="button" class="copy-role">Remove saved search</button>
      <span role="status" class="note" style="align-self:center;margin:0;overflow-wrap:anywhere"></span>`;
    results.before(bar);
    const [save,share,open,remove,status]=bar.children;
    const clean = query => {
      const values = new URLSearchParams(query);
      const out = new URLSearchParams();
      for (const name of ['q','c','plat','where','sort','new']) {
        if(values.get(name)) out.set(name,values.get(name));
      }
      return out.toString();
    };
    const linkFor = query => '/'+(query?'?'+query:'')+'#jobs';
    let saved='';
    try { saved=clean(localStorage.getItem(key)||''); } catch {}
    function update() {
      const current=clean(location.search);
      open.style.display=saved?'inline-flex':'none';
      remove.style.display=saved?'':'none';
      open.href=linkFor(saved);
      save.disabled=!current || saved===current;
      save.style.display=current?'':'none';
      save.textContent=!saved?'Save search on device':saved===current?'Saved on device':'Replace saved search';
      share.textContent=current?'Share search':'Share job board';
      status.textContent='';
    }
    save.onclick=()=>{
      const current=clean(location.search);
      if(!current) return;
      try {
        localStorage.setItem(key,current);
        saved=current;
        update();
        status.textContent='Saved in this browser. Return here to see updated results.';
      } catch { status.textContent='Storage unavailable. Bookmark this page instead.'; }
    };
    remove.onclick=()=>{
      try {
        localStorage.removeItem(key);
        saved='';
        update();
        status.textContent='Saved search removed.';
      } catch { status.textContent='Could not access browser storage.'; }
    };
    share.onclick=async()=>{
      const query=new URLSearchParams(clean(location.search));
      query.set('utm_source','social');
      const url=location.origin+linkFor(query.toString());
      if(navigator.share) {
        try { await navigator.share({title:'AI Training Job Board',url}); return; }
        catch(err) { if(err.name==='AbortError') return; }
      }
      try {
        await navigator.clipboard.writeText(url);
        status.textContent='Link copied. It includes your search filters.';
      } catch { window.prompt('Copy this link with your search filters',url); }
    };
    new MutationObserver(update).observe(document.querySelector('#count'),{childList:true});
    update();
  }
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
