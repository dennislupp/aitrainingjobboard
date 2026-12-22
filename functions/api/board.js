const root = 'https://aitrainingjobboard.com';
const ownerOrigin = 'https://ai-training-job-board-control-center.elvenlace2.chatgpt.site';
const companies = ['Mercor','Micro1','Terac','AfterQuery'];
const sources = ['linkedin','facebook','instagram','tiktok','reddit','youtube','google','bing','telegram','newsletter','email','social','x','direct','other'];
const sourceOf = value => sources.includes(value) ? value : 'other';
function trafficClass(request,data){
  if(data.internal===true) return 'internal';
  if(/bot\b|crawler|spider|headlesschrome|curl\/|python-requests|wget\/|facebookexternalhit|slackbot|bytespider|googleother/i.test(request.headers.get('User-Agent')||'')) return 'crawler';
  return data.interacted===true ? 'interaction' : 'unclassified';
}
const day = () => new Date().toISOString().slice(0,10);
const reply = (body,status=200) => new Response(body,{status,headers:{'Cache-Control':'no-store','Referrer-Policy':'no-referrer'}});
const enabled = env => Boolean(env.DB && env.RESEND_KEY && env.FROM && env.MAIL_ADDRESS && env.BOARD_SECRET && env.ALERTS==='on');
const url = (op,token) => root+'/api/board?'+op+'='+token;
async function send(env,to,subject,text,key){
  const res=await fetch('https://api.resend.com/emails',{
    method:'POST',headers:{Authorization:'Bearer '+env.RESEND_KEY,'Content-Type':'application/json','Idempotency-Key':key},
    body:JSON.stringify({from:env.FROM,reply_to:'hello@aitrainingjobboard.com',to:[to],subject,text:text+'\n\nAI Training Job Board\n'+env.MAIL_ADDRESS})
  });
  if(!res.ok) throw Error('Email delivery request failed');
}
export function matches(j,p){
  if(p.mField && j.c!==p.mField) return false;
  if(j.lk!=='g' && !(j.e||(['us','us+'].includes(j.lk)?['USA']:[])).includes(p.mWhere)) return false;
  if(+p.min && (j.f!=='hourly'||!(j.lo>=+p.min))) return false;
  if(j.co==='Mercor' && j.hm && !j.sl) return false;
  if(p.mHrs==='ft' ? !(j.ft||j.h>=30) : (j.ft || j.h>=(+p.mHrs===10?10:+p.mHrs+1))) return false;
  if(p.mExp!=='3' && /physician|attorney|lawyer|surgeon|\bMD\b|PhD|licensed|principal|director|doctor|professor|board.certified/i.test(j.t)) return false;
  if(p.mExp==='1' && /expert|senior|specialist|engineer|scientist|manager|architect|lead|analyst|consultant/i.test(j.t)) return false;
  return true;
}
async function digest(env,sql){
  await sql('DELETE FROM requests WHERE created < ?',Date.now()-86400000).run();
  const response=await env.ASSETS.fetch(root+'/jobs.json');
  const {updated,jobs}=await response.json();
  if(!jobs?.length || updated>day() || !/^\d{4}-\d{2}-\d{2}$/.test(updated)) return reply('Invalid inventory',503);
  const {results}=await sql("SELECT * FROM subscribers WHERE last<? AND (json_extract(prefs,'$.frequency')='daily' OR date(last,'+7 days')<=?) ORDER BY last LIMIT 20",updated,updated).all();
  let sent=0;
  for(const sub of results){
    const p=JSON.parse(sub.prefs);
    if(p.frequency==='weekly' && Date.parse(updated)-Date.parse(sub.last)<604800000) continue;
    const items=jobs.filter(j=>j.fs>sub.last && j.fs<=updated && matches(j,p)).slice(0,10);
    if(items.length){
      const lines=items.map(j=>j.t+' · '+j.co+' · '+j.l+(j.f==='hourly'&&j.lo?' · from $'+j.lo+'/hr':'')+'\n'+root+'/?utm_source=newsletter&q='+encodeURIComponent(j.t)+'#jobs');
      if(!(await sql('SELECT token FROM subscribers WHERE token=?',sub.token).first())) continue;
      await send(env,sub.email,'Your '+p.frequency+' AI training jobs',
        'New listings matching your preferences. Confirm eligibility and rates before applying. We may earn referral rewards.\n\n'+lines.join('\n\n')+'\n\nUnsubscribe: '+url('stop',sub.token),sub.token+'-'+updated);
      sent++;
      await new Promise(done=>setTimeout(done,600));
    }
    await sql('UPDATE subscribers SET last=? WHERE token=?',updated,sub.token).run();
  }
  return reply(JSON.stringify({sent,processed:results.length}));
}
export async function onRequest({request:r,env}){
  const u=new URL(r.url), sql=(q,...args)=>env.DB.prepare(q).bind(...args);
  const cors = r.headers.get('Origin')===ownerOrigin;
  const statsReply = (body,status=200) => new Response(JSON.stringify(body),{status,headers:{
    'Content-Type':'application/json','Cache-Control':'no-store','Referrer-Policy':'no-referrer',
    ...(cors?{'Access-Control-Allow-Origin':ownerOrigin,'Vary':'Origin'}:{})
  }});
  if(r.method==='OPTIONS') return cors ? new Response(null,{status:204,headers:{
    'Access-Control-Allow-Origin':ownerOrigin,'Access-Control-Allow-Methods':'POST, OPTIONS',
    'Access-Control-Allow-Headers':'Authorization, Content-Type','Vary':'Origin','Cache-Control':'no-store'
  }}) : reply('Forbidden',403);
  if(!env.DB && cors) return statsReply({error:'Database unavailable'},503);
  if(!env.DB) return reply('{"enabled":false}',r.method==='GET'?200:503);
  for(const op of ['confirm','stop']){
    const token=u.searchParams.get(op);
    if(!token) continue;
    if(!/^[a-f0-9-]{36}$/.test(token)) return reply('Invalid link',400);
    if(r.method==='GET') return new Response('<meta name="viewport" content="width=device-width"><title>AI Training Job Board</title><form method="post"><button style="font:20px system-ui;padding:1em">'+(op==='stop'?'Unsubscribe':'Confirm my job alerts')+'</button></form>',{headers:{'Content-Type':'text/html','Cache-Control':'no-store','Referrer-Policy':'no-referrer'}});
    if(r.method!=='POST'||r.headers.get('Origin')!==u.origin) return reply('Forbidden',403);
    if(op==='stop'){
      await env.DB.batch([sql('DELETE FROM requests WHERE email IN (SELECT email FROM subscribers WHERE token=?)',token),sql('DELETE FROM subscribers WHERE token=?',token)]);
      return reply('You are unsubscribed.');
    }
    const [insert]=await env.DB.batch([
      sql('INSERT OR REPLACE INTO subscribers SELECT email,?,prefs,? FROM requests WHERE token=? AND created>?',crypto.randomUUID(),day(),token,Date.now()-86400000),
      sql('DELETE FROM requests WHERE token=?',token)]);
    return insert.meta.changes?reply('Job alerts confirmed.'):reply('Expired or already confirmed.',410);
  }
  if(r.method==='GET') return reply(JSON.stringify({enabled:enabled(env)}));
  if(r.method!=='POST'||!r.headers.get('content-type')?.startsWith('application/json')) return reply('Invalid request',400);
  const data=await r.json().catch(()=>null);
  if(!data) return reply('Invalid request',400);
  if(data.action==='stats'){
    if(!env.STATS_KEY||r.headers.get('Authorization')!=='Bearer '+env.STATS_KEY) return statsReply({error:'Forbidden'},403);
    const {results:all}=await sql("SELECT source,company,sum(total) AS clicks FROM clicks WHERE day>=date(?,'-29 days') GROUP BY source,company ORDER BY clicks DESC",day()).all();
    const row=await env.DB.prepare('SELECT count(*) AS count FROM subscribers').first();
    const results=all.filter(row=>companies.includes(row.company));
    const traffic=all.filter(row=>row.company.startsWith('@v2:')).map(row=>{
      const [,event,classification,company]=row.company.split(':');
      return {event,classification,company:company||null,source:row.source,total:row.clicks};
    });
    return statsReply({results,active:row.count,traffic,analyticsVersion:2,windowDays:30,through:day()});
  }
  if(data.action==='digest'){
    if(!enabled(env)||r.headers.get('Authorization')!=='Bearer '+env.BOARD_SECRET) return reply('Forbidden',403);
    return digest(env,sql);
  }
  if(r.headers.get('Origin')!==u.origin) return reply('Forbidden',403);
  // Keep aggregate rows in the existing D1 schema; reserved identifiers keep new metrics distinct from legacy clicks.
  const increment = (company,source) => sql('INSERT INTO clicks(day,company,source) VALUES(?,?,?) ON CONFLICT(day,company,source) DO UPDATE SET total=total+1',day(),company,source).run();
  if(data.action==='traffic' && ['pageview','engaged','referral'].includes(data.event)){
    if(data.event==='referral'&&!companies.includes(data.company)) return reply('Invalid platform',400);
    const classification=trafficClass(r,data);
    if(data.event==='engaged' && classification==='unclassified') return reply('Invalid engagement',400);
    await increment('@v2:'+data.event+':'+classification+(data.event==='referral'?':'+data.company:''),sourceOf(data.source));
    return reply('OK');
  }
  if(data.action==='click' && companies.includes(data.company)){
    const source=sourceOf(data.source);
    await sql('INSERT INTO clicks(day,company,source) VALUES(?,?,?) ON CONFLICT(day,company,source) DO UPDATE SET total=total+1',day(),data.company,source).run();
    return reply('OK');
  }
  const {email,mWhere,mField,mHrs,mExp,min,frequency}=data;
  if(!enabled(env)||data.action!=='subscribe'||typeof email!=='string'||email.length>254||!/^\S+@[^@\s]+\.\w+$/.test(email)
    ||typeof mField!=='string'||mField.length>60||!['USA','GBR','CAN','IND','PHL','NGA','KEN','PAK','BRA','ZAF','ANY'].includes(mWhere)
    ||!['10','20','40','ft'].includes(mHrs)||!['1','2','3'].includes(mExp)||!['daily','weekly'].includes(frequency)||!/^\d{0,4}$/.test(min)) return reply('Invalid details',400);
  const token=crypto.randomUUID();
  const change=await sql('INSERT INTO requests VALUES(?,?,?,?) ON CONFLICT(email) DO UPDATE SET token=excluded.token,prefs=excluded.prefs,created=excluded.created WHERE requests.created<?',
    email.toLowerCase(),token,JSON.stringify({mWhere,mField,mHrs,mExp,min,frequency}),Date.now(),Date.now()-300000).run();
  if(change.meta.changes){
    try { await send(env,email,'Confirm AI Training Job Board alerts','Confirm your '+frequency+' alerts within 24 hours: '+url('confirm',token)+'\nIf you did not request this, ignore this email.',token); }
    catch {await sql('DELETE FROM requests WHERE token=?',token).run();return reply('Unavailable',503);}
  }
  return reply('OK');
}

