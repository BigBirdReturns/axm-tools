'use strict';
const fs=require('fs');
const fsp=require('fs/promises');
const path=require('path');
const crypto=require('crypto');
const {spawn}=require('child_process');
const argv=process.argv.slice(2);
function arg(name){const at=argv.indexOf(name);if(at<0||!argv[at+1])throw new Error('Required '+name);return argv[at+1];}
const origin=arg('--url').replace(/\/?$/,'/');
const output=path.resolve(arg('--output'));
const chromePath=arg('--chrome');
const campaignId=arg('--campaign');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');

class CDP {
 constructor(socket){
  this.socket=socket;this.counter=0;this.pending=new Map();this.events=[];
  socket.addEventListener('message',event=>{
   const m=JSON.parse(event.data);
   if(m.id){const p=this.pending.get(m.id);if(p){clearTimeout(p.timer);this.pending.delete(m.id);m.error?p.reject(new Error(m.error.message)):p.resolve(m.result||{});}}
   else this.events.push(m);
  });
 }
 static async connect(url){
  const ws=new WebSocket(url);
  await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('Debug connection timeout')),10000);ws.addEventListener('open',()=>{clearTimeout(timer);resolve();},{once:true});ws.addEventListener('error',()=>reject(new Error('Debug connection error')),{once:true});});
  return new CDP(ws);
 }
 send(method,params={}){
  const id=++this.counter;
  return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{this.pending.delete(id);reject(new Error('Debug timeout: '+method));},20000);this.pending.set(id,{resolve,reject,timer});this.socket.send(JSON.stringify({id,method,params}));});
 }
 async evaluate(expression){
  const r=await this.send('Runtime.evaluate',{expression:typeof expression==='function'?'('+expression.toString()+')()':expression,returnByValue:true,awaitPromise:true});
  if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));
  return r.result.value;
 }
}

async function main(){
 await fsp.mkdir(output,{recursive:false});
 const profile=path.join(output,'chrome-profile');
 await fsp.mkdir(profile);
 const log=fs.openSync(path.join(output,'chrome.log'),'wx');
 const chrome=spawn(chromePath,['--headless=new','--remote-debugging-port=0','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--metrics-recording-only','--disable-dev-shm-usage','--window-size=1440,1000','--renderer-process-limit=1','--disable-gpu','--num-raster-threads=1','about:blank'],{stdio:['ignore',log,log]});
 const receipt={schema:'schism.research-data-exit-browser/1',started_at:new Date().toISOString(),checks:[],screenshots:[],pages:[],runtime_errors:[],resource_failures:[],default_browser_sandbox_preserved:true};
 let cdp;
 function check(name,pass,detail){receipt.checks.push({name,passed:!!pass,...(detail===undefined?{}:{detail})});if(!pass)throw new Error(name);}
 async function loaded(){
  for(let i=0;i<150;i++){if(await cdp.evaluate(()=>document.querySelector('#catalog-state')?.textContent==='Local catalog'))return;await pause(100);}
  throw new Error('Receiving catalogue did not load');
 }
 async function shot(name){
  const image=await cdp.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
  const bytes=Buffer.from(image.data,'base64');await fsp.writeFile(path.join(output,name+'.png'),bytes);
  receipt.screenshots.push({file:name+'.png',bytes:bytes.length,sha256:hash(bytes)});
 }
 try{
  let dev;
  for(let i=0;i<150;i++){if(chrome.exitCode!==null)throw new Error('Chrome exited '+chrome.exitCode);try{dev=(await fsp.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).trim().split('\n');break;}catch{}await pause(100);}
  if(!dev)throw new Error('Chrome startup deadline');
  const debug='http://127.0.0.1:'+dev[0];
  const version=await(await fetch(debug+'/json/version')).json();receipt.browser=version.Browser;receipt.node=process.version;
  const targets=await(await fetch(debug+'/json/list')).json();
  cdp=await CDP.connect(targets.find(x=>x.type==='page').webSocketDebuggerUrl);
  for(const d of ['Page','Runtime','Network','Log'])await cdp.send(d+'.enable');
  const api=await fetch(origin+'api/catalog');
  check('Reader HTTP source is PostgreSQL',api.ok&&api.headers.get('x-research-store')==='postgres');
  const catalog=await api.json();
  const newCampaign=catalog.campaigns.find(x=>x.id===campaignId);
  check('Receiving catalogue contains the new rescoring record',newCampaign&&newCampaign.record_class==='rescoring');
  for(const vp of [{id:'desktop',width:1440,height:1000,mobile:false},{id:'mobile',width:390,height:844,mobile:true}]){
   await cdp.send('Emulation.setDeviceMetricsOverride',{width:vp.width,height:vp.height,deviceScaleFactor:1,mobile:vp.mobile,screenWidth:vp.width,screenHeight:vp.height});
   await cdp.send('Emulation.setTouchEmulationEnabled',{enabled:vp.mobile});
   cdp.events=[];
   await cdp.send('Page.navigate',{url:origin});
   await loaded();
   check(vp.id+': original reader title',await cdp.evaluate(()=>document.title==='Research Studio'));
   const sourceCount=await cdp.evaluate(()=>Number(document.querySelector('[data-count="sources"]').textContent.replace(/,/g,'')));
   check(vp.id+': receiving source count',sourceCount===catalog.sources.length,{expected:catalog.sources.length,actual:sourceCount});
   for(const view of ['overview','sources','campaigns','vendors']){
    await cdp.evaluate('document.querySelector(\'[data-view="'+view+'"]\').click()');
    await pause(120);
    const page=await cdp.evaluate(()=>({heading:document.querySelector('#view-title').textContent,body:document.body.innerText,width:innerWidth,scroll:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,cards:document.querySelectorAll('.campaign-card').length,vendorRows:document.querySelectorAll('.vendor-table tbody tr').length}));
    receipt.pages.push({viewport:vp.id,view,heading:page.heading,width:page.width,scroll:page.scroll,cards:page.cards,vendorRows:page.vendorRows});
    check(vp.id+': '+view+' renders records',page.body.length>300&&page.heading.length>0);
    check(vp.id+': '+view+' fits viewport',page.scroll<=vp.width+1&&page.bodyWidth<=vp.width+1,{viewport:vp.width,document:page.scroll,body:page.bodyWidth});
    if(view==='campaigns'){
     check(vp.id+': newly written analysis is visible',page.body.includes(newCampaign.title)&&/rescoring/i.test(page.body));
     const replay=await cdp.evaluate(()=>{const slider=document.querySelector('[data-frame]');if(!slider)return null;slider.value=slider.max;slider.dispatchEvent(new Event('input',{bubbles:true}));return {max:slider.max,time:document.querySelector('[data-time]').textContent,caption:document.querySelector('.replay').innerText};});
     check(vp.id+': exact retained replay reaches final frame',replay&&Number(replay.max)===145&&replay.time.includes('146/146')&&replay.caption.includes('9 recorded objects'),replay);
     await cdp.evaluate(()=>document.querySelector('[data-play]').click());
     await pause(300);
     const advanced=await cdp.evaluate(()=>({value:Number(document.querySelector('[data-frame]').value),button:document.querySelector('[data-play]').textContent}));
     check(vp.id+': recorded playback advances',advanced.value>0&&advanced.value<145&&advanced.button==='Pause',advanced);
     await cdp.evaluate(()=>document.querySelector('[data-play]').click());
     await shot(vp.id+'-campaigns');
     await cdp.evaluate(()=>{const input=document.querySelector('#search');input.value='PostgreSQL';input.dispatchEvent(new Event('input',{bubbles:true}));});
     const searched=await cdp.evaluate(()=>({text:document.querySelector('#content').innerText,cards:document.querySelectorAll('.campaign-card').length}));
     check(vp.id+': successor analysis remains searchable',searched.text.includes(newCampaign.title)&&searched.cards>=1);
     await shot(vp.id+'-receiver-analysis');
     await cdp.evaluate(()=>document.querySelector('#clear-filters').click());
    }
    if(view==='vendors'){
     check(vp.id+': all original documentary vendors remain visible',page.vendorRows===catalog.vendors.length,{expected:catalog.vendors.length,actual:page.vendorRows});
     check(vp.id+': terms scope and exceptions remain visible',/SDK/.test(page.body)&&/exception/i.test(page.body)&&/negotiated/i.test(page.body));
     await shot(vp.id+'-vendors');
    }
   }
   await cdp.evaluate(()=>document.querySelector('[data-view="sources"]').click());
   const sourceId=await cdp.evaluate(()=>document.querySelector('[data-source]').dataset.source);
   await cdp.evaluate(()=>document.querySelector('[data-source]').click());
   const dialog=await cdp.evaluate(()=>({open:document.querySelector('#source-dialog').open,text:document.querySelector('#dialog-content').innerText}));
   const source=catalog.sources.find(x=>x.id===sourceId);
   check(vp.id+': original provenance dialog retains source hash',dialog.open&&source&&dialog.text.includes(source.sha256));
   await cdp.evaluate(()=>document.querySelector('#close-dialog').click());
   check(vp.id+': provenance dialog closes',await cdp.evaluate(()=>!document.querySelector('#source-dialog').open));
   await cdp.evaluate(()=>document.querySelector('#refresh').click());
   await loaded();
   check(vp.id+': refresh reads the receiving store',await cdp.evaluate(()=>document.querySelector('#catalog-state').textContent==='Local catalog'));
   const errors=cdp.events.filter(e=>e.method==='Runtime.exceptionThrown'||(e.method==='Log.entryAdded'&&e.params.entry.level==='error')||(e.method==='Runtime.consoleAPICalled'&&['error','assert'].includes(e.params.type)));
   const failures=cdp.events.filter(e=>(e.method==='Network.loadingFailed'&&e.params.errorText!=='net::ERR_ABORTED')||(e.method==='Network.responseReceived'&&e.params.response.status>=400));
   const external=cdp.events.filter(e=>e.method==='Network.requestWillBeSent'&&!e.params.request.url.startsWith(origin)&&!e.params.request.url.startsWith('data:'));
   receipt.runtime_errors.push(...errors);receipt.resource_failures.push(...failures);
   check(vp.id+': no runtime errors',errors.length===0);
   check(vp.id+': no failed reader resources',failures.length===0);
   check(vp.id+': reader makes no external requests',external.length===0);
  }
  receipt.passed=true;
 }catch(e){receipt.passed=false;receipt.error=String(e.stack||e);}
 finally{
  if(cdp){try{await cdp.send('Browser.close');}catch{}try{cdp.socket.close();}catch{}}
  if(chrome.exitCode===null){chrome.kill('SIGTERM');for(let i=0;i<50&&chrome.exitCode===null;i++)await pause(100);}
  if(chrome.exitCode===null){chrome.kill('SIGKILL');await pause(200);}
  fs.closeSync(log);
  receipt.completed_at=new Date().toISOString();receipt.owned_browser_stopped=chrome.exitCode!==null||chrome.signalCode!==null;
  if(!receipt.owned_browser_stopped)receipt.passed=false;
  await fsp.writeFile(path.join(output,'BROWSER.json'),JSON.stringify(receipt,null,2)+'\n');
  console.log(JSON.stringify({passed:receipt.passed,checks:receipt.checks.length,error:receipt.error||null}));
  process.exitCode=receipt.passed?0:1;
 }
}
main().catch(e=>{console.error(String(e.stack||e));process.exitCode=1;});
