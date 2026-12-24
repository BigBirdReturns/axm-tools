#!/usr/bin/env node
/* node test.cjs plants/la-criolla [path/to/cesmii-proof/workbench/verify-capsule.cjs]
   General checks run on every operation file in the folder. A plant may add its own hand-written answers in check.cjs. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),{execFileSync}=require('node:child_process');
if(!globalThis.crypto)globalThis.crypto=crypto.webcrypto;
const O=require('./operation.js'),E=O.engine,here=f=>fs.readFileSync(path.join(__dirname,f));
const DIGEST=crypto.createHash('sha256').update(here('engine/core.js')).update('\n').update(here('engine/commons-core.js')).digest('hex');
const folder=process.argv[2],verifier=process.argv[3],page=JSON.parse(fs.readFileSync(path.join(folder,'page.json'))),results=[],copy=v=>JSON.parse(JSON.stringify(v));
const ok=(name,pass,more)=>{results.push({name,pass:!!pass,...(more||{})});if(!pass)console.error('FAIL',name,more||'');};
const refuses=async(name,rec)=>{let m='';try{await O.load(rec,DIGEST);}catch(e){m=e.message;}ok(name,!!m,{refused:m});};
const seal=async r=>{const{sha256,...b}=r;return{...b,sha256:await E.hash(b)};};
const answers=d=>d.op.decisions.map(x=>{const r=O.read(d,x.id);return[x.id,r.state,r.amount,r.text];});
let s=20261222;const rnd=()=>(s=(s*1103515245+12345)%2147483648)/2147483648;
(async()=>{
 for(const file of page.operations){
  const op=O.dated(JSON.parse(fs.readFileSync(path.join(folder,file))),'2026-12-22'),n=t=>op.id+': '+t,at=new Date('2026-12-22T15:00:00Z').toISOString();
  const start=await O.open(op,DIGEST,at);
  ok(n('opens and every answer stands'),Object.values(O.standing(start)).every(x=>x==='stands'),{answers:op.decisions.length,facts:op.facts.length});
  // Each prepared change, from a day on which the page would offer it. The shortest way there is found by trying the others.
  const take=async(d,c)=>{await O.change(d,c.fact,c.values,c.who,c.note,at);return O.work(d,at);};
  const replay=async path=>{const d=await O.open(op,DIGEST,at);for(const i of path)await take(d,O.offers(d).find(c=>c.index===i));return d;};
  for(let i=0;i<op.view.changes.length;i++){
   let d=null;for(let ways=[[]],deep=0;!d&&deep<4;deep++){const next=[];for(const w of ways){const x=await replay(w),can=O.offers(x);if(can.some(c=>c.index===i)){d=x;break;}for(const c of can)if(!w.includes(c.index))next.push([...w,c.index]);}ways=next;}
   ok(n('prepared change '+(i+1)+' can be reached'),!!d);if(!d)continue;
   const c=O.offers(d).find(c=>c.index===i),t=n('"'+c.label+'"'),before=Object.fromEntries(op.decisions.map(x=>[x.id,d.boxes[x.id].decisions.length])),reach=O.reach(op,c.fact);
   await O.change(d,c.fact,c.values,c.who,c.note,at);
   const st=O.standing(d);ok(t+' unsettles only what rests on it',op.decisions.every(x=>(st[x.id]!=='stands')===reach.includes(x.id)));
   await O.work(d,at);ok(t+' leaves the rest untouched and keeps the old answers',op.decisions.every(x=>d.boxes[x.id].decisions.length===before[x.id]||reach.includes(x.id)));
  }
  // Random days: working a change through must give the same answers as starting clean from the final numbers.
  let same=0,loads=0,days=60;
  for(let i=0;i<days;i++){
   const d=await O.open(op,DIGEST,at),end=copy(op);
   for(let k=0;k<1+Math.floor(rnd()*4);k++){
    const f=op.facts[Math.floor(rnd()*op.facts.length)],v=copy(O.fact(d,f.id).values),x=f.fields[Math.floor(rnd()*f.fields.length)];
    v[x.id]=x.choices?x.choices[Math.floor(rnd()*x.choices.length)][0]:x.number?(rnd()<.12?null:Math.round(v[x.id]*(.2+rnd()*1.6)||rnd()*500)):v[x.id]+'x';
    await O.change(d,f.id,v,'Test','',at);end.facts.find(y=>y.id===f.id).values=v;if(rnd()<.5)await O.work(d,at);
   }
   await O.work(d,at);const clean=await O.open(end,DIGEST,at);if(E.canonical(answers(d))===E.canonical(answers(clean)))same++;
   const back=await O.load(await O.save(d),DIGEST);if(E.canonical(answers(back.desk))===E.canonical(answers(d)))loads++;
  }
  ok(n('worked-through answers equal a clean start on '+days+' random days'),same===days,{same});ok(n('every saved record reopens with the same answers'),loads===days,{loads});
  // Numbers that contradict each other: anything from zero to double, or missing. No answer may fall below zero, and every doubt must be explained.
  let below=0,mute=0,odd=0;const wild=400;let w=await O.open(op,DIGEST,at);
  for(let i=0;i<wild;i++){
   if(i%40===0)w=await O.open(op,DIGEST,at);const f=op.facts[Math.floor(rnd()*op.facts.length)],v=copy(O.fact(w,f.id).values),nums=f.fields.filter(x=>x.number);if(!nums.length)continue;
   for(const x of nums)if(rnd()<.6)v[x.id]=rnd()<.08?null:rnd()<.25?Math.floor(rnd()*3):Math.round((op.facts.find(y=>y.id===f.id).values[x.id]||20)*rnd()*2);
   await O.change(w,f.id,v,'Test','',at);await O.work(w,at);
   for(const x of op.decisions){const r=O.read(w,x.id),text=[r.text,...r.checks.map(c=>c.text),...O.why(w,x.id)].join(' ');if(r.amount<0||/-\d/.test(text.replace(/[A-Z]-\d+/g,'')))below++;if(!r.sound)odd++;if((r.state==='unknown'||r.state==='stop')&&!O.why(w,x.id).length)mute++;}
  }
  ok(n('no answer or sentence falls below zero on '+wild+' contradictory changes'),below===0,{below,contradictions_met:odd});ok(n('every unknown or stopped answer says why'),mute===0,{mute});
  // Records that should not open.
  const d=await O.open(op,DIGEST,at),c=O.offers(d)[0];await O.change(d,c.fact,c.values,c.who,c.note,at);await O.work(d,at);
  const rec=await O.save(d),lastId=op.decisions.at(-1).id,linked=op.decisions.find(x=>(x.takes||[]).length);
  {const r=copy(rec);r.log=[];await refuses(n('edited without resealing'),r);}
  {const r=copy(rec),b=r.boxes[lastId],x=b.decisions.at(-1);x.rules[0].left=(x.rules[0].left||0)+10;b.decisions[b.decisions.length-1]=await seal(x);r.boxes[lastId]=await seal(b);await refuses(n('an answer altered and resealed'),await seal(r));}
  {const r=copy(rec),t=linked.takes[0],ws=copy(d.boxes[linked.id]),v=E.latest(ws)[t.as];await E.correct(ws,t.as,{amount:(v.values.amount||0)+50},v.owner,v.note,at);await E.evaluate(ws,at);r.boxes[linked.id]=await E.seal(ws);await refuses(n('a carried amount inflated, with its answer honestly recomputed'),await seal(r));}
  {const f=op.facts.find(f=>op.decisions.filter(x=>x.uses.includes(f.id)).length>1);if(f){const id=op.decisions.find(x=>x.uses.includes(f.id)).id,r=copy(rec),ws=copy(d.boxes[id]),v=copy(E.latest(ws)[f.id].values),k=f.fields.find(x=>x.number||!x.choices).id;v[k]=typeof v[k]==='number'?v[k]+1:v[k]+'x';await E.correct(ws,f.id,v,'Someone','',at);await E.evaluate(ws,at);r.boxes[id]=await E.seal(ws);await refuses(n('one shared number changed in one place only'),await seal(r));}}
  {const id=d.log.find(e=>e.kind==='work').redone[0].id,r=copy(rec),b=r.boxes[id];b.decisions.shift();r.boxes[id]=await seal(b);await refuses(n('a replaced answer deleted'),await seal(r));}
  {const r=copy(rec);r.operation.decisions[0].rules[0].right='anything';await refuses(n('a rule rewritten'),await seal(r));}
  // Every single decision must also pass the existing workbench verifier, which knows nothing about operations.
  if(verifier){const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'axm-'));let passed=0,recomputed=0;for(const[id,b]of Object.entries(rec.boxes)){const p=path.join(tmp,id+'.json');fs.writeFileSync(p,JSON.stringify(b));const r=JSON.parse(execFileSync(process.execPath,[verifier,p],{encoding:'utf8'}));if(r.status==='PASS'&&r.engine_sha256===DIGEST){passed++;recomputed+=r.recomputed_decisions;}}ok(n('existing verifier accepts every decision'),passed===op.decisions.length,{passed,recomputed_decisions:recomputed});}
 }
 const own=path.resolve(folder,'check.cjs');if(fs.existsSync(own))await require(own)({O,E,DIGEST,ok,rnd,folder});
 const failed=results.filter(r=>!r.pass).length;
 const out={schema:'axm-operation-test/1',plant:path.basename(path.resolve(folder)),engine_sha256:DIGEST,status:failed?'FAIL':'PASS',passed:results.length-failed,total:results.length,checks:results};
 fs.writeFileSync(path.join(folder,'test-report.json'),JSON.stringify(out,null,2)+'\n');console.log(out.status,out.passed+'/'+out.total);process.exitCode=failed?1:0;
})().catch(e=>{console.error(e);process.exitCode=1;});
