import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const script=readFileSync('site/growth.js','utf8');
const storage=()=>{const map=new Map();return {getItem:k=>map.get(k)||null,setItem:(k,v)=>map.set(k,v)}};
const sessionStorage=storage(),localStorage=storage(),events=[];let clipboard;
function page(search,referrer=''){
 const handlers={},document={referrer,visibilityState:'visible',addEventListener:(type,fn)=>{handlers[type]=fn},querySelector:()=>null};
 runInNewContext(script,{document,location:{search},URL,URLSearchParams,window:{sessionStorage,localStorage},fetch:async (_,opts)=>{events.push(JSON.parse(opts.body))},setTimeout:()=>{},navigator:{clipboard:{writeText:t=>clipboard=t}}});
 return handlers;
}
let handlers=page('?utm_source=reddit');
assert.equal(events[0].event,'pageview');assert.equal(events[0].source,'reddit');
handlers.pointerdown({isTrusted:false});assert.equal(events.length,1);
handlers.pointerdown({isTrusted:true});handlers.wheel({isTrusted:true});assert.equal(events.filter(x=>x.event==='engaged').length,1);
const button={closest:()=>({querySelector:()=>({textContent:'Test & Review'})})};
await handlers.click({isTrusted:true,target:{closest:s=>s==='.copy-role'?button:null}});
assert.equal(clipboard,'Test & Review');
await handlers.click({isTrusted:true,target:{closest:s=>s.startsWith('a[')?{dataset:{company:'Mercor'}}:null}});
assert.deepEqual(events.at(-1),{action:'traffic',event:'referral',source:'reddit',internal:false,company:'Mercor',interacted:true});
handlers=page('','https://aitrainingjobboard.com/');assert.equal(events.at(-1).source,'reddit');
handlers.pointerdown({isTrusted:true});assert.equal(events.filter(x=>x.event==='engaged').length,1);
handlers=page('?internal=1');assert.equal(events.at(-1).internal,true);
handlers=page('');assert.equal(events.at(-1).internal,true);
handlers=page('?internal=0');assert.equal(events.at(-1).internal,false);
console.log('Source continuity, copy, trusted interactions, click and internal-mode tests passed');
