export const LIVE_SCHEMA='axm.brad-live-comparison/1';
export const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?'{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
export async function digestBytes(bytes){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');}
export async function digest(value){return digestBytes(new TextEncoder().encode(typeof value==='string'?value:canonical(value)));}
export async function retainedContent(value){
 if(typeof value.content_utf8==='string')return value.content_utf8;
 if(value.content_gzip_base64){const bytes=Uint8Array.from(atob(value.content_gzip_base64),c=>c.charCodeAt(0));return await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text();}
 throw new Error('The retained artifact body is missing.');
}
export async function retainedBody(value){return typeof value.body_utf8==='string'?value.body_utf8:retainedContent({content_gzip_base64:value.body_gzip_base64});}
export async function retainedRecord(value){const text=typeof value.record_utf8==='string'?value.record_utf8:await retainedContent({content_gzip_base64:value.record_gzip_base64});if(value.record_sha256&&await digest(text)!==value.record_sha256)throw new Error('The compressed operating record changed.');return text;}
export async function retainedTransportFile(value,bytes){if(value.schema!=='axm.brad-live-transport-file/1'||bytes.byteLength!==value.gzip_bytes||await digestBytes(bytes)!==value.gzip_sha256)throw new Error('The compressed transport file changed.');const text=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text();if(new TextEncoder().encode(text).length!==value.record_bytes||await digest(text)!==value.record_sha256)throw new Error('The transported native record changed.');return text;}
export async function retainedTransportParts(value,parts){if(value.schema!=='axm.brad-live-transport-parts/1'||!Array.isArray(value.parts)||parts.length!==value.parts.length)throw new Error('The native transport parts are incomplete.');const joined=new Uint8Array(value.gzip_bytes);let offset=0;for(let i=0;i<parts.length;i++){const part=value.parts[i],bytes=parts[i];if(bytes.byteLength!==part.bytes||await digestBytes(bytes)!==part.sha256)throw new Error('A native transport part changed: '+part.file);joined.set(bytes,offset);offset+=bytes.byteLength;}if(offset!==joined.byteLength)throw new Error('The native transport length changed.');return retainedTransportFile({...value,schema:'axm.brad-live-transport-file/1'},joined);}
export async function gzipBase64(text){const bytes=new Uint8Array(await new Response(new Blob([text]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()),parts=[];for(let i=0;i<bytes.length;i+=16384)parts.push(String.fromCharCode(...bytes.subarray(i,i+16384)));return btoa(parts.join(''));}
const need=(condition,message)=>{if(!condition)throw new Error(message);};
const near=(a,b)=>Number.isFinite(Number(a))&&Number.isFinite(Number(b))&&Math.abs(Number(a)-Number(b))<1e-7;
const identity=value=>Array.isArray(value)?value[0]:value;
export function parseSnapshot(value){return value?.content_utf8?JSON.parse(value.content_utf8):null;}
export async function parseEvent(value){return {...JSON.parse(await retainedBody(value)),sha256:value.sha256};}
export function fulfilled(snapshot){const b=snapshot?.balances;return !!b&&b.required>0&&near(b.accepted,b.required)&&near(b.native_delivered,b.required)&&near(b.outstanding,0)&&near(b.native_outstanding,0)&&near(b.transit,0)&&near(b.reserved,0)&&!(snapshot.resource_reservations||[]).length;}
export function reconstructSnapshot(snapshot){
 if(!snapshot)return null;
 const locations=snapshot.native_ids?.locations,moves=snapshot.native_moves,quants=snapshot.quants;
 need(locations&&Array.isArray(moves)&&Array.isArray(quants),'Native stock evidence is incomplete for '+snapshot.cell);
 const physical=['warehouse','transit','accepted','quarantine'],totals=Object.fromEntries(physical.map(k=>[k,0])),seen=new Set();let done=0;
 for(const move of moves){need(!seen.has(move.id),'A native movement appears twice.');seen.add(move.id);if(move.state!=='done')continue;done++;const q=Number(move.quantity);need(Number.isFinite(q)&&q>=0,'Invalid native movement quantity.');for(const k of physical){if(identity(move.location_id)===locations[k])totals[k]-=q;if(identity(move.location_dest_id)===locations[k])totals[k]+=q;}}
 for(const k of physical){const quant=quants.filter(q=>identity(q.location_id)===locations[k]).reduce((n,q)=>n+Number(q.quantity),0);need(near(totals[k],quant)&&near(totals[k],snapshot.balances[k]),'Native '+k+' movements, quants and retained balance disagree in '+snapshot.cell);}
 totals.reserved=quants.filter(q=>identity(q.location_id)===locations.warehouse).reduce((n,q)=>n+Number(q.reserved_quantity||0),0);
 totals.required=(snapshot.order_lines||[]).reduce((n,line)=>n+Number(line.product_uom_qty),0);
 totals.native_delivered=(snapshot.order_lines||[]).reduce((n,line)=>n+Number(line.qty_delivered),0);
 totals.outstanding=Math.max(0,totals.required-totals.accepted);totals.native_outstanding=Math.max(0,totals.required-totals.native_delivered);
 totals.opening=Object.values(snapshot.source_credits||{}).filter(x=>x.kind==='opening').reduce((n,x)=>n+Number(x.quantity),0);
 totals.observed=Object.values(snapshot.source_credits||{}).filter(x=>x.kind==='observation').reduce((n,x)=>n+Number(x.quantity),0)+Object.values(snapshot.source_revisions||{}).reduce((n,x)=>n+Number(x.quantity_delta),0);
 totals.conservation_error=totals.opening+totals.observed-physical.reduce((n,k)=>n+totals[k],0);
 for(const k of ['reserved','required','native_delivered','outstanding','native_outstanding','opening','observed','conservation_error'])need(near(totals[k],snapshot.balances[k]),'The native '+k+' does not reconstruct in '+snapshot.cell);
 need(near(totals.native_delivered,totals.accepted),'The native sale delivery differs from accepted stock.');need(near(totals.conservation_error,0),'Source credits and physical stock do not conserve.');
 return {...totals,completed_moves:done};
}
export function deriveSource(window){
 const bad=[],counts={};
 const pick=(row,path)=>row.nodes.find(n=>n.path===path);
 for(const tag of ['FL-401','CP-402','LB-403','CK-404']){
  counts[tag]={};for(const field of ['ProdProcessedCount','ProdConsumedCount','ProdDefectiveCount']){
   const path=tag+'/Admin/'+field,a=pick(window.opening,path),b=pick(window.closing,path);
   if(!a||!b||!/^Good/.test(a.status_name)||!/^Good/.test(b.status_name)||!Number.isFinite(a.numeric_count)||!Number.isFinite(b.numeric_count)||b.numeric_count<a.numeric_count){bad.push(path);counts[tag][field]=null;}else counts[tag][field]=b.numeric_count-a.numeric_count;
  }
 }
 const intake=counts['FL-401'].ProdConsumedCount,rejected=Object.values(counts).reduce((n,x)=>n+(x.ProdDefectiveCount??0),0),pct=!bad.length&&intake>0?100*rejected/intake:null;
 return {window_id:window.window_id,source_epoch:window.source_epoch,stream_id:window.stream_id,observed_start:window.observed_start,observed_end:window.observed_end,samples:window.samples,case_delta:counts['CK-404'].ProdProcessedCount,intake,rejected,reject_percent:pct,bad_paths:bad,counts};
}
export function reconstructSourceAndReceiving(snapshot,windows,evidence){
 let credited=0,inspections=0,caseCount=0,accepted=0,rejected=0;
 const seenCases=new Set(),used={};
 for(const [wid,credit] of Object.entries(snapshot.source_credits||{})){
  const source=windows.get(wid);need(source&&credit.evidence_sha256===source.sha256&&credit.source_epoch===source.source_epoch,'A source credit lacks its original observed window.');
  const derived=deriveSource(source),permitted=derived.bad_paths.length?0:derived.case_delta;
  need(near(credit.quantity,permitted),'The native credit differs from the qualified raw counter delta in '+snapshot.cell);
  const lot=snapshot.lots[wid],revisions=Object.values(snapshot.source_revisions||{}).filter(r=>r.source_id===wid);let quantity=Number(credit.quantity),pct=derived.reject_percent;
  for(const revision of revisions){
   const rec=evidence.get(revision.evidence_sha256);need(rec?.schema==='brad.live.reconciliation.v1'&&rec.window_id===wid,'Source reconciliation evidence is missing.');
   const p=rec.proof;need(p.window_sha256===source.sha256&&p.source_epoch===source.source_epoch,'Source reconciliation belongs to another observation.');
   need(near(p.produced_cases,p.redundant_good_counter_delta)&&p.independent_case_counter_agrees===true,'The independent source counters disagree.');
   need(near(p.produced_cases,p.last_case_serial-p.first_case_serial+1),'The corrected source quantity does not match its serialized extent.');
   need(near(Number(revision.quantity_delta)+quantity,p.produced_cases),'A source correction does not produce its independently observed quantity.');
   quantity+=Number(revision.quantity_delta);const counts=p.machine_deltas,bottles=counts['FL-401'].consumed,bad=['FL-401','CP-402','LB-403','CK-404'].reduce((n,k)=>n+counts[k].rejected,0);
   need(near(bottles,p.inspection_basis.filler_consumed)&&near(bad,p.inspection_basis.rejected_bottles),'Corrected quality does not reconstruct from its independent station counts.');pct=bottles?100*bad/bottles:null;
  }
  need(near(lot.credited_quantity,quantity),'Lot stock differs from its source credits and corrections.');need(pct===null?lot.reject_percent===null:near(lot.reject_percent,pct),'Lot quality differs from the retained observations.');credited++;
 }
 for(const dispatch of Object.values(snapshot.dispatches||{}))for(const part of dispatch.sources||[])used[part.window_id]=(used[part.window_id]||0)+Number(part.quantity);
 for(const [wid,lot] of Object.entries(snapshot.lots||{}))need(near(lot.used,used[wid]||0),'The source lot use differs from native dispatch portions.');
 for(const [id,receipt] of Object.entries(snapshot.receipts||{})){
  const raw=evidence.get(receipt.sha256),dispatch=snapshot.dispatches[id];need(raw?.schema==='brad.live.receipt.v1'&&raw.dispatch_id===receipt.receipt_id&&raw.order_id===snapshot.order.id,'Independent receiving evidence is missing or belongs to another order.');
  need(dispatch?.move_ids.includes(raw.odoo_move_id),'Receiving evidence is not bound to the actual native dispatch.');
  let yes=0,no=0;const portions={};
  for(const item of raw.cases){need(!seenCases.has(item.case_id),'One serialized case is received twice in '+snapshot.cell);seenCases.add(item.case_id);const source=windows.get(item.window_id);need(source&&item.case_id.startsWith(source.source_epoch+':'),'A received case belongs to another source epoch.');need(typeof item.accepted==='boolean','A serialized receiving verdict is missing.');if(item.accepted)yes++;else no++;portions[item.window_id]=(portions[item.window_id]||0)+1;}
  need(near(raw.cases.length,raw.observed_quantity)&&near(raw.observed_quantity,dispatch.quantity),'The inspected case count differs from dispatch.');
  for(const part of dispatch.sources)need(near(portions[part.window_id],part.quantity),'The received source portions differ from dispatch.');
  need(Object.keys(portions).length===dispatch.sources.length,'Receiving introduces an unassigned source lot.');
  need(near(yes,raw.accepted_quantity)&&near(no,raw.rejected_quantity)&&near(yes,receipt.accepted)&&near(no,receipt.rejected),'Serialized verdicts do not reconstruct the retained receiving quantities.');
  if(receipt.applied){accepted+=yes;rejected+=no;}inspections++;caseCount+=raw.cases.length;
 }
 need(near(accepted,snapshot.balances.accepted)&&near(rejected,snapshot.balances.quarantine),'Applied receiving evidence differs from physical accepted and quarantined stock.');
 return {credited_lots:credited,serialized_receipts:inspections,serialized_cases:caseCount};
}
export async function indexRecord(data){
 const artifacts=new Map((data.artifacts||[]).map(a=>[a.id,{...a}]));
 for(const artifact of artifacts.values())if(artifact.kind==='customer-event')artifact.parsed=JSON.parse(await retainedContent(artifact));
 const cells=[];for(const c of data.cells){const native_events=[];for(const event of c.events)native_events.push(await parseEvent(event));cells.push({...c,initial_state:parseSnapshot(c.initial),state:parseSnapshot(c.current),native_events});}
 const sources=[];for(const s of data.source_windows||[]){const window=JSON.parse(await retainedBody(s));sources.push({...s,window,derived:deriveSource(window)});}
 return {cells,artifacts,sources,sourceById:new Map(sources.map(s=>[s.id,s])),cellById:new Map(cells.map(c=>[c.id,c]))};
}
export async function verifyLiveRecord(data,recordText=null){
 need(data?.schema===LIVE_SCHEMA,'This file is not a live continuing-operation record.');
 need(data.experiment?.required_cells===data.cells?.length,'The registered order count changed.');
 const required=(data.requirements||[]).map(r=>r.id);need(new Set(required).size===required.length&&required.length===16,'The full sixteen-requirement contract is required.');
 const ids=new Set(),matrix=new Set(),evidence=new Map();let events=0,snapshots=0,handoffs=0,completed=0,sourceCorrections=0,creditedLots=0,serializedReceipts=0,serializedCases=0;
 for(const artifact of data.artifacts||[]){const text=await retainedContent(artifact);need(await digest(text)===artifact.sha256,'A retained artifact changed: '+artifact.path);if(artifact.kind==='receiving-evidence'){const raw=JSON.parse(text);if(raw.sha256)evidence.set(raw.sha256,raw);}}
 const windows=new Map();
 for(const source of data.source_windows||[]){const body=await retainedBody(source);need(await digest(body)===source.sha256,'A fresh source window changed: '+source.id);const w=JSON.parse(body);need(w.window_id===source.id&&w.source_epoch===source.source_epoch,'Source identity changed.');need(Date.parse(w.observed_start)>=Date.parse(data.experiment.source_registered_at),'A source window predates the live source registration.');windows.set(source.id,{...w,sha256:source.sha256});}
 for(const cell of data.cells){
  need(!ids.has(cell.id),'Duplicate native order cell.');ids.add(cell.id);matrix.add(cell.architecture+'/'+cell.model_key+'/'+cell.condition_id);
  let prior=null;
  for(const key of ['initial','current'])if(cell[key]){need(await digest(cell[key].content_utf8)===cell[key].sha256,'A native '+key+' snapshot changed.');const s=JSON.parse(cell[key].content_utf8);need(s.cell===cell.id,'A snapshot belongs to another order.');reconstructSnapshot(s);snapshots++;}
  const eventIds=new Set();
  for(const record of cell.events){
   const body=await retainedBody(record);need(await digest(body)===record.sha256,'A native event changed in '+cell.id);const event=JSON.parse(body);
   need(!eventIds.has(event.id)&&event.id.startsWith(cell.id+'/'),'A native event identity is duplicated or belongs elsewhere.');eventIds.add(event.id);
   need(event.previous_sha256===prior,'The native event chain is broken in '+cell.id);prior=record.sha256;
   for(const s of [event.before,event.after]){reconstructSnapshot(s);snapshots++;}
   if(event.kind==='custody'&&event.native_refs.outstanding_at_transfer>0)handoffs++;
   if(event.kind==='reconcile_source'&&event.native_refs.quantity_delta)sourceCorrections++;
   events++;
  }
  const current=parseSnapshot(cell.current);if(fulfilled(current))completed++;
  for(const [wid,lot] of Object.entries(current?.lots||{})){const source=windows.get(wid);need(source&&source.source_epoch===cell.source_epoch&&lot.window_sha256===source.sha256,'A credited lot lacks its exact fresh source window.');}
  if(current){const sourceProof=reconstructSourceAndReceiving(current,windows,evidence);creditedLots+=sourceProof.credited_lots;serializedReceipts+=sourceProof.serialized_receipts;serializedCases+=sourceProof.serialized_cases;}
 }
 need(matrix.size===data.cells.length,'A model, architecture and condition cell appears twice.');
 const expected=Object.keys(data.experiment.models).length*data.experiment.conditions.length*2;need(data.cells.length===expected,'The crossed comparison matrix is incomplete.');
 const runs=data.runs||[],runIds=runs.map(r=>r.run_id);need(new Set(runIds).size===runIds.length,'A native model invocation is counted twice.');
 if(data.costs?.all_runs_accounted)need(canonical([...data.costs.run_ids].sort())===canonical([...runIds].sort()),'The token ledger does not cover the actual invocations.');
 return {schema:LIVE_SCHEMA,record_sha256:await digest(recordText??canonical(data)),cells:data.cells.length,events,native_snapshots:snapshots,fulfilled_cells:completed,unfinished_handoffs:handoffs,nonzero_source_corrections:sourceCorrections,source_windows:windows.size,credited_lots:creditedLots,serialized_receipts:serializedReceipts,serialized_cases:serializedCases,retained_artifacts:(data.artifacts||[]).length,model_runs:runs.length,all_runs_accounted:!!data.costs?.all_runs_accounted,all_usage_terminal_complete:!!data.costs?.all_usage_terminal_complete,integrity_passed:true,checked_at:new Date().toISOString()};
}
export async function verifyLiveDelivery(value,data,recordText){
 if(!value)return {status:'OPEN',requirements:data.requirements.map(r=>({id:r.id,status:'pending'}))};
 need(value.schema==='axm.brad-live-delivery/1','Unknown live delivery return.');need(value.record_sha256===await digest(recordText),'The native outcome return belongs to another retained operation.');
 const source=value.native_outcome_source;need(source?.content_utf8&&await digest(source.content_utf8)===source.sha256,'The native outcome return changed.');
 const view=JSON.parse(source.content_utf8),bound=data.experiment.outcome;
 need(view.outcome_id===bound.outcome_id&&view.contract_sha256===bound.contract_sha256,'The delivered outcome changed the governing contract.');
 need(view.request===data.experiment.request,'The governing request changed.');
 const expected=data.requirements.map(r=>r.id).sort();need(canonical(expected)===canonical([...(view.requirement_ids||[])].sort()),'The complete acceptance requirements changed.');
 for(const r of data.requirements){const original=(view.requirements||[]).find(x=>x.id===r.id);need(original&&original.description===r.description,'An acceptance requirement changed: '+r.id);}
 const delivered=view.status==='delivered'&&view.delivered===true&&!(view.pending_requirement_ids||[]).length;
 if(delivered){for(const id of expected)need((view.requirement_status||[]).some(r=>r.id===id&&/^(passed|verified)$/.test(r.status)),'The delivery lacks a verified requirement: '+id);need(data.cells.every(c=>fulfilled(parseSnapshot(c.current))),'A delivered operation has an unfinished customer obligation.');need(data.costs?.all_runs_accounted,'A delivered operation has incomplete model-use coverage.');}
 return {status:delivered?'DELIVERED':'OPEN',native_outcome:view,requirements:(view.requirement_status||[]).map(r=>({id:r.id,status:delivered?'verified':r.status})),source_sha256:source.sha256};
}
export async function makeWorkspace(recordText,sources,deliveryReturn=null){const kept=sources?{...sources,html:sources.html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,tag=>tag.includes('src="live-operation.js"')?tag:'')}:sources,record=new TextEncoder().encode(recordText).length>32000000?{record_gzip_base64:await gzipBase64(recordText),record_sha256:await digest(recordText)}:{record_utf8:recordText};return {schema:'axm.brad-live-workspace/1',...record,sources:kept,delivery_return:deliveryReturn};}
export async function makePortableHTML(recordText,sources,deliveryReturn=null){
 need(sources?.core&&sources?.ui&&sources?.css&&sources?.html,'Portable replay requires its interface and verification code.');
 const inline=s=>s.replace(/^import .*;\s*$/gm,'').replace(/^export /gm,'');
 const workspace=await makeWorkspace(recordText,sources,deliveryReturn);sources=workspace.sources;const payload=JSON.stringify(workspace).replace(/</g,'\\u003c');const js=inline(sources.core)+'\n'+inline(sources.ui);
 return sources.html.replace('<link rel="stylesheet" href="live-operation.css">','<style>'+sources.css+'</style>').replace('<script type="module" src="live-operation.js"></script>','').replace('</body>',`<script type="application/json" id="live-operation-package">${payload}</script><script type="module">${js.replace(/<\/script/gi,'<\\/script')}</script></body>`);
}
