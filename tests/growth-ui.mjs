import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
let handler,clipboard,click;
const document={referrer:'',addEventListener:(type,fn)=>{handler=fn},querySelector:()=>null};
runInNewContext(readFileSync('site/growth.js','utf8'),{
  document,location:{search:'?utm_source=linkedin'},URL,URLSearchParams,
  fetch:async (_,opts)=>{click=JSON.parse(opts.body)},
  setTimeout:()=>{},navigator:{clipboard:{writeText:t=>clipboard=t}}
});
const button={closest:()=>({querySelector:()=>({textContent:'Test & Review'})})};
await handler({target:{closest:s=>s==='.copy-role'?button:null}});
assert.equal(clipboard,'Test & Review');
await handler({target:{closest:s=>s.startsWith('a[')?{dataset:{company:'Mercor'}}:null}});
assert.deepEqual(click,{action:'click',company:'Mercor',source:'linkedin'});
console.log('Copy and referral click handlers passed');
