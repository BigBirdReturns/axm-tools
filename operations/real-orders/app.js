/* Review recorded purchasing events. User decisions remain separate from source records. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const fmt = n => Number(n).toLocaleString('en-US');
  const SOURCE = '10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1';
  const PREFIX = 'axm-purchasing-review:v1:';
  const REVIEW_SCHEMA = 'axm.purchasing.review/1';
  const EXPORT_SCHEMA = 'axm.purchasing.reviews/1';
  const DECISIONS = {'follow-up':'Follow up','needs-context':'Needs context',expected:'Expected sequence',resolved:'Resolved in record'};
  const SHORT_RULES = {
    'order-after-vendor-invoice':'Order created after invoice date',
    'date-out-of-range':'Date outside the record range',
    'invoice-before-receipt':'Invoice recorded before receipt',
    'paid-before-receipt':'Payment cleared before receipt',
    'paid-without-invoice':'Payment cleared without invoice',
    'billed-on-consignment':'Billing recorded on consignment',
    'activity-on-deleted-line':'Activity on a deleted line'
  };
  const state = {api:null,manifest:null,queue:[],reviews:new Map(),filtered:[],page:0,selected:null,selectedRaw:null,dirty:false,opening:0,searching:0,storageOK:true};
  const PAGE_SIZE = 40;
  const el = (tag,text,cls) => {const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
  const instant = text => new Date(text).toISOString().replace('T',' ').slice(0,19)+' UTC';
  const isFlag = row => row.ruleFlag===true || (row.judged===true && row.rules?.length>0);
  function notice(text,error=false) {const n=$('notice');n.textContent=text;n.className='notice'+(error?' error':'');n.hidden=!text;}
  function validReview(r) {
    return r && r.schema===REVIEW_SCHEMA && r.source===SOURCE && typeof r.id==='string' && /^\d+_\d+$/.test(r.id) &&
      typeof r.caseSha256==='string' && /^[a-f0-9]{64}$/.test(r.caseSha256) &&
      typeof r.runSha256==='string' && /^[a-f0-9]{64}$/.test(r.runSha256) &&
      Object.hasOwn(DECISIONS,r.decision) && typeof r.note==='string' && r.note.trim().length>0 && r.note.length<=12000 &&
      typeof r.reviewer==='string' && r.reviewer.length<=120 && typeof r.updatedAt==='string' &&
      Number.isFinite(Date.parse(r.updatedAt));
  }
  function readReviews() {
    const result=new Map();let unreadable=0;
    try {
      for(let i=0;i<localStorage.length;i++) {
        const key=localStorage.key(i);if(!key || !key.startsWith(PREFIX))continue;
        try {const r=JSON.parse(localStorage.getItem(key));if(validReview(r)&&key===PREFIX+r.id)result.set(r.id,r);else unreadable++;}catch{unreadable++;}
      }
    } catch {state.storageOK=false;notice('This browser has disabled local storage. You can still inspect orders and export your review; saving requires local storage.',true);}
    state.reviews=result;
    $('saved-count').textContent=fmt(result.size)+' review'+(result.size===1?'':'s')+' saved';
    $('metric-reviewed').textContent=fmt(result.size);
    if(unreadable)notice(fmt(unreadable)+' saved review record(s) could not be read. Their stored contents were preserved.',true);
  }
  function queueLabel(row) {
    if(row.rules?.length)return row.rules.map(x=>SHORT_RULES[x]||x).join(' · ');
    if(row.stuck)return 'Open at dataset end · '+fmt(row.quietDays)+' days since last event';
    if(row.judged===false || row.standing==='return-or-credit')return 'Return or credit · separate review';
    return PurchaseFlow.STANDINGS[row.standing]?.[1]||'Saved review';
  }
  function filterQueue(reset=true) {
    if(reset)state.page=0;
    const scope=$('queue-scope').value, status=$('review-filter').value, rule=$('rule-filter').value;
    $('rule-filter').closest('label').hidden=scope!=='flags' && scope!=='all';
    let rows=state.queue;
    if(scope==='saved') {
      const indexed=new Map(state.queue.map(r=>[r.id,r]));
      rows=[...state.reviews.values()].map(r=>indexed.get(r.id)||{id:r.id,document:r.id.split('_')[0],item:r.id.split('_')[1],vendor:r.vendor||'',company:r.company||'',rules:[]});
    }
    state.filtered=rows.filter(row=>{
      const review=state.reviews.get(row.id);
      if(scope==='flags'&&!isFlag(row))return false;
      if(scope==='stuck'&&!row.stuck)return false;
      if(scope==='unjudged'&&row.judged!==false&&row.standing!=='return-or-credit')return false;
      if((scope==='flags'||scope==='all')&&rule&&!row.rules?.includes(rule))return false;
      if(status==='new'&&review)return false;
      if(status!=='new'&&status!=='all'&&review?.decision!==status)return false;
      return true;
    });
    state.page=Math.min(state.page,Math.max(0,Math.ceil(state.filtered.length/PAGE_SIZE)-1));
    renderQueue();
  }
  function renderQueue() {
    const list=$('queue-list');list.replaceChildren();
    const start=state.page*PAGE_SIZE, rows=state.filtered.slice(start,start+PAGE_SIZE);
    for(const row of rows) {
      const li=el('li'),button=el('button');button.type='button';button.dataset.orderId=row.id;
      button.setAttribute('aria-current',String(state.selected?.case.caseId===row.id));
      const id=el('span',undefined,'q-id');id.append(el('span',row.id.replace('_',' / ')));
      const review=state.reviews.get(row.id);if(review)id.append(el('span',DECISIONS[review.decision],'q-review'));
      button.append(id,el('span',[row.company,row.vendor].filter(Boolean).join(' · '),'q-meta'),el('span',queueLabel(row),'q-reason'));
      button.addEventListener('click',()=>chooseOrder(row.id,true));li.append(button);list.append(li);
    }
    if(!rows.length)list.append(el('li','No order lines match these filters.','quiet empty'));
    $('queue-count').textContent=fmt(state.filtered.length)+' line'+(state.filtered.length===1?'':'s')+' · '+({flags:'sequence flags',stuck:'open for over 90 days',unjudged:'returns and credits',saved:'saved reviews',all:'all queue categories'}[$('queue-scope').value]);
    const pages=Math.max(1,Math.ceil(state.filtered.length/PAGE_SIZE));
    $('page-number').textContent='Page '+(state.page+1)+' of '+fmt(pages);
    $('page-previous').disabled=state.page===0;
    $('page-next').disabled=state.page>=pages-1;
  }
  function formDirty() {state.dirty=true;$('save-message').textContent='Unsaved review';}
  function draft() {return {decision:$('review-decision').value,reviewer:$('reviewer').value,note:$('review-note').value};}
  async function chooseOrder(id,scroll=false) {
    if(state.selected?.case.caseId===id)return;
    if(state.dirty&&!window.confirm('This order has an unsaved review. Leave it and open the other order?'))return;
    const ticket=++state.opening;
    $('order-panel').setAttribute('aria-busy','true');$('save-review').disabled=true;$('export-order').disabled=true;
    for(const field of ['review-decision','reviewer','review-note'])$(field).disabled=true;
    if(!state.selected)$('order-empty').replaceChildren(el('h2','Opening '+id.replace('_',' / ')+'…'));
    try {
      const record=await state.api.load(id);if(ticket!==state.opening)return;
      state.selected=record;state.dirty=false;renderOrder();
      const h='#order='+encodeURIComponent(id);if(location.hash!==h)history.replaceState(null,'',h);
      renderQueue();
      if(scroll&&window.matchMedia('(max-width:780px)').matches)$('order-panel').scrollIntoView({behavior:'smooth',block:'start'});
    } catch(e) {if(ticket===state.opening){notice('Could not open this order: '+e.message,true);if(!state.selected)$('order-empty').replaceChildren(el('h2','Order could not be loaded'),el('p',e.message));}}
    finally {if(ticket===state.opening){$('order-panel').setAttribute('aria-busy','false');$('save-review').disabled=!state.selected;$('export-order').disabled=!state.selected;for(const field of ['review-decision','reviewer','review-note'])$(field).disabled=false;}}
  }
  function renderOrder() {
    const {case:c,result:r}=state.selected,line=c.line;
    $('order-empty').hidden=true;$('order-content').hidden=false;
    $('order-title').textContent=line.document+' / '+line.item;
    $('order-link').href='#order='+encodeURIComponent(c.caseId);
    const facts=$('order-facts');facts.replaceChildren();
    for(const [label,value] of [['Company',line.company],['Vendor',line.vendor],['Line type',line.kind],['Spend area',line.spendArea],['Item type',line.itemType],['Last recorded event',r.rows.length?instant(r.rows[r.rows.length-1].at).slice(0,10):'No events']]) {
      const group=el('div');group.append(el('dt',label),el('dd',value||'Not recorded'));facts.append(group);
    }
    const standing=$('standing');standing.replaceChildren(el('p',PurchaseFlow.STANDINGS[r.summary.standing]?.[1]||r.summary.standing));
    if(r.summary.owner)standing.append(el('p','Suggested review role: '+r.summary.owner+'.','quiet'));
    if(r.summary.stuck)standing.append(el('p',fmt(r.summary.quietDays)+' days since the last recorded event, as of '+c.asOf.slice(0,10)+'.','quiet'));
    if(!r.summary.judged)standing.append(el('p','Purchase payment rules do not judge this return or credit.','quiet'));
    const findings=$('findings');findings.replaceChildren();
    for(const rule of r.summary.rules) {
      const matching=r.findings.filter(f=>f.rule===rule),box=el('div',PurchaseFlow.RULES[rule]||rule,'finding');
      const jump=el('a','Show '+(matching.length>1?'first of '+matching.length+' matching events':'matching event'));
      jump.href='#event-'+matching[0].eventId;jump.addEventListener('click',e=>{e.preventDefault();selectEvent(matching[0].eventId);$('event-'+matching[0].eventId).scrollIntoView({behavior:'smooth',block:'center'});});box.append(jump);findings.append(box);
    }
    if(!r.summary.rules.length&&r.summary.judged)findings.append(el('p','No sequence rule flags for this line.','quiet'));
    let review=state.reviews.get(c.caseId);
    if(review&&(review.caseSha256!==c.sha256||review.runSha256!==r.sha256)){notice('A saved review belongs to a different version of this order. Its contents are retained in exports; inspect the source before saving a replacement.',true);review=null;}
    try {state.selectedRaw=localStorage.getItem(PREFIX+c.caseId);}catch{state.selectedRaw=null;}
    $('review-decision').value=review?.decision||'';$('reviewer').value=review?.reviewer||'';$('review-note').value=review?.note||'';
    $('review-state').textContent=review?DECISIONS[review.decision]+' · '+instant(review.updatedAt):'Not reviewed';
    $('save-message').textContent='';
    const events=$('event-list');events.replaceChildren();
    for(const row of r.rows) {
      const li=el('li');li.id='event-'+row.eventId;if(row.findings.length)li.className='flagged';
      const button=el('button');button.type='button';button.dataset.eventId=row.eventId;button.setAttribute('aria-pressed','false');
      const time=el('time',instant(row.at));time.dateTime=row.at;
      const name=el('span',row.name,'e-name');name.append(el('span','Recorded actor: '+row.by,'e-by'));
      for(const rule of row.findings)name.append(el('span',PurchaseFlow.RULES[rule]||rule,'e-rule'));
      button.append(time,name);button.addEventListener('click',()=>selectEvent(row.eventId));li.append(button);events.append(li);
    }
    $('event-count').textContent=fmt(r.rows.length)+' events';
    const details=$('record-details');details.replaceChildren();
    details.append(el('p','Source: '+c.source.recordSet+' · Recorded through '+instant(c.asOf)+'.'),el('p','Original event names and order are retained. AXM maps the names to purchasing operations and recalculates the displayed state.'));
    const hashes=el('p','Order identity: ');hashes.append(el('code',c.sha256));details.append(hashes);
    const run=el('p','Replay identity: ');run.append(el('code',r.sha256));details.append(run);
    if(r.rows.length)selectEvent(r.summary.firstBreak?.eventId||r.rows[r.rows.length-1].eventId);
    else $('event-state').replaceChildren();
  }
  function selectEvent(id) {
    const rows=state.selected.result.rows, row=rows.find(x=>x.eventId===id);if(!row)return;
    document.querySelectorAll('[data-event-id]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.eventId===id)));
    const panel=$('event-state');panel.replaceChildren();
    for(const [value,label] of [[row.state.receipts,'net receipt events'],[row.state.invoices,'net invoice events'],[row.state.pays,'payment clear events'],[row.state.invoiceOpen?'Yes':'No','open invoice']]){const d=el('div');d.append(el('b',String(value)),el('span',label));panel.append(d);}
    panel.append(el('p','State after event '+(rows.indexOf(row)+1)+' of '+rows.length+': '+row.name+'. Counts describe recorded events, not quantities or payment amounts.'));
  }
  function saveReview(event) {
    event.preventDefault();if(!state.selected)return;
    const {case:c,result:r}=state.selected,form=draft();
    if(!Object.hasOwn(DECISIONS,form.decision)||!form.note.trim())return;
    const review={schema:REVIEW_SCHEMA,source:SOURCE,id:c.caseId,caseSha256:c.sha256,runSha256:r.sha256,asOf:c.asOf,company:c.line.company,vendor:c.line.vendor,...form,note:form.note.trim(),updatedAt:new Date().toISOString()};
    try {
      const key=PREFIX+c.caseId,current=localStorage.getItem(key);
      if(current!==state.selectedRaw) {
        $('save-message').textContent='Another tab changed this saved review. Your edit is still here. Export this order to preserve it, then reload to see the saved review.';
        notice('Save refused because this order was changed in another tab. Your local edit and the other saved review are both preserved.',true);return;
      }
      const serialized=JSON.stringify(review);localStorage.setItem(key,serialized);
      if(localStorage.getItem(key)!==serialized)throw new Error('Saved contents could not be read back.');
      state.selectedRaw=serialized;state.dirty=false;readReviews();filterQueue(false);
      $('review-state').textContent=DECISIONS[review.decision]+' · '+instant(review.updatedAt);
      $('save-message').textContent='Review saved on this browser.';notice('');
    } catch(e) {$('save-message').textContent='Save failed. Your edit is still here; use Export this order to keep it.';notice('Could not save this review: '+e.message,true);}
  }
  function download(name,value) {
    const blob=new Blob([JSON.stringify(value,null,2)+'\n'],{type:'application/json'}),url=URL.createObjectURL(blob),a=el('a');
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function exportReviews() {
    readReviews();const reviews=[...state.reviews.values()].sort((a,b)=>a.id.localeCompare(b.id));
    download('AXM-Purchasing-Reviews-'+new Date().toISOString().slice(0,10)+'.json',{schema:EXPORT_SCHEMA,source:SOURCE,exportedAt:new Date().toISOString(),asOf:state.manifest?.asOf,reviews});
    notice(fmt(reviews.length)+' saved review'+(reviews.length===1?'':'s')+' exported'+(state.dirty?'. The unsaved edit is available through Export this order.':'.'));
  }
  function exportOrder() {
    if(!state.selected)return;const {trace,case:c,result:r}=state.selected;
    download('AXM-Purchase-Order-'+c.caseId+'.json',{schema:'axm.purchasing.order-review/1',source:SOURCE,exportedAt:new Date().toISOString(),trace,case:c,result:r,review:state.reviews.get(c.caseId)||null,unsavedDraft:state.dirty?draft():null});
    $('save-message').textContent='Order events, replay and '+(state.dirty?'unsaved draft':'saved review')+' exported.';
  }
  async function importReviews(file) {
    if(!file)return;if(file.size>25*1024*1024){notice('This review file exceeds 25 MB.',true);return;}
    $('import-button').disabled=true;
    try {
      const payload=JSON.parse(await file.text());
      if(payload.schema!==EXPORT_SCHEMA||payload.source!==SOURCE||!Array.isArray(payload.reviews)||payload.reviews.length>10000)throw new Error('Choose an AXM purchasing reviews export for this source (up to 10,000 reviews).');
      if(state.dirty)throw new Error('Save or export the current edit before importing reviews.');
      const additions=[],seen=new Set();
      for(let i=0;i<payload.reviews.length;i++) {
        const review=payload.reviews[i];
        if(!validReview(review)||seen.has(review.id))throw new Error('The file contains an invalid or duplicate review. No reviews were imported.');
        seen.add(review.id);
        const current=localStorage.getItem(PREFIX+review.id);
        if(current) {const saved=JSON.parse(current);if(PurchaseFlow.canonical(saved)!==PurchaseFlow.canonical(review))throw new Error('An existing local review differs for '+review.id+'. No reviews were imported.');continue;}
        notice('Checking imported review '+(i+1)+' of '+payload.reviews.length+'…');
        const record=await state.api.load(review.id);
        if(record.case.sha256!==review.caseSha256||record.result.sha256!==review.runSha256)throw new Error('The review for '+review.id+' belongs to a different source record. No reviews were imported.');
        additions.push({key:PREFIX+review.id,value:JSON.stringify(review)});
      }
      if(state.dirty)throw new Error('You edited a review while the import was loading. Your edit is preserved; save or export it before importing again.');
      for(const item of additions)if(localStorage.getItem(item.key)!==null)throw new Error('Another tab saved a review during import. No imported reviews were written.');
      const written=[];
      try {for(const item of additions){localStorage.setItem(item.key,item.value);written.push(item);if(localStorage.getItem(item.key)!==item.value)throw new Error('Imported review did not read back.');}}
      catch(e){for(const item of written)if(localStorage.getItem(item.key)===item.value)localStorage.removeItem(item.key);throw e;}
      readReviews();filterQueue(false);if(state.selected)renderOrder();
      notice(fmt(additions.length)+' reviews imported. '+fmt(payload.reviews.length-additions.length)+' identical reviews were already saved.');
    } catch(e) {notice('Import stopped: '+e.message,true);}
    finally {$('import-button').disabled=false;$('import-file').value='';}
  }
  async function searchOrders(event) {
    event.preventDefault();const query=$('order-search').value.trim(),box=$('search-results'),ticket=++state.searching;
    if(!query){box.hidden=true;return;}
    box.hidden=false;box.replaceChildren(el('p','Searching all order lines…'));
    try {
      const result=await state.api.search(query,60);if(ticket!==state.searching)return;
      box.replaceChildren(el('p',fmt(result.total)+' matching lines'+(result.total>result.ids.length?' · first '+result.ids.length+' shown':'')));
      const list=el('ul');for(const id of result.ids){const li=el('li'),b=el('button',id.replace('_',' / '));b.type='button';b.addEventListener('click',()=>chooseOrder(id,true));li.append(b);list.append(li);}box.append(list);
      if(result.ids.length===1)chooseOrder(result.ids[0],true);
    } catch(e) {if(ticket===state.searching)box.replaceChildren(el('p','Search failed: '+e.message));}
  }
  async function start() {
    readReviews();
    $('queue-scope').addEventListener('change',()=>filterQueue());$('review-filter').addEventListener('change',()=>filterQueue());$('rule-filter').addEventListener('change',()=>filterQueue());
    $('page-previous').addEventListener('click',()=>{state.page--;renderQueue();$('queue-list').scrollTop=0;});$('page-next').addEventListener('click',()=>{state.page++;renderQueue();$('queue-list').scrollTop=0;});
    $('search-form').addEventListener('submit',searchOrders);$('review-form').addEventListener('submit',saveReview);
    for(const id of ['review-decision','reviewer','review-note'])$(id).addEventListener('input',formDirty);
    $('export-button').addEventListener('click',exportReviews);$('export-order').addEventListener('click',exportOrder);
    $('import-button').addEventListener('click',()=>$('import-file').click());$('import-file').addEventListener('change',()=>importReviews($('import-file').files[0]));
    window.addEventListener('beforeunload',e=>{if(state.dirty){e.preventDefault();e.returnValue='';}});
    window.addEventListener('storage',e=>{if(e.key?.startsWith(PREFIX)){readReviews();filterQueue(false);if(state.selected&&e.key===PREFIX+state.selected.case.caseId)$('save-message').textContent='This saved review changed in another tab. Reload to read that version; your current edit remains here.';}});
    window.addEventListener('hashchange',()=>{const id=new URLSearchParams(location.hash.slice(1)).get('order');if(id)chooseOrder(id,true);});
    try {
      state.api=new RealOrders('assets/real-orders/');
      const [manifest,queue]=await Promise.all([state.api.manifest(),state.api.queue()]);state.manifest=manifest;state.queue=queue.rows;
      $('metric-lines').textContent=fmt(manifest.summary.lines);$('metric-events').textContent=fmt(manifest.summary.events);$('metric-flags').textContent=fmt(manifest.summary.broken);
      $('as-of').textContent='Recorded through '+new Date(manifest.asOf).toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})+' · '+fmt(manifest.summary.documents)+' purchase orders';
      for(const [rule,label] of Object.entries(SHORT_RULES)) {const option=el('option',label);option.value=rule;$('rule-filter').append(option);}
      filterQueue();
      const requested=new URLSearchParams(location.hash.slice(1)).get('order');const id=requested||state.filtered[0]?.id;if(id)await chooseOrder(id);
      else {$('order-empty').replaceChildren(el('h2','Choose an order to review'));$('order-panel').setAttribute('aria-busy','false');}
    } catch(e) {notice('Could not load the purchasing records: '+e.message+' Reload to try again.',true);$('queue-count').textContent='Source load failed';$('order-panel').setAttribute('aria-busy','false');$('order-empty').replaceChildren(el('h2','Records could not be loaded'),el('p',e.message));}
  }
  start();
})();
