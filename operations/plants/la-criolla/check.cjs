/* Independent arithmetic for this plant, written without the operation files, to compare against. */
const fs=require('node:fs'),path=require('node:path');
module.exports=async({O,DIGEST,ok,rnd,folder})=>{
 const at='2026-12-22T15:00:00.000Z',load=f=>O.dated(JSON.parse(fs.readFileSync(path.join(folder,f))),'2026-12-22');
 const op=load('own-brand.json'),ids=['garlic','salt','oregano','annatto','sheet_adobo','sheet_sazon','blender','jars4','jars3','ord_4471','ord_4480','ord_4482','ord_4485'];
 const hand=v=>{
  const free=l=>v[l].received-v[l].sampled,good=(...l)=>l.every(x=>v[x].status==='released')&&v.blender.swab==='passed',A=v.sheet_adobo,S=v.sheet_sazon,fl=x=>Math.floor(x+1e-9);
  const adobo=good('garlic','salt','oregano')?Math.min(A.lb,Math.min(free('garlic'),A.garlic_held)/.35,Math.min(free('salt'),A.salt_held)/.5,free('oregano')/.15):0;
  const sazon=good('garlic','salt','annatto')?Math.min(S.lb,Math.max(0,free('garlic')-A.garlic_held)/.3,Math.max(0,free('salt')-A.salt_held)/.4,free('annatto')/.3):0;
  const spare=v.garlic.status==='released'?Math.max(0,Math.min(A.garlic_held,free('garlic'))-adobo*.35):0;
  const a=fl(Math.min(A.lb/3,adobo/3,v.jars4.count/12)),z=fl(Math.min(S.lb/2.25,sazon/2.25,v.jars3.count/12));
  const o1=fl(Math.min(v.ord_4471.cases,a)),o2=fl(Math.min(v.ord_4480.cases,Math.max(0,a-o1))),o3=fl(Math.min(v.ord_4482.cases,z)),o4=fl(Math.min(v.ord_4485.cases,Math.max(0,z-o3)));
  return{blend_adobo:adobo,blend_sazon:sazon,spare_garlic:spare,pack_adobo:a,pack_sazon:z,ship_4471:o1,ship_4480:o2,ship_4482:o3,ship_4485:o4};
 };
 let match=0,total=300,d=await O.open(op,DIGEST,at);
 for(let i=0;i<total;i++){
  if(i%25===0)d=await O.open(op,DIGEST,at);
  const f=op.facts[Math.floor(rnd()*op.facts.length)],v={...O.fact(d,f.id).values},x=f.fields.filter(x=>x.number||x.choices)[Math.floor(rnd()*f.fields.filter(x=>x.number||x.choices).length)];
  v[x.id]=x.choices?x.choices[Math.floor(rnd()*2)][0]:Math.round(op.facts.find(y=>y.id===f.id).values[x.id]*(.3+rnd()*1.4));
  await O.change(d,f.id,v,'Test','',at);await O.work(d,at);
  const now=Object.fromEntries(ids.map(k=>[k,O.fact(d,k).values])),want=hand(now);if(Object.entries(want).every(([k,w])=>Math.abs(O.read(d,k).amount-w)<1e-6))match++;
 }
 ok('own-brand: matches separately written arithmetic on 300 random changes',match===total,{match});
 const say=async(label)=>{const e=await O.open(op,DIGEST,at),c=O.offers(e).find(c=>c.label===label);await O.change(e,c.fact,c.values,c.who,c.note,at);const redone=await O.work(e,at);return{redone:redone.length,amounts:['ship_4471','ship_4480','ship_4482','ship_4485'].map(i=>O.read(e,i).amount)};};
 const light=await say('Oregano weighs 22 lb light');ok('own-brand: light oregano leaves order 4480 with 51 of 70, 5 redone, 4 untouched',light.redone===5&&String(light.amounts)==='120,51,150,40',light);
 const hold=await say('The lab holds the garlic');ok('own-brand: a garlic hold stops all four orders',String(hold.amounts)==='0,0,0,0',hold);
 const late=await say('The garlic result is late');ok('own-brand: a missing result is unknown, never zero',late.amounts.every(a=>a===null),late);
 const small=await O.open(op,DIGEST,at);await O.change(small,'oregano',{...O.fact(small,'oregano').values,received:95},'Test','',at);const r=await O.work(small,at);ok('own-brand: a 5 lb recount that changes nothing stops at the batch',r.length===1&&r[0].id==='blend_adobo',{redone:r.length});
 // The case an outside review found: nothing received, one pound sampled. It used to promise minus three cases.
 const none=await O.open(op,DIGEST,at);await O.change(none,'oregano',{...O.fact(none,'oregano').values,received:0,sampled:1},'Test','',at);await O.work(none,at);
 ok('own-brand: 0 lb received with 1 lb sampled is unknown, with one plain reason',O.read(none,'ship_4480').amount===null&&String(O.why(none,'ship_4480'))==='oregano lot O-431 shows 1 lb pulled from only 0 lb received'&&O.read(none,'ship_4482').amount===150,{why:O.why(none,'ship_4480')});
 // Garlic held for Adobo stays held until a person releases it. Releasing the spare 30 lb moves Sazon and nothing in Adobo.
 const go=async(d,label)=>{const c=O.offers(d).find(c=>c.label===label);if(!c)throw Error('Not offered: '+label);await O.change(d,c.fact,c.values,c.who,c.note,at);return O.work(d,at);};
 const pool=await O.open(op,DIGEST,at);await go(pool,'Oregano weighs 22 lb light');await go(pool,'The lab holds the garlic');await go(pool,'Swap in garlic lot G-2231, 300 lb');
 const held=[O.read(pool,'pack_adobo').amount,O.read(pool,'pack_sazon').amount],told=O.notices(pool);await go(pool,"Release 30 lb of Adobo's garlic to Sazón");const freed=[O.read(pool,'pack_adobo').amount,O.read(pool,'pack_sazon').amount];
 ok('own-brand: garlic held for Adobo moves to Sazon only when released',String(held)==='171,128'&&told.length===1&&String(freed)==='171,173'&&!O.notices(pool).length,{held,freed,told});
};
/* The second line, again by hand. */
const first=module.exports;
module.exports=async t=>{await first(t);
 const{O,DIGEST,ok,rnd,folder}=t,at='2026-12-22T15:00:00.000Z',op=O.dated(JSON.parse(fs.readFileSync(path.join(folder,'private-label.json'))),'2026-12-22');
 const hand=v=>{const f=x=>Math.floor(x+1e-9),mine=v.bulk.belongs===v.po.customer&&v.bulk.status==='released',net=v.bulk.received-v.bulk.sampled,use=mine?Math.min(net,v.po.cases*6):0;
  const run=v.label.on_roll===v.label.approved&&v.line.swab==='passed',pack=run?f(Math.min(v.po.cases,use/6,v.jars8.count/12)):0;return{use_bulk:use,pack,ship_7712:pack,give_back:pack>0?net-pack*6:0,ships:pack*100>=v.po.cases*v.po.least_pct};};
 let match=0;const total=300;let d;
 for(let i=0;i<total;i++){if(i%25===0)d=await O.open(op,DIGEST,at);
  const f=op.facts[Math.floor(rnd()*op.facts.length)],v={...O.fact(d,f.id).values},x=f.fields[Math.floor(rnd()*f.fields.length)],base=op.facts.find(y=>y.id===f.id).values[x.id];
  v[x.id]=x.choices?x.choices[Math.floor(rnd()*2)][0]:x.number?Math.round(base*(.5+rnd()*.8)):x.id==='belongs'?(rnd()<.3?'Someone else':'Harbor Foods'):x.id==='lot'?v.lot:(rnd()<.4?'D':'C');
  await O.change(d,f.id,v,'Test','',at);await O.work(d,at);const now=Object.fromEntries(op.facts.map(f=>[f.id,O.fact(d,f.id).values])),w=hand(now);
  if(['use_bulk','pack','ship_7712','give_back'].every(k=>Math.abs(O.read(d,k).amount-w[k])<1e-6)&&(O.read(d,'ship_7712').state==='full')===w.ships)match++;}
 ok('private-label: matches separately written arithmetic on 300 random changes',match===total,{match});
 const none=await O.open(op,DIGEST,at);await O.change(none,'bulk',{...O.fact(none,'bulk').values,received:0,sampled:1},'Test','',at);await O.work(none,at);
 ok('private-label: 0 lb received with 1 lb sampled is unknown, with one plain reason',O.read(none,'ship_7712').amount===null&&O.why(none,'ship_7712').length===1,{why:O.why(none,'ship_7712')});
 // The narrator, the walk and the film all read show.json. Every number in it has to be one the page itself works out.
 const show=JSON.parse(fs.readFileSync(path.join(folder,'show.json'))),said=show.beats.map(b=>b.say).join(' '),word=n=>['zero','one','two','three','four','five','six','seven','eight','nine'][n];
 const own=O.dated(JSON.parse(fs.readFileSync(path.join(folder,'own-brand.json'))),'2026-12-22'),d1=await O.open(own,DIGEST,at),orders=own.view.products.flatMap(p=>p.orders.map(o=>o[0])),c=O.offers(d1)[0],before=O.fact(d1,c.fact).values.received;
 const all=orders.filter(i=>O.read(d1,i).state==='full').length;await O.change(d1,c.fact,c.values,c.who,c.note,at);const hit=O.reach(own,c.fact).length;await O.work(d1,at);
 const short=orders.map(i=>O.read(d1,i)).filter(r=>r.state!=='full'),r=short[0],blend=O.read(d1,'blend_adobo'),cap=t=>t[0].toUpperCase()+t.slice(1);
 const lines=[`${cap(word(own.view.products.length))} blends, ${word(orders.length)} orders, and all ${word(all)} can ship`,`${before-c.values.received} pounds light`,`${cap(word(hit))} answers rest on that number`,`The other ${word(own.decisions.length-hit)} stand`,`One order comes up short. ${r.title} gets ${r.amount} of its ${r.ctx.target} cases. The other ${word(orders.length-short.length)} still ship`,`covers ${O.show(blend.amount)} pounds of a ${blend.ctx.target} pound batch`];
 const missing=lines.filter(l=>!said.includes(l));ok('the narrator says only numbers this page works out',short.length===1&&!missing.length,{missing});
};
