/* The page. Draws any axm-operation/1 file; nothing in here is about one plant. */
{
const O=window.AXMOperation,E=O.engine,DIGEST=window.AXM_ENGINE,FILES=window.AXM_OPERATIONS,KEY='axm-operation-page-1';
const $=s=>document.querySelector(s),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),cap=s=>s.charAt(0).toUpperCase()+s.slice(1),rich=s=>esc(s).replace(/\b[A-Z]{1,3}-\d+\b/g,'<span class="nb">$&</span>');
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const clock=t=>new Date(t).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'}),plural=(n,w)=>n+' '+w+(n===1?'':'s');
const desks={},opened=new Set();let tab=FILES[0].id,told='',resumed=false,snap=null,busy=false,aside=null,drawn=0,chosen='';const level=new Map();
const desk=()=>desks[tab],factOf=(d,id)=>d.op.facts.find(f=>f.id===id),orders=d=>d.op.view.products.flatMap(p=>p.orders.map(o=>o[0]));
const pick=(d,path)=>{const[f,k]=path.split('.');return O.fact(d,f).values[k];};
const pending=d=>{const out=[];for(const e of [...d.log].reverse()){if(e.kind==='work')break;out.unshift(e);}return out;};
const say=(f,v)=>{for(const x of f.fields)if(x.choices){const c=x.choices.find(c=>c[0]===v[x.id]);if(c)return c[1];}return'';};

function headline(d){
 const v=d.op.view.answer,s=O.standing(d),r=orders(d).map(i=>O.read(d,i));
 if(Object.values(s).some(x=>x!=='stands'))return{short:v.moved,more:'A number changed and the answers that rest on it have not caught up.'};
 const why=[...new Set(orders(d).flatMap(i=>O.why(d,i)))].map(t=>cap(t)+'.').join(' ');
 if(r.some(x=>x.state==='unknown'))return{short:v.unknown,more:why};
 if(r.every(x=>x.state==='full'))return{short:v.full,more:d.op.view.full_note?O.fill(d.op.view.full_note,Object.fromEntries(d.op.decisions.map(x=>[x.id,O.read(d,x.id)]))):'Every number behind that is below. Change one and see what it moves.'};
 const none=r.every(x=>!x.amount);return{short:none?v.none:v.part,more:(none?'':r.filter(x=>x.state!=='full').map(x=>x.brief+'.').join(' ')+' ')+why+O.notices(d).map(x=>' '+x).join('')};
}
const dark=c=>{const n=parseInt(c.slice(1),16);return((n>>16)*299+(n>>8&255)*587+(n&255)*114)/1000<140;};
function layers(d,p,label){
 const total=p.layers.reduce((a,[,s])=>a+(typeof s==='number'?s:pick(d,s)||0),0)||1;
 return p.layers.map(([f,s])=>{const share=(typeof s==='number'?s:pick(d,s)||0)/total,c=d.op.view.colors[f];return label?`<b style="height:${share*100}%;background:${c};color:${dark(c)?'#fff':'#1b1506'}">${esc(factOf(d,f).label)}</b>`:`<b style="display:block;height:${share*100}%;background:${c}"></b>`;}).join('');
}
function jars(d,p,id,ordered,filled){
 const per=d.op.view.per_jar,n=Math.max(0,Math.ceil((ordered||0)/per)),body=layers(d,p,false);let h='';
 for(let i=0;i<Math.min(n,60);i++){const f=Math.max(0,Math.min(per,(filled||0)-i*per))/per;h+=`<span class="jar"><i data-k="${id}-${i}" style="height:${f*100}%">${body}</i></span>`;}return h;
}
const checks=r=>`<ul class="checks">${r.checks.map(c=>`<li><span>${esc(c.claim)}<small>${rich(cap(c.text))}</small></span><b>${c.pass===null?'Not known':c.pass?'Yes':'No'}</b></li>`).join('')}</ul>`;
function replaced(d,id){
 const all=d.boxes[id].decisions.slice(0,-1),old=all.slice(-3).reverse();return old.length?`<p class="was replaced">Replaced: ${old.map(x=>esc(O.read(d,id,x).text)+' ('+clock(x.evaluated_at)+')').join('; ')}${all.length>3?'; and '+(all.length-3)+' before':''}</p>`:'';
}
function drawProduct(d,p,s){
 const b=O.read(d,p.batch),k=O.read(d,p.pack),off=s[p.batch]!=='stands'||s[p.pack]!=='stands',full=b.amount===null||!b.ctx.target?0:Math.max(0,Math.min(1,b.amount/b.ctx.target));
 return`<section class="good${off?' unsettled':''}"><div class="big" role="img" aria-label="${esc(p.name+': '+b.text)}"><div class="fill" data-k="${p.batch}" style="height:${full*100}%">${layers(d,p,true)}</div>${full?'':`<div class="none">${b.state==='unknown'?'Not known':'Empty'}</div>`}</div><div><h2>${esc(p.name)}<small>${esc(p.sub)}</small></h2><p class="made">${off?'Not settled':esc(b.text)+'<br>'+esc(k.text)}</p>${p.orders.map(([id,f])=>{
  const r=O.read(d,id),x=O.fact(d,f).values,wait=s[id]!=='stands',row='order-'+id;
  return`<details class="order${wait?' unsettled':''}" id="${row}"${opened.has(row)?' open':''}><summary id="s-${row}"><span class="who"><span>${esc(r.title)}, ${esc(x.customer||'')}</span><span class="${!wait&&(r.state==='part'||r.state==='none')?'owed':''}">${wait?'Not settled':esc(r.text)}</span></span><span class="jars" aria-hidden="true">${jars(d,p,id,x.cases,r.amount)}</span>${wait?'':'<span class="how">See the basis</span>'}</summary>${wait?'':checks(r)+O.why(d,id).map(w=>`<p class="was because">Because ${rich(w)}.</p>`).join('')}${replaced(d,id)}</details>`;}).join('')}</div></section>`;
}
function drawFact(d,f){
 const now=O.fact(d,f.id),v=now.values,row='row-'+f.id,color=d.op.view.colors[f.id],to=O.reach(d.op,f.id).filter(i=>orders(d).includes(i)).map(i=>d.op.decisions.find(x=>x.id===i).title.toLowerCase()),st=say(f,v);
 return`<details class="row" id="${row}"${opened.has(row)?' open':''}><summary id="s-${row}"${color?'':' class="plain"'}>${color?`<span class="sw" style="background:${color}"></span>`:''}<span class="t"><b>${esc(f.label)}</b><span>${rich(O.fill(f.says,v))}${st?'. '+esc(st):''}</span></span></summary><div class="open"><p class="soft">${esc(now.owner)}, ${clock(now.observed_at)}.${now.note?' '+esc(now.note):''}</p><p class="soft">Reaches ${esc(to.length?to.join(', '):'no order')}.</p><form data-fact="${f.id}">${f.fields.map(x=>`<label>${esc(x.label)}${x.choices?`<select id="${f.id}-${x.id}" name="${x.id}">${x.choices.map((c,i)=>`<option value="${i}"${c[0]===v[x.id]?' selected':''}>${esc(c[1])}</option>`).join('')}</select>`:`<input id="${f.id}-${x.id}" name="${x.id}" ${x.number?'inputmode="decimal" placeholder="Not known"':''} value="${v[x.id]===null?'':esc(v[x.id])}">`}</label>`).join('')}<label>Who says so<input id="${f.id}-who" name="_who" value="${esc(now.owner)}"></label><button class="solid" id="${f.id}-go">Record it</button><p class="err" hidden></p></form></div></details>`;
}
function drawAnswer(d,x,s){
 const r=O.read(d,x.id),row='row-'+x.id,st=s[x.id];
 return`<details class="row" id="${row}"${opened.has(row)?' open':''}><summary id="s-${row}" class="plain"><span class="t"><b>${esc(r.title)}</b><span>${st==='stands'?esc(r.text):`<span class="tag">${st==='recheck'?'Needs another look':'Waiting on that'}</span>`}</span></span></summary><div class="open">${st==='stands'?checks(r):`<p class="soft">Last answer: ${esc(r.text)}, ${clock(r.at)}. It no longer stands on its own.</p>`}${replaced(d,x.id)}</div></details>`;
}
function moved(d,e){
 const f=factOf(d,e.fact);return f.fields.filter(x=>e.from[x.id]!==e.to[x.id]).map(x=>{const w=v=>x.choices?(x.choices.find(c=>c[0]===v)||[0,v])[1].toLowerCase():v===null?'not known':O.show(v);return x.label.charAt(0).toLowerCase()+x.label.slice(1)+' '+w(e.from[x.id])+' to '+w(e.to[x.id]);}).join(', ');
}
function history(d){
 const n=d.op.decisions.length,items=[];let held=[];
 for(const e of d.log){
  if(e.kind==='change'){held.push(e);continue;}
  const same=[],diff=[];for(const r of e.redone){const box=d.boxes[r.id].decisions,a=O.read(d,r.id,box.find(x=>x.sha256===r.before)),b=O.read(d,r.id,box.find(x=>x.sha256===r.after));(a.text===b.text?same:diff).push([a,b]);}
  items.push({held,diff,same,left:n-e.redone.length});held=[];}
 if(held.length)items.push({held,diff:null});
 return items.reverse();
}
const told1=(d,e)=>`<p><b>${esc(factOf(d,e.fact).label)}</b>: ${esc(moved(d,e))}</p><p class="soft">${esc(e.who)}, ${clock(e.at)}.${e.note?' '+esc(e.note):''}</p>`;
function noteText(d){
 const s=O.standing(d),r=orders(d).map(i=>[O.read(d,i),s[i]]),L=[d.op.title+', as of '+clock(new Date())];
 if(Object.values(s).some(x=>x!=='stands'))L.push('Not settled: a change is recorded but not worked through.');
 for(const[x]of r)L.push(x.title+': '+x.text.toLowerCase()+'.');
 for(const[i,t]of d.op.view.also||[]){const x=O.read(d,i);if(x.state==='full')L.push(t+': '+x.text.toLowerCase()+'.');}
 const why=[...new Set(orders(d).flatMap(i=>O.why(d,i)))];if(why.length)L.push('Why: '+why.join('; ')+'.');
 const ch=d.log.filter(e=>e.kind==='change');if(ch.length){L.push('Changed:');for(const e of ch)L.push('  '+factOf(d,e.fact).label+', '+moved(d,e)+' ('+e.who+', '+clock(e.at)+')');}
 return L.join('\n');
}
function draw(){
 const d=desk(),v=d.op.view,s=O.standing(d),h=headline(d),wait=pending(d),focus=document.activeElement?.id;
 $('#tabs').innerHTML=FILES.length>1?FILES.map(o=>`<button id="tab-${o.id}" data-tab="${o.id}" aria-pressed="${o.id===tab}">${esc(o.title)}</button>`).join(''):'';
 $('#q').textContent=d.op.question;$('#say').textContent=h.short;$('#more').innerHTML=rich(h.more);$('#key').textContent=v.jar_note;
 $('#chips').innerHTML=O.offers(d).map(c=>`<button id="try-${c.index}" data-try="${c.index}"${wait.length?' disabled':''}>${esc(c.label)}</button>`).join('');
 const w=d.log.findLast?d.log.findLast(e=>e.kind==='work'):[...d.log].reverse().find(e=>e.kind==='work');
 $('#lastly').innerHTML=resumed?`<span>Picked up where you left off.</span><button class="back" id="reset">Start over</button>`:w&&!wait.length?`<span>${plural(w.redone.length,'answer')} worked out again. ${d.op.decisions.length-w.redone.length?plural(d.op.decisions.length-w.redone.length,'answer')+' left alone.':'Every answer rested on that.'}</span><button class="back" id="undo">Put it back</button><button class="back" id="reset">Start over</button>`:'';
 $('#goods').innerHTML=v.products.map(p=>drawProduct(d,p,s)).join('');
 $('#rests').innerHTML=v.groups.map(([t,ids],i)=>`<section class="${i===v.groups.length-1?'wide':''}"><h3>${esc(t)}</h3><div class="rows">${ids.map(id=>{const f=factOf(d,id);return f?drawFact(d,f):drawAnswer(d,d.op.decisions.find(x=>x.id===id),s);}).join('')}</div></section>`).join('');
 const hist=history(d),first=d.boxes[d.op.decisions[0].id].decisions[0].evaluated_at;
 $('#log').innerHTML=hist.map(x=>`<li>${x.held.map(e=>told1(d,e)).join('')}${x.diff===null?'<p class="soft">Recorded. Not worked through yet.</p>':`<ul>${x.diff.map(([a,b])=>`<li>${esc(b.title)} was: ${esc(a.text)}. <b>Now: ${esc(b.text)}</b></li>`).join('')}${x.same.length?`<li>${esc(x.same.map(([a])=>a.title).join(', '))}: looked at again, same answer</li>`:''}<li>${x.left?plural(x.left,'answer')+' never touched':'Every answer rested on it'}</li></ul>`}</li>`).join('')+`<li><p>First answers worked out, ${clock(first)}</p></li>`;
 $('#note').textContent=noteText(d);$('#told').textContent=told;
 const bar=$('#bar');bar.hidden=!wait.length;
 if(wait.length){const hit=new Set(wait.flatMap(e=>O.reach(d.op,e.fact))),n=d.op.decisions.length;$('#barsay').innerHTML=`<b>${esc(wait.map(e=>factOf(d,e.fact).label+': '+moved(d,e)).join('. '))}.</b> ${plural(hit.size,'answer')} ${hit.size===1?'rests':'rest'} on that. ${n-hit.size?(n-hit.size)+' '+(n-hit.size===1?'stands':'stand')+' as '+(n-hit.size===1?'it is':'they are')+'.':'Every answer here does.'}`;}
 for(const e of document.querySelectorAll('#goods [data-k]')){const k=tab+e.dataset.k,h=e.style.height,was=level.get(k);if(was!==undefined&&was!==h&&!calm)e.animate([{height:was},{height:h}],{duration:650,easing:'cubic-bezier(.3,.7,.2,1)'});level.set(k,h);}
 drawHow(d);drawn++;if(focus)document.getElementById(focus)?.focus({preventScroll:true});
}
/* How it is wired: every number on the left, every answer on the right, and what one number can reach. */
function drawHow(d){
 const facts=d.op.facts,ans=d.op.decisions,pick=facts.some(f=>f.id===chosen)?chosen:d.op.view.changes[0].fact,hit=O.reach(d.op,pick),label=factOf(d,pick).label;
 $('#map').innerHTML=`<div class="col"><h3>Numbers people give</h3>${facts.map(f=>`<button id="map-${f.id}" data-map="${f.id}" aria-pressed="${f.id===pick}">${esc(f.label)}</button>`).join('')}</div><div class="col"><h3>Answers worked out</h3>${ans.map(x=>`<span id="map-${x.id}"${hit.includes(x.id)?' class="hit"':''}>${esc(x.title)}</span>`).join('')}</div><svg aria-hidden="true"></svg>`;
 $('#mapsay').innerHTML=`<b>${esc(label)} reaches ${hit.length} of ${ans.length} answers.</b> ${ans.length-hit.length?ans.length-hit.length===1?'The other one is never touched when it changes.':`The other ${ans.length-hit.length} are never touched when it changes.`:'Everything here rests on it.'}`;wires(d,pick,hit);
}
function wires(d,pick,hit){
 const svg=$('#map svg');if(!svg)return;const o=svg.getBoundingClientRect(),at=id=>{const r=document.getElementById('map-'+id).getBoundingClientRect();return{l:r.left-o.left,r:r.right-o.left,y:r.top-o.top+r.height/2};};
 const lines=[];for(const x of d.op.decisions){const b=at(x.id);for(const u of x.uses){const a=at(u),m=(a.r+b.l)/2;lines.push([u===pick,`M${a.r} ${a.y}C${m} ${a.y} ${m} ${b.y} ${b.l} ${b.y}`]);}
  for(const t of x.takes||[]){const a=at(t.from),w=Math.min(30,8+Math.abs(b.y-a.y)*.12);lines.push([hit.includes(t.from),`M${a.r} ${a.y}C${a.r+w} ${a.y} ${b.r+w} ${b.y} ${b.r} ${b.y}`]);}}
 svg.innerHTML=lines.sort((a,b)=>a[0]-b[0]).map(([on,p])=>`<path d="${p}"${on?' class="on"':''}/>`).join('');
}
new ResizeObserver(()=>{const d=desk();if(d&&$('#map svg')){const p=$('#map [aria-pressed=true]')?.dataset.map;if(p)wires(d,p,O.reach(d.op,p));}}).observe($('#map'));
window.AXMPage={
 idle:()=>new Promise(r=>{const f=()=>busy?setTimeout(f,15):r();f();}),drawn:()=>drawn,
 async begin(id){await this.idle();if(!aside)aside={tab,id,desk:desks[id],opened:[...opened],resumed};tab=id;desks[id]=await fresh(FILES.find(o=>o.id===id));opened.clear();told='';resumed=false;level.clear();draw();},
 async end(stay){if(!aside)return;await this.idle();const a=aside;aside=null;if(!stay||a.desk.log.length){desks[a.id]=a.desk;tab=a.tab;opened.clear();a.opened.forEach(x=>opened.add(x));resumed=a.resumed;told='';}level.clear();draw();keep();}
};
async function keep(){if(aside)return;try{const recs={};for(const[k,d]of Object.entries(desks))if(d.log.length)recs[k]=await O.save(d);snap={tab,recs};localStorage.setItem(KEY,JSON.stringify(snap));}catch(e){}}
const act=fn=>async(...a)=>{if(busy)return;busy=true;try{await fn(...a);}catch(e){told=e.message;}busy=false;draw();keep();};
const record=act(async(id,values,who,note)=>{told='';resumed=false;await O.change(desk(),id,values,who,note);});
const settle=act(async()=>{await O.work(desk());if(!aside)$('#say').scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});});
const undo=act(async()=>{const d=desk(),i=d.log.map(e=>e.kind).lastIndexOf('work');let j=i-1;const back=[];while(j>=0&&d.log[j].kind==='change')back.push(d.log[j--]);for(const e of back)await O.change(d,e.fact,e.from,e.who,'Put back to the earlier value.');await O.work(d);});
const reset=act(async()=>{told='';resumed=false;desks[tab]=await fresh(FILES.find(o=>o.id===tab));});
const fresh=o=>{const n=new Date(),day=n.getFullYear()+'-'+String(n.getMonth()+1).padStart(2,'0')+'-'+String(n.getDate()).padStart(2,'0');return O.open(O.dated(o,day),DIGEST);};
const recheck=act(async()=>{const r=await O.load(await O.save(desk()),DIGEST);told=plural(r.answers,'answer')+' worked out again from the numbers underneath, replaced ones included. Every one matches.';});
const alter=act(async()=>{
 const rec=await O.save(desk()),id=orders(desk())[0],box=rec.boxes[id],x=box.decisions.at(-1),r=x.rules[0];r.left=(r.left||0)+10;
 const{sha256:_a,...xb}=x;x.sha256=await E.hash(xb);const{sha256:_b,...bb}=box;box.sha256=await E.hash(bb);const{sha256:_c,...rb}=rec;rec.sha256=await E.hash(rb);
 try{await O.load(rec,DIGEST);told='The altered answer got through.';}catch(e){told='Added 10 cases to a saved answer and resealed the file. It would not open: that answer no longer follows from its numbers.';}
});
const saveFile=act(async()=>{
 const data=JSON.stringify(await O.save(desk())),filename=desk().op.id+'-record.json';let ok=false;
 try{const dl=window.claude?.use?await window.claude.use('downloads'):null;if(dl){await dl.save({filename,data});ok=true;}}catch(e){told='The save was declined.';return;}
 if(!ok&&!window.claude){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'application/json'}));a.download=filename;a.click();ok=true;}
 told=ok?'Saved. Whoever opens it on this page sees the same state, and every answer is worked out again first.':'Saving is not available here. Copy the note instead.';
});
const openFile=act(async file=>{const r=await O.load(JSON.parse(await file.text()),DIGEST);if(!desks[r.desk.op.id])throw Error('That record belongs to a different operation.');tab=r.desk.op.id;desks[tab]=r.desk;told='Opened. '+plural(r.answers,'answer')+' worked out again and matched.';});
const copyNote=act(async()=>{try{await navigator.clipboard.writeText($('#note').textContent);told='Copied.';}catch(e){getSelection().selectAllChildren($('#note'));told='Selected. Copy it from here.';}});

document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;const c=b.dataset.try;
 if(b.dataset.tab){tab=b.dataset.tab;told='';resumed=false;level.clear();draw();keep();}
 else if(b.dataset.map){chosen=b.dataset.map;drawHow(desk());$('#map-'+chosen).focus({preventScroll:true});}
 else if(c!==undefined){const p=O.offers(desk()).find(x=>x.index===+c);record(p.fact,p.values,p.who,p.note);}
 else({work:settle,undo,reset,recheck,alter,save:saveFile,copy:copyNote,pick:()=>$('#file').click()})[b.id]?.();
});
document.addEventListener('submit',e=>{
 e.preventDefault();const f=e.target,d=desk(),spec=factOf(d,f.dataset.fact),now=O.fact(d,spec.id).values,v={...now},err=f.querySelector('.err');err.hidden=true;
 for(const x of spec.fields){const t=f.elements[x.id].value.trim();if(x.choices)v[x.id]=x.choices[t][0];else if(x.number){const n=t===''?null:Number(t.replace(/,/g,''));if(n!==null&&(!Number.isFinite(n)||n<0)){err.textContent=x.label+' needs a number, or leave it empty if nobody knows.';err.hidden=false;return;}v[x.id]=n;}else v[x.id]=t||now[x.id];}
 if(E.canonical(v)===E.canonical(now)){err.textContent='That is already the number on record.';err.hidden=false;return;}
 const who=f.elements._who.value.trim();if(!who){err.textContent='Say who this comes from.';err.hidden=false;return;}record(spec.id,v,who,'');
});
document.addEventListener('toggle',e=>{const t=e.target;if(t.id&&t.tagName==='DETAILS')t.open?opened.add(t.id):opened.delete(t.id);},true);
$('#file').addEventListener('change',e=>{if(e.target.files[0])openFile(e.target.files[0]);e.target.value='';});

async function start(state){
 let from=state&&state.recs?state:null;if(!from)try{from=JSON.parse(localStorage.getItem(KEY));}catch(e){}
 for(const o of FILES){desks[o.id]=await fresh(o);const rec=from?.recs?.[o.id];
  if(rec)try{const r=await O.load(rec,DIGEST);if(E.canonical(r.desk.op.decisions)===E.canonical(o.decisions)){desks[o.id]=r.desk;if(o.id===(from.tab||tab))resumed=true;}}catch(e){}}
 if(from?.tab&&desks[from.tab])tab=from.tab;draw();if(location.hash==='#how')$('#how').scrollIntoView();window.claude?.hot?.snapshot?.(()=>snap);
}
window.claude?.hot?.ready?window.claude.hot.ready(start):start(window.claude?.hot?.data);
}
