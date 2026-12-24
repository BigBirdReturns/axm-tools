/* The walk. One list of steps with two ways through it: the page plays them with the narrator, or you press them yourself.
   The film is a recording of the first way. Nothing in here is about one plant. */
{
const S=window.AXM_SHOW,P=window.AXMPage;
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x);};
const card=$('#walk'),line=$('#walksay'),ask=$('#walkask'),acts=$('#walkacts'),holder=$('#rings'),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
let mode='',pressed=false,step=-1,list=[],done=0,ring=null,slide=null,sound=null,heard=false,base=0,mark=0,paused=false,loop=0,film=false,run=0;

/* Everything the narrated way does, in time order. A picture is brought into view just before the word that names it. */
function events(){
 const out=[];
 S.beats.forEach((b,n)=>{
  out.push({t:n?b.t0-.1:0,do:'say',n});
  for(const[t,sel,seen]of b.ring||[]){if(!seen)out.push({t:t-.85,do:'see',sel});out.push({t:t-.1,do:'ring',sel,seen});}
  if(b.press){out.push({t:b.press[0]-.1,do:'aim'});out.push({t:b.press[0]+.2,do:'press',sel:b.press[1]});}
  out.push({t:b.t1+.4,do:'clear'});
 });
 if(film&&S.close)out.push({t:S.beats[S.beats.length-1].t1+.7,do:'close'});
 return out.map((e,i)=>[e,i]).sort(([a,i],[b,j])=>a.t-b.t||i-j).map(([e])=>e);
}
const room=()=>{const bar=$('#bar');return[10,innerHeight-(card.hidden?0:card.offsetHeight)-(bar.hidden?0:bar.offsetHeight)-10];};
const boxes=sel=>all(sel).map(e=>e.getBoundingClientRect()).filter(r=>r.width&&r.height);
const inside=sel=>{const[a,b]=room(),r=boxes(sel);return r.length>0&&($(sel).closest('#bar')||r.every(x=>x.top>=a-2&&x.bottom<=b+2));};
function bring(sel,t){
 const e=$(sel);if(!e||inside(sel))return;const[a,b]=room(),r=e.getBoundingClientRect(),h=b-a;
 const to=clamp(scrollY+(r.height>h*.8?r.top-a-8:r.top+r.height/2-(a+h/2)),0,document.documentElement.scrollHeight-innerHeight);
 if(Math.abs(to-scrollY)<4)return;ring=null;if(calm&&!film)scrollTo(0,to);else slide={from:scrollY,to,t};
}
function paint(t){
 if(slide){const k=ease((t-slide.t)/.8);scrollTo(0,slide.from+(slide.to-slide.from)*k);if(k>=1)slide=null;}
 const r=ring&&!slide?boxes(ring.sel):[];while(holder.children.length<r.length)holder.append(document.createElement('i'));
 [...holder.children].forEach((e,n)=>{
  const b=r[n];if(!b){e.style.opacity=0;return;}
  const pad=ring.aim===undefined?7:7-6*ease((t-ring.aim)/.25),on=clamp((t-ring.t)/.18,0,1)*(ring.off===undefined?1:clamp(1-(t-ring.off)/.2,0,1));
  Object.assign(e.style,{opacity:on,left:b.left+scrollX-pad+'px',top:b.top+scrollY-pad+'px',width:b.width+2*pad+'px',height:b.height+2*pad+'px'});
 });
}
async function press(sel){const e=$(sel);if(!e||e.disabled)return;e.click();await P.idle();}
async function play(t){
 while(done<list.length&&list[done].t<=t){
  const e=list[done++],me=run;
  if(e.do==='say'){step=e.n;line.textContent=S.beats[e.n].say;}
  else if(e.do==='close'){line.textContent=S.close;ring=null;}
  else if(e.do==='see')bring(e.sel,t);
  else if(e.do==='ring'){if(!e.seen||inside(e.sel))ring={sel:e.sel,t};}
  else if(e.do==='aim'){if(ring)ring.aim=t;}
  else if(e.do==='press'){await press(e.sel);if(me!==run)return;ring=null;}
  else if(ring&&ring.off===undefined)ring.off=t;
 }
 paint(t);
}
const last=S&&S.beats[S.beats.length-1].t1+1.4;
const now=()=>paused?base:base+(performance.now()-mark)/1000;
function buttons(...b){acts.innerHTML=b.map(([id,label,kind])=>`<button id="walk-${id}" class="${kind||'line'}">${label}</button>`).join('');}
function size(){document.documentElement.style.setProperty('--walk',card.hidden?'0px':card.offsetHeight+'px');}

async function begin(m){   // the caller has already dealt with the sound
 run++;cancelAnimationFrame(loop);mode=m;step=-1;done=0;ring=slide=null;paused=false;ask.textContent='';line.textContent='';
 await P.begin(S.operation);card.hidden=false;card.dataset.mode=m;size();
}
async function watch(){
 // The sound has to start inside the press itself, or phones refuse it.
 let go=null;if(S.voice){sound=sound||new Audio(S.voice);try{sound.currentTime=0;}catch(e){}go=sound.play();go.catch(()=>{});}
 await begin('watch');const me=run;buttons(['pause','Pause'],['stop','Stop']);$('#walk-pause').focus({preventScroll:true});scrollTo(0,0);
 heard=false;try{await go;heard=!!S.voice;}catch(e){}if(me!==run)return;
 list=events();base=heard?sound.currentTime:0;mark=performance.now();
 const turn=async()=>{
  if(me!==run)return;
  if(heard&&!paused&&!sound.ended&&Math.abs(sound.currentTime-now())>.12){base=sound.currentTime;mark=performance.now();}
  const t=now();await play(t);if(me!==run)return;$('#walkbar').style.width=clamp(t/last,0,1)*100+'%';
  if(t>=last)return finish();loop=requestAnimationFrame(turn);
 };turn();
}
function hold(){paused?(mark=performance.now(),paused=false,heard&&sound.play().catch(()=>{})):(base=now(),paused=true,sound?.pause());$('#walk-pause').textContent=paused?'Play':'Pause';}
async function finish(){
 run++;mode='end';ring=null;paint(0);await P.end(false);scrollTo(0,0);card.dataset.mode='end';line.textContent='That was the page itself, on example numbers.';ask.textContent='';
 buttons(['try','Walk me through it','solid'],['watch','Watch again'],['stop','Close']);size();
}
async function stop(keep){run++;cancelAnimationFrame(loop);sound?.pause();ring=slide=null;paint(0);card.hidden=true;size();if(mode==='watch'||mode==='try')await P.end(keep);mode='';}

/* Your turn: the same steps, and the page waits for you to press. */
async function mine(){sound?.pause();await begin('try');scrollTo(0,0);const me=run;const turn=()=>{if(me!==run)return;paint(performance.now()/1000);loop=requestAnimationFrame(turn);};turn();show(0);}
function show(n){
 const b=S.beats[n];step=n;if(!b)return stop(true);const sel=b.press&&$(b.press[1])?b.press[1]:(b.ring.find(r=>!r[2])||b.ring[0])[1],end=n===S.beats.length-1;
 line.textContent=b.say;ask.textContent=b.ask||'';card.dataset.mode='try';
 buttons(...(b.press&&$(b.press[1])?[]:[['next',end?'Done':'Next','solid']]),...(end?[]:[['stop','Stop']]));size();
 pressed=false;point(sel);
}
function point(sel){const t=performance.now()/1000;ring=null;bring(sel,t);ring={sel,t:t+(slide?.8:0)};}
document.addEventListener('click',async e=>{
 const b=e.target.closest('button,summary');if(!b)return;
 const go={'go-watch':watch,'walk-watch':watch,'go-try':mine,'walk-try':mine,'walk-pause':hold,'walk-stop':()=>stop(false),'walk-next':()=>show(step+1)}[b.id];if(go)return go();
 const s=mode==='try'&&S.beats[step];
 if(s&&s.press&&!pressed&&e.target.closest(s.press[1])){
  const me=run,n=step,after=s.ring.find(r=>r[0]>s.press[0]&&!r[2]);pressed=true;ring=null;await new Promise(r=>setTimeout(r,60));await P.idle();await new Promise(r=>setTimeout(r,after?80:450));if(me!==run||step!==n)return;
  // Something to read first? Show it and wait. Otherwise move on.
  if(after){ask.textContent='';buttons(['next','Next','solid'],['stop','Stop']);size();point(after[1]);}else show(n+1);
 }
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&mode)stop(false);});
addEventListener('resize',size);
if(S){$('#ways').innerHTML=`<button id="go-watch">${S.voice?'Watch':'See it run'}, ${Math.max(1,Math.round(S.seconds/60))} min</button><button id="go-try">Walk me through it</button>`;
 /* For the recorder: the same walk, one still at a time. */
 window.AXMWalk={seconds:S.seconds,beats:S.beats,async film(){film=true;document.body.classList.add('film');await begin('watch');acts.innerHTML='';size();list=events();scrollTo(0,0);},
  async at(t){await play(t);for(const a of document.getAnimations()){a.from??=t;a.pause();a.currentTime=(t-a.from)*1000;}return JSON.stringify([line.textContent,scrollY,[...holder.children].map(e=>e.style.cssText),document.getAnimations().map(a=>a.currentTime),P.drawn()]);}};}
}
