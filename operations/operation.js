/* AXM operation. Joins many small decisions into one running operation.
   Every decision is an ordinary axm-member-workspace/1 kept by the existing workbench engine
   (engine/core.js and engine/commons-core.js, unchanged). This file only says which decisions
   share a fact, and which answer feeds the next one. It contains nothing about any one company. */
(function(root){
'use strict';
const E=typeof module!=='undefined'&&module.exports?require('./engine/core.js'):root.AXMWorkbench;
const OPERATION='axm-operation/1',RECORD='axm-operation-record/1',WORKED='Worked out here';
const need=(v,m)=>{if(!v)throw Error(m);},copy=v=>JSON.parse(JSON.stringify(v)),same=(a,b)=>E.canonical(a)===E.canonical(b);
const last=w=>w.decisions.at(-1),rule=(d,id)=>d.rules.find(r=>r.id===id),specOf=(desk,id)=>desk.op.decisions.find(d=>d.id===id);

function check(op){
 need(op&&op.schema===OPERATION&&Array.isArray(op.facts)&&Array.isArray(op.decisions),'Unsupported operation file');
 const facts=new Set(op.facts.map(f=>f.id)),seen=new Set();need(facts.size===op.facts.length,'Fact IDs must be unique');
 for(const d of op.decisions){
  need(!seen.has(d.id)&&!facts.has(d.id),'Decision IDs must be unique: '+d.id);
  for(const u of d.uses)need(facts.has(u),d.id+' uses an unknown fact: '+u);
  for(const t of d.takes||[])need(seen.has(t.from),d.id+' needs an answer that is not worked out before it: '+t.from);
  const ids=d.rules.map(r=>r.id);for(const r of [d.amount,...(d.gates||[]),...(d.sound||[])])need(ids.includes(r),d.id+' names an unknown rule: '+r);
  seen.add(d.id);
 }
 for(const f of op.facts)need(op.decisions.some(d=>d.uses.includes(f.id)),'Nothing uses this fact: '+f.id);
 return op;
}
/* What an answer hands to the next one: its amount, zero when a gate says no, unknown when a gate is unknown.
   A "sound" rule says the numbers agree with each other. If one fails, or the sum falls below zero, the amount is unknown. */
const sound=(spec,d)=>(spec.sound||[]).every(r=>rule(d,r).pass===true);
function handsOn(spec,d){
 const gates=(spec.gates||[]).map(g=>rule(d,g).pass),v=gates.includes(false)?0:!sound(spec,d)||gates.includes(null)?null:rule(d,spec.amount).left;
 return{amount:v===null||v<0?null:spec.whole?Math.floor(v+1e-9):v};
}
/* The rules worth reading out. Sums made from numbers that contradict each other are left out. */
const telling=(spec,d)=>sound(spec,d)?spec.rules:spec.rules.filter(r=>[...(spec.gates||[]),...spec.sound].includes(r.id));
function carried(desk,t,at){const d=last(desk.boxes[t.from]);return{id:t.as,label:t.label,owner:WORKED,observed_at:at,values:handsOn(specOf(desk,t.from),d),note:t.from+' '+d.sha256};}
function flow(op,spec,sources){
 return{schema:'axm-member-workflow/1',id:spec.id,title:spec.title,asset:{element_id:op.id+'/'+spec.id,label:spec.title},evidence_class:op.evidence_class,require_context:false,max_age_hours:null,sources,
  rules:spec.rules.map(r=>({id:r.id,label:r.label,op:r.op,left:r.left,right:r.right}))};
}
/* Clock times in an operation file belong to the day it is opened. */
const dated=(op,day)=>{const o=copy(op);for(const f of o.facts)if(/^\d\d:\d\d$/.test(f.observed_at))f.observed_at=new Date(day+'T'+f.observed_at+':00').toISOString();return o;};
const given=f=>({id:f.id,label:f.label,owner:f.owner,observed_at:f.observed_at,values:copy(f.values),note:f.note||''});

async function open(op,digest,at=new Date().toISOString()){
 const desk={op:check(copy(op)),digest,boxes:{},log:[]};
 for(const spec of desk.op.decisions){
  const sources=[...spec.uses.map(u=>given(desk.op.facts.find(f=>f.id===u))),...(spec.takes||[]).map(t=>carried(desk,t,at))];
  const w=await E.start(flow(desk.op,spec,sources),null,digest);await E.evaluate(w,at);desk.boxes[spec.id]=w;
 }
 return desk;
}
/* The latest word on a fact. */
function fact(desk,id){const d=desk.op.decisions.find(x=>x.uses.includes(id));need(d,'Unknown fact: '+id);return E.latest(desk.boxes[d.id])[id];}
/* Every answer a fact can reach, directly or through another answer. */
function reach(op,id){const hit=new Set();for(const d of op.decisions)if(d.uses.includes(id)||(d.takes||[]).some(t=>hit.has(t.from)))hit.add(d.id);return[...hit];}
/* Record a new value. The answers that rest on it stop standing. Nothing is recalculated yet. */
async function change(desk,id,values,who,note='',at=new Date().toISOString()){
 const from=copy(fact(desk,id).values),hit=desk.op.decisions.filter(d=>d.uses.includes(id));
 for(const d of hit)await E.correct(desk.boxes[d.id],id,values,who,note,at);
 desk.log.push({kind:'change',at,fact:id,who,note,from,to:copy(values)});return hit.map(d=>d.id);
}
function standing(desk){
 const s={};for(const d of desk.op.decisions)s[d.id]=!E.isCurrent(desk.boxes[d.id])?'recheck':(d.takes||[]).some(t=>s[t.from]!=='stands')?'waiting':'stands';return s;
}
/* Work the change through in order. An answer is redone only if something it rests on really changed. */
async function work(desk,at=new Date().toISOString()){
 const redone=[];
 for(const spec of desk.op.decisions){
  const w=desk.boxes[spec.id];
  for(const t of spec.takes||[]){const s=carried(desk,t,at);if(!same(s.values,E.latest(w)[t.as].values))await E.correct(w,t.as,s.values,s.owner,s.note,at);}
  if(!E.isCurrent(w)){const before=last(w).sha256,after=(await E.evaluate(w,at)).sha256;redone.push({id:spec.id,before,after});}
 }
 if(redone.length)desk.log.push({kind:'work',at,redone});return redone;
}
async function save(desk){
 const boxes={};for(const[k,w]of Object.entries(desk.boxes))boxes[k]=await E.seal(w);
 const b={schema:RECORD,operation:desk.op,boxes,log:desk.log};return{...copy(b),sha256:await E.hash(b)};
}
/* Open a saved record. The engine recomputes every answer, old ones included; the joins are then checked here. */
async function load(rec,digest){
 need(rec&&rec.schema===RECORD,'This is not a saved record');const{sha256,...b}=rec;need(sha256===await E.hash(b),'The file was changed after it was saved');
 const desk={op:check(copy(b.operation)),digest,boxes:{},log:copy(b.log)};let answers=0;
 need(same(Object.keys(b.boxes).sort(),desk.op.decisions.map(d=>d.id).sort()),'The record is missing an answer');
 for(const spec of desk.op.decisions){
  const w=await E.restore(b.boxes[spec.id],digest);need(same(w.workflow,flow(desk.op,spec,w.workflow.sources)),'The rules for '+spec.title+' differ from the operation');
  for(const u of spec.uses)need(same(w.workflow.sources.find(s=>s.id===u),given(desk.op.facts.find(f=>f.id===u))),'A starting value for '+spec.title+' differs from the operation');
  for(const t of spec.takes||[])for(const s of w.sources.filter(x=>x.id===t.as)){const d=desk.boxes[t.from].decisions.find(x=>s.note===t.from+' '+x.sha256);need(d&&same(s.values,handsOn(specOf(desk,t.from),d)),'An amount carried into '+spec.title+' does not match the answer it came from');}
  desk.boxes[spec.id]=w;answers+=w.decisions.length;
 }
 for(const f of desk.op.facts){const seen=desk.op.decisions.filter(d=>d.uses.includes(f.id)).map(d=>{const s=E.latest(desk.boxes[d.id])[f.id];return[s.values,s.owner,s.observed_at,s.note];});need(seen.every(x=>same(x,seen[0])),'Two answers disagree about '+f.label);}
 for(const e of desk.log){
  if(e.kind==='change')need(desk.op.decisions.filter(d=>d.uses.includes(e.fact)).every(d=>desk.boxes[d.id].sources.some(s=>s.id===e.fact&&s.owner===e.who&&s.observed_at===e.at&&same(s.values,e.to))),'The history mentions a change the record no longer holds');
  else for(const r of e.redone)need([r.before,r.after].every(h=>desk.boxes[r.id].decisions.some(d=>d.sha256===h)),'The history mentions an answer the record no longer holds');
 }
 return{desk,answers};
}

/* Reading an answer in words. All wording comes from the operation file. */
const show=v=>v===null||v===undefined?'an unknown number of':typeof v!=='number'?String(v):!Number.isInteger(v)&&Math.abs(v)<10?String(+v.toFixed(2)):Math.floor(v+1e-9).toLocaleString('en-US');
const fill=(text,ctx)=>text.replace(/\{([\w.]+)\}/g,(m,k)=>{const v=k.split('.').reduce((o,p)=>o===null||o===undefined?o:o[p],ctx);return show(v);});
function read(desk,id,d=last(desk.boxes[id])){
 const spec=specOf(desk,id),src=E.latest(desk.boxes[id],d.frontier),a=rule(d,spec.amount),amount=handsOn(spec,d).amount;
 const state=(spec.gates||[]).some(g=>rule(d,g).pass===false)?'stop':amount===null||a.pass===null?'unknown':a.pass?'full':amount===0&&spec.text.none?'none':'part';
 const ctx={amount,target:a.right,short:a.right!==null&&amount!==null?a.right-amount:null};for(const[k,s]of Object.entries(src))ctx[k]=s.values;
 const checks=telling(spec,d).map(r=>{const x=rule(d,r.id);return{id:r.id,pass:x.pass,claim:r.label,text:fill(r.says||r.label,{...ctx,left:x.left,right:x.right})};});
 return{id,title:spec.title,state,sound:sound(spec,d),amount,ctx,text:fill(spec.text[state],ctx),brief:spec.brief?fill(spec.brief,ctx):'',checks,at:d.evaluated_at,sha256:d.sha256};
}
/* The first causes behind an answer that is not a plain yes, traced back through the answers it rests on. */
function why(desk,id){
 const spec=specOf(desk,id),d=last(desk.boxes[id]),src=read(desk,id).ctx,out=[];
 const tell=r=>{const from=[].concat(r.via||[]).flatMap(v=>why(desk,v));if(from.length)return out.push(...from);const x=rule(d,r.id),t=(r.because||{})[x.pass===null?'unknown':'no'];if(t)out.push(fill(t,{...src,left:x.left,right:x.right}));};
 for(const r of telling(spec,d))if(r.id!==spec.amount&&rule(d,r.id).pass!==true)tell(r);
 if(!out.length&&rule(d,spec.amount).pass!==true)tell(spec.rules.find(x=>x.id===spec.amount));
 return[...new Set(out)];
}
/* The prepared changes that make sense right now. One may borrow an amount from an answer: {"less":"spare_garlic"}. */
const amounts=desk=>Object.fromEntries(desk.op.decisions.map(d=>[d.id,read(desk,d.id).amount]));
const holds=(desk,states)=>Object.entries(states||{}).every(([k,s])=>read(desk,k).state===s);
function offers(desk){
 const n=amounts(desk);
 return desk.op.view.changes.flatMap((c,index)=>{
  const now=fact(desk,c.fact).values;if(!Object.entries(c.when||{}).every(([k,x])=>now[k]===x)||!holds(desk,c.if))return[];
  const set=Object.fromEntries(Object.entries(c.set).map(([k,x])=>[k,x&&typeof x==='object'?now[k]-Math.floor(n[x.less]):x]));
  return[{index,fact:c.fact,label:fill(c.label,n),values:{...now,...set},who:c.who,note:c.note}];
 });
}
const notices=desk=>(desk.op.view.notices||[]).filter(x=>read(desk,x.answer).state===x.state&&holds(desk,x.if)).map(x=>fill(x.text,read(desk,x.answer).ctx));
const api={OPERATION,RECORD,check,dated,open,fact,reach,change,standing,work,save,load,read,why,offers,notices,fill,show,engine:E};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.AXMOperation=api;
})(typeof window!=='undefined'?window:globalThis);
