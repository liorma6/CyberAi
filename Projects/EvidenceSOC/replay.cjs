const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const data=JSON.parse(fs.readFileSync('runs/fixtures.json')),store=new Map();
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.handlers={};this.value='';this.textContent=''}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 addEventListener(k,f){this.handlers[k]=f}
 setAttribute(k,v){this[k]=v}
 focus(){}
 all(){return [this,...this.children.flatMap(n=>n instanceof Element?n.all():[])]}
 querySelectorAll(q){assert.equal(q,'input:checked');return this.all().filter(n=>n.tag==='input'&&n.checked)}
 fire(k){assert(!this.disabled);return this.handlers[k]({preventDefault(){}})}
}
async function start(id){
 const nodes={},by=k=>nodes[k]??=new Element(k),document={getElementById:by,querySelector:by,querySelectorAll:()=>[],createElement:t=>new Element(t),createTextNode:t=>t};
 const c=vm.createContext({document,window:new Element(),URL,URLSearchParams,location:{hash:'#'+id,origin:'https://offline.invalid',search:''},
 localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},fetch:async(url,opts)=>{let p=url.pathname;assert(data[p]);assert.equal(opts?.method||'GET',p.endsWith('/briefing')?'POST':'GET');return {ok:!data[p].error,json:async()=>data[p]}}});
 await vm.runInContext(fs.readFileSync('evidencesoc.js','utf8'),c);
 const run=s=>vm.runInContext(s,c),panel=()=>by('panel').all(),find=t=>panel().find(e=>e.textContent===t);
 assert(run('state.detail'));return {run,panel,find}
}
async function exercise(n,lines,choice,decision,why,reason){
 const id=data['/api/cases'].cases[n-1].case_id;
 const {run,panel,find}=await start(id);
 run('showView("brief")');await find('Ask cloud Llama').fire('click');
 assert(panel().some(x=>x.textContent.startsWith('Analysis failed. Showing the template.')));
 const expected=n===11?'3 of 4':'3 of 3';
 const coverage=panel().find(x=>x.textContent.startsWith('This briefing covers'));
 assert(coverage.textContent.includes(expected)); assert.equal(coverage.textContent.includes('Review the remaining'),n===11); console.log(coverage.textContent);
 assert(panel().some(x=>x.textContent.includes(n===11?'18:33:01 UTC · success':'01:53:35 UTC · success')));
 run('showView("assess")');assert(find('File assessment').disabled);
 for(const line of lines){
 run('openSource(state.detail.timeline.find(k=>state.detail.sources[k].line==='+line+'))');
 find('Pin evidence').fire('click')}
 run('showView("assess")');
 const form=panel().find(x=>x.tag==='form'),field=t=>form.all().find(x=>x.tag===t);
 field('select').value=run('responses['+choice+']');field('textarea').value=why;
 form.fire('submit');assert(find('Choose a response, explain it and select a reviewed record.'));
 for(const x of form.all().filter(x=>x.tag==='input'))x.checked=true;
 form.fire('submit');
 const d=panel().find(x=>x.id==='decision'),r=panel().find(x=>x.id==='rationale');
 d.value=decision;d.fire('change');assert(find('File assessment').disabled);
 r.value=reason;r.fire('input');assert(!find('File assessment').disabled);
 panel().find(x=>x.tag==='form'&&x.all().includes(d)).fire('submit');
 const reload=await start(id);reload.run('showView("assess")');assert(reload.find('Reopen case'));
 const saved=reload.run('note()'),review=saved.recommendationReviews[0];
 assert(saved.filed&&saved.decision===decision&&saved.reason===reason);
 assert(review.source.startsWith('Archived local Llama')&&review.reason===why&&review.response===run('responses['+choice+']'));
 assert.deepEqual(Array.from(saved.pins,k=>data['/api/cases/'+id].case.sources[k].line),lines);
 assert.deepEqual([...review.evidence].sort(),[...saved.pins].sort());
 console.log('PASS',id,lines,review.response,decision,'503 fallback + validation + reload');
}
(async()=>{
 await exercise(1,[1],2,'Monitor','Ask the account owner to confirm the trip and the device independently.','The unfamiliar login warrants follow-up. Novelty alone does not establish compromise.');
 await exercise(11,[95,96],0,'Escalate','Check provider and MFA logs to verify the successful sign-in.','Four failures followed by success and a separate anomaly on line 95 warrant investigation.');
})().catch(e=>{console.error(e);process.exitCode=1});
