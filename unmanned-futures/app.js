/* Ground Robotics Lab: recipient-specific interface over the pinned teaching model.
 * All visitor records remain local. Network activity is limited to static assets
 * and the official links the visitor chooses to follow.
 */
(() => {
  'use strict';
  const C = window.UFILabCore;
  const $ = id => document.getElementById(id);
  if (!C) { $('storage-status').textContent = 'The lab could not load. Reload the page to try again.'; return; }
  const LABELS = {elementary:'Elementary · Explore movement',school:'School · Build a stopping rule',technical:'Technical · Diagnose a fault'};
  const REPAIRS = {'replace-supply':'Replace the supply','release-drag':'Free the wheel','zero-sensor':'Zero the sensor'};
  const TESTS = {supply:'Supply voltage',current:'Motor current',freewheel:'Wheel movement',reference:'Reference-tile measurement'};
  const OUTCOMES = {early:'Stopped at the short dark patch',short:'Still moving short of the bay after 20 s',parked:'Parked inside the marked bay',passed:'Passed the parking bay'};
  const BRIEF = {
    elementary:{title:'Can one small instruction change the journey?',description:'Run the rover with one dark reading, then try three. Predict where it will stop and explain what changed.',hint:'Both the narrow patch and the wide parking bay look dark to the sensor. Three dark readings in a row take longer to collect than one. Try one instruction at a time.'},
    school:{title:'A reading becomes a decision. Write the rule.',description:'Measure the reference tiles, set a stopping rule, then test it on a course you have not seen before.',hint:'The pale floor reads 82% and the dark floor reads 18%. Choose a threshold between them. Then consider how many dark samples the rover collects while moving over a short patch.'},
    technical:{title:'Same symptom. Different causes.',description:'Two rovers move slowly. Measure before replacing parts, then compare the result of each repair.',hint:'Both a weak supply and a dragging wheel can slow the rover. A healthy loaded supply measures 6.0 V. A healthy drive uses 0.30 A at the standard 12 cm/s test. Which observation would separate the two explanations?'}
  };
  let storage;
  try { storage = window.localStorage; } catch (_) { storage = null; }
  const persistence = C.createPersistence(storage);
  const restored = persistence.load();
  let state = restored.ok && restored.state ? restored.state : C.createState();
  let currentSave = restored;
  let preserveBrokenRecord = !restored.ok && restored.status === 'invalid';
  let animId = 0, animationToken = 0, toastTimer;
  const escape = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const num = (value, places = 1) => Number(value).toFixed(places).replace(/\.0$/, '');
  const last = arr => arr.length ? arr[arr.length - 1] : null;
  const shortTime = iso => new Date(iso).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function toast(message) { $('toast').textContent = message; $('toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => {$('toast').hidden = true;},5500); }
  function feedback(message, good = false) { $('feedback').classList.toggle('success', good); $('feedback').querySelector('p').textContent = message; }
  function save() {
    if (preserveBrokenRecord) currentSave = {ok:false,status:'invalid',error:'An earlier saved notebook could not be read. Export this session before starting a new learner to replace it.'};
    else currentSave = persistence.save(state);
    $('storage-status').textContent = currentSave.ok ? 'Your work is saved on this device.' : currentSave.error;
    $('storage-status').previousElementSibling.style.background = currentSave.ok ? '' : '#a86a18';
  }
  function act(action, renderAfter = true) {
    try { state = C.dispatch(state, action); save(); if (renderAfter) render(); return true; }
    catch (error) { feedback(error.message); toast(error.message); return false; }
  }
  function flushWriting() {
    const selected = C.select(state);
    for (const field of ['prediction','conclusion']) {
      const text = $(field).value;
      if (text !== selected.writing[field] && !act({type:'write',field,text}, false)) return false;
    }
    return true;
  }
  function selectedMeasure(v, type) { return v.latestByTest[type]?.measurement.values; }
  function measurementText(event) { return event.measurement.label; }
  function ticks(course) {
    const scale = 572 / course.lengthCm;
    let markup = '';
    for (let n = 0; n <= course.lengthCm; n += 30) {
      const x = 100+n*scale;
      markup += `<path d="M${x} 245V253" stroke="#4d5b6c"/><text x="${x}" y="270" text-anchor="middle">${n}</text>`;
    }
    $('course-ticks').innerHTML = markup;
    const bx = 100+course.markStartCm*scale;
    $('course-bay').setAttribute('x', bx); $('course-bay').setAttribute('width', (course.markEndCm-course.markStartCm)*scale);
    $('course-seam').setAttribute('x', 100+course.seamStartCm*scale); $('course-seam').setAttribute('width',course.seamWidthCm*scale);
    $('bay-label').setAttribute('x', bx+(course.markEndCm-course.markStartCm)*scale/2);
    $('bay-label').textContent = `BAY ${course.markStartCm}–${course.markEndCm} cm`;
  }
  function roverPosition(position, course) { $('rover-position').setAttribute('transform',`translate(${51+position*572/course.lengthCm},0)`); }
  function animate(run) {
    cancelAnimationFrame(animId); const token = ++animationToken;
    if (reduced()) { roverPosition(run.summary.stopPositionCm, run.course); return; }
    const duration = run.summary.elapsedS * 100, start = performance.now();
    function frame(now) {
      if (token !== animationToken) return;
      const progress = Math.max(0, Math.min(1, (now-start)/duration));
      const sample = run.samples[Math.min(run.samples.length-1,Math.floor(progress*run.samples.length))];
      roverPosition(sample.positionCm, run.course);
      if (progress<1) animId=requestAnimationFrame(frame);
    }
    animId=requestAnimationFrame(frame);
  }
  function render() {
    const v = C.select(state), preview = C.preview(state), live = preview.summary, b=BRIEF[v.level];
    document.querySelectorAll('[data-level]').forEach(button => { const on=button.dataset.level===v.level; button.setAttribute('aria-selected',String(on)); button.tabIndex=on?0:-1; });
    $('workbench').setAttribute('aria-labelledby','tab-'+v.level);
    $('challenge-title').textContent=b.title; $('challenge-description').textContent=b.description; $('hint').textContent=b.hint;
    $('technical-controls').hidden=v.level!=='technical'; $('case-controls').hidden=v.level!=='technical'; $('learning-controls').hidden=v.level==='technical'; $('school-controls').hidden=v.level!=='school';
    document.querySelectorAll('[data-case]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.case===v.caseId)));
    $('command-speed').textContent=num(v.rule.speedCmS); $('wheel-speed').textContent=num(live.peakMeasuredCmS);
    $('stop-position').textContent=v.lastRun&&!v.needsRun?num(v.lastRun.summary.stopPositionCm):'—';
    $('course-name').textContent=v.phase==='practice'?'Practice course':v.course.id;
    $('scene-case').textContent=v.level==='technical'?`ROVER ${v.caseId}`:'LEARNING ROVER';
    $('restore-rover').hidden=v.level!=='technical';
    $('rule-speed').value=v.rule.speedCmS; $('rule-count').value=v.rule.consecutiveReadings; $('rule-threshold').value=v.rule.thresholdPct; $('threshold-value').textContent=v.rule.thresholdPct+'%'; $('rule-latch').checked=v.rule.latchStop;
    ['prediction','conclusion'].forEach(field=>{ if(document.activeElement!==$(field)) $(field).value=v.writing[field]; });
    const sup=selectedMeasure(v,'supply'), cur=selectedMeasure(v,'current'), free=selectedMeasure(v,'freewheel'), ref=selectedMeasure(v,'reference');
    $('reading-supply').textContent=sup?sup.loadedVolts.toFixed(1)+' V':'—'; $('reading-current').textContent=cur?cur.currentAmps.toFixed(2)+' A':'—'; $('reading-freewheel').textContent=free?num(free.travelCm)+' cm':'—';
    const observed=[];
    if(sup)observed.push(`<span>Supply <b>${sup.loadedVolts.toFixed(1)} V</b></span>`);
    if(cur)observed.push(`<span>Current <b>${cur.currentAmps.toFixed(2)} A</b></span>`);
    if(free)observed.push(`<span>Equal-push travel <b>${num(free.travelCm)} cm</b></span>`);
    if(ref)observed.push(`<span>Pale floor <b>${ref.palePct}%</b></span><span>Dark floor <b>${ref.darkPct}%</b></span>`);
    $('readings-strip').innerHTML=observed.length?observed.join(''):v.level==='technical'?'<span>Take a measurement to distinguish the possible causes.</span>':'<span>Dark patch and parking bay: the same sensor value, different widths.</span>';
    $('run-status').textContent=v.lastRun&&!v.needsRun?OUTCOMES[v.lastRun.summary.outcome]+'. Animation runs at 10× simulated time.':'Ready to investigate. Animation runs at 10× simulated time.';
    $('notebook-count').textContent=C.LEVELS.reduce((n,l)=>n+state.paths[l].ledger.filter(e=>['run','repair','measure'].includes(e.action.type)).length,0);
    ticks(v.course); cancelAnimationFrame(animId); animationToken++; roverPosition(v.lastRun&&!v.needsRun?v.lastRun.summary.stopPositionCm:0,v.course);
    renderComparison(v);
    if(!$('notebook').hidden)renderNotebook();
  }
  function comparisonRow(label, summary) {
    return `<tr><td>${escape(label)}</td><td>${num(summary.peakRequestedCmS)} cm/s</td><td class="${summary.peakMeasuredCmS===summary.peakRequestedCmS?'good-value':''}">${num(summary.peakMeasuredCmS)} cm/s</td><td>${summary.minLoadVolts.toFixed(1)} V</td><td>${summary.maxCurrentAmps.toFixed(2)} A</td></tr>`;
  }
  function repairRows(events) {
    const trials=events.filter(e=>e.trial);
    if(!trials.length)return '';
    let rows='';
    trials.forEach((event,i)=>{ rows+=comparisonRow(`${i+1}. Before ${REPAIRS[event.action.repair].toLowerCase()}`,event.trial.before.summary); rows+=comparisonRow(`After: ${REPAIRS[event.action.repair]}`,event.trial.after.summary); });
    return rows;
  }
  function renderComparison(v) {
    const trials=v.events.filter(e=>e.trial);
    $('comparison-section').hidden=!trials.length;
    if(!trials.length)return;
    $('comparison-body').innerHTML=repairRows(trials);
    const trial=last(trials).trial, before=trial.before.summary, after=trial.after.summary;
    $('comparison-explanation').textContent=before.peakMeasuredCmS===after.peakMeasuredCmS
      ?`The wheel speed stayed at ${num(after.peakMeasuredCmS)} cm/s. This intervention did not change the current drive condition. Compare another measurement before choosing the next repair.`
      :`With the controller unchanged, wheel speed changed from ${num(before.peakMeasuredCmS)} to ${num(after.peakMeasuredCmS)} cm/s. ${before.maxCurrentAmps!==after.maxCurrentAmps?'Current changed from '+before.maxCurrentAmps.toFixed(2)+' to '+after.maxCurrentAmps.toFixed(2)+' A.':'Loaded voltage changed from '+before.minLoadVolts.toFixed(1)+' to '+after.minLoadVolts.toFixed(1)+' V.'} These are matched simulated tests made when you selected the repair.`;
  }
  function eventLabel(e) {
    const a=e.action;
    if(e.measurement)return TESTS[a.test]+': '+e.measurement.label;
    if(e.trial)return REPAIRS[a.repair]+'. Before '+num(e.trial.before.summary.peakMeasuredCmS)+' cm/s; after '+num(e.trial.after.summary.peakMeasuredCmS)+' cm/s. Controller '+e.trial.ruleFingerprint+'.';
    if(e.run)return 'Run: '+OUTCOMES[e.run.summary.outcome]+', '+num(e.run.summary.stopPositionCm)+' cm. '+num(e.run.summary.peakMeasuredCmS)+' cm/s wheel speed.';
    if(a.type==='write')return a.field[0].toUpperCase()+a.field.slice(1)+': '+a.text;
    if(a.type==='set-rule')return 'Changed rule: '+C.ruleSummary(e.rule);
    if(a.type==='new-course')return 'Opened an unfamiliar course.';
    if(a.type==='set-case')return 'Selected rover '+a.caseId+'.';
    if(a.type==='restore-condition')return 'Restored the starting fault condition. Previous trials remain in the record.';
    if(a.type==='diagnose')return 'Diagnosis: '+a.diagnosis+'. Reason: '+a.reason;
    if(a.type==='restart-path')return 'Started a new attempt; earlier evidence retained.';
    if(a.type==='set-phase')return 'Selected '+a.phase+' course.';
    return a.type;
  }
  function sampleTable(run) {
    return `<div class="table-scroll"><table><thead><tr><th>Time (s)</th><th>Floor (%)</th><th>Command (cm/s)</th><th>Motion (cm/s)</th><th>Position (cm)</th><th>Dark count</th></tr></thead><tbody>${run.samples.map(s=>`<tr><td>${s.timeS.toFixed(1)}</td><td>${s.reflectancePct}</td><td>${num(s.requestedCmS)}</td><td>${num(s.measuredCmS)}</td><td>${num(s.positionCm,2)}</td><td>${s.qualifyingReadings}</td></tr>`).join('')}</tbody></table></div>`;
  }
  function notebookMarkup() {
    let html='';
    for(const level of C.LEVELS){
      const p=state.paths[level]; if(!p.ledger.length)continue;
      const v=C.select(state,level), runs=p.ledger.filter(e=>e.run||e.trial), measures=p.ledger.filter(e=>e.measurement);
      html+=`<article class="notebook-card"><p class="eyebrow">${escape(LABELS[level])}</p><h3>${level==='technical'?'Measurement, intervention and retest.':'Prediction, rule and observed movement.'}</h3><div class="notebook-stats"><span><b>${measures.length}</b> measurements</span><span><b>${runs.reduce((n,e)=>n+(e.trial?2:1),0)}</b> simulated runs</span><span><b>${Object.keys(p.contexts).length}</b> course / case contexts</span></div>`;
      for(const [key,context] of Object.entries(p.contexts)){
        const events=p.ledger.filter(e=>e.contextId===key);if(!events.length)continue;
        const parts=key.split(':'), label=`Attempt ${parts[0]} · ${parts[1]==='practice'?'practice':'unfamiliar course '+parts[2]}${level==='technical'?' · Rover '+parts[3]:''}`;
        html+=`<h4>${escape(label)}</h4>`;
        if(context.writing.prediction)html+=`<p class="small-label">Prediction</p><blockquote>${escape(context.writing.prediction)}</blockquote>`;
        if(events.some(e=>e.trial))html+=`<div class="table-scroll"><table><thead><tr><th>Matched test</th><th>Command</th><th>Wheel speed</th><th>Supply</th><th>Current</th></tr></thead><tbody>${repairRows(events)}</tbody></table></div>`;
        const ordinaryRuns=events.filter(e=>e.run);
        if(ordinaryRuns.length)html+=`<div class="table-scroll"><table><thead><tr><th>Run</th><th>Final position (cm)</th><th>Bay (cm)</th><th>Outcome</th><th>Rule</th></tr></thead><tbody>${ordinaryRuns.map((e,i)=>`<tr><td>${i+1}</td><td>${num(e.run.summary.stopPositionCm,2)}</td><td>${e.run.summary.markStartCm}–${e.run.summary.markEndCm}</td><td>${escape(OUTCOMES[e.run.summary.outcome])}</td><td>${escape(e.run.ruleFingerprint)}</td></tr>`).join('')}</tbody></table></div>`;
        if(context.writing.conclusion)html+=`<p class="small-label" style="margin-top:18px">Explanation</p><blockquote>${escape(context.writing.conclusion)}</blockquote>`;
        if(!context.writing.prediction&&!context.writing.conclusion)html+='<p class="empty">Add a prediction and explanation in the investigation to connect these observations to your reasoning.</p>';
        const finalRun=last(events.filter(e=>e.run||e.trial));
        if(finalRun){const run=finalRun.run||finalRun.trial.after;html+=`<details><summary>Inspect the latest run's sensor samples and rule</summary><p>${escape(C.ruleSummary(run.settings.ruleProgram))}</p><p class="control-note">${escape(run.course.id)} · ${escape(run.ruleFingerprint)}. Each row is one 0.2-second sample from the declared teaching model.</p>${sampleTable(run)}</details>`;}
      }
      html+=`<details><summary>Complete history · ${p.ledger.length} entries</summary><ol class="history-list">${p.ledger.map(e=>`<li>${escape(eventLabel(e))}<span>${escape(e.id)} · ${escape(shortTime(e.at))} · ${escape(e.contextId)}</span></li>`).join('')}</ol></details></article>`;
    }
    return html||'<div class="notebook-card"><h3>Your investigation starts here.</h3><p>Run the rover or take a measurement. Your observations, predictions and explanations will appear here.</p><a class="btn btn-navy" href="#lab">Return to the rover</a></div>';
  }
  function renderNotebook(){ $('notebook-content').innerHTML=notebookMarkup(); }
  function openNotebook(){ if(!flushWriting())return; $('notebook').hidden=false;renderNotebook();$('notebook').scrollIntoView({behavior:reduced()?'auto':'smooth'}); }
  function download(text, name, type) {
    const url=URL.createObjectURL(new Blob([text],{type})), a=document.createElement('a');a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function exportNotebook(){
    if(!flushWriting())return;
    try{download(C.exportJSON(state),'UFI_Robotics_Notebook.json','application/json');toast('Notebook downloaded. Keep this file to restore your work.');}
    catch(error){toast(error.message);}
  }
  function readableReport(){
    if(!flushWriting())return;
    const styles='body{font:16px/1.6 system-ui,sans-serif;color:#14243b;max-width:1000px;margin:30px auto;padding:0 24px}h1,h2,h3,h4{line-height:1.2}h1{font-size:32px}h4{margin-top:24px}.eyebrow,.small-label{font-size:12px;text-transform:uppercase;letter-spacing:.1em;color:#8a6516}.notebook-card{padding:24px;border:1px solid #ddd4c4;margin:24px 0;background:#f7f5ef}.notebook-stats{display:flex;gap:24px;flex-wrap:wrap}blockquote{border-left:3px solid #d4a54a;padding:12px 18px;background:white;white-space:pre-wrap;overflow-wrap:anywhere}.table-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:9px 12px;border-bottom:1px solid #ddd4c4;text-align:left}th{background:#eee9dc}details{margin-top:20px}summary{cursor:pointer;font-weight:600}li{margin-bottom:12px;overflow-wrap:anywhere}li span{display:block;color:#55606c;font-size:12px}.good-value{color:#236a4c}.control-note,.empty{font-size:13px;color:#55606c}footer{font-size:12px;border-top:1px solid #ddd;margin-top:28px;padding-top:14px}@media print{details>*{display:block}table{font-size:10px}body{max-width:none;margin:0}}';
    const doc=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ground Robotics Learner Notebook</title><style>${styles}</style><body><p class="eyebrow">Ground Robotics Lab · Prepared for UFI</p><h1>A learner's evidence of investigation.</h1><p>Exported ${escape(new Date().toLocaleString())}. Anonymous notebook ${escape(state.learnerId)}.</p><p>This record contains the learner's entered reasoning and computed observations from a classroom simulation. The matched repair tests preserve the same controller on both sides. All earlier attempts remain below.</p>${notebookMarkup()}<footer>Prepared by Jonathan Sandhu for Unmanned Futures Institute. Independent demonstration; all readings are simulated. This report opens without a connection or account. The separate JSON notebook can restore the interactive record. Model: ${escape(C.MODEL_VERSION)}.</footer></body></html>`;
    download(doc,'UFI_Robotics_Learner_Report.html','text/html');toast('Readable report saved. It opens independently in a browser.');
  }
  function switchLevel(level){ if(!flushWriting())return;if(act({type:'set-level',level})){feedback(BRIEF[level].description);$('hint').hidden=true;$('hint-toggle').setAttribute('aria-expanded','false');} }
  document.querySelectorAll('[data-level]').forEach(button=>button.addEventListener('click',()=>switchLevel(button.dataset.level)));
  document.querySelectorAll('[data-pathway]').forEach(link=>link.addEventListener('click',()=>switchLevel(link.dataset.pathway)));
  document.querySelector('.level-tabs').addEventListener('keydown',event=>{if(!['ArrowRight','ArrowLeft','Home','End'].includes(event.key))return;event.preventDefault();const index=C.LEVELS.indexOf(state.activeLevel);const next=event.key==='Home'?0:event.key==='End'?2:(index+(event.key==='ArrowRight'?1:2))%3;switchLevel(C.LEVELS[next]);$('tab-'+C.LEVELS[next]).focus();});
  document.querySelectorAll('[data-case]').forEach(button=>button.addEventListener('click',()=>{if(flushWriting()&&act({type:'set-case',caseId:button.dataset.case}))feedback('Rover '+button.dataset.case+' is selected. Its measurements and earlier attempts remain separate from the other rover.');}));
  $('run-rover').addEventListener('click',()=>{if(!flushWriting()||!act({type:'run'}))return;const v=C.select(state),s=v.lastRun.summary;feedback(`${OUTCOMES[s.outcome]} at ${num(s.stopPositionCm,2)} cm. The bay spans ${s.markStartCm}–${s.markEndCm} cm. ${v.level==='technical'?'Compare commanded and measured speed, then choose an instrument.':'Use the samples in your notebook to explain the stopping decision.'}`,s.success);animate(v.lastRun);});
  document.querySelectorAll('[data-measure]').forEach(button=>button.addEventListener('click',()=>{if(!flushWriting()||!act({type:'measure',test:button.dataset.measure}))return;const v=C.select(state),event=last(v.measurements);feedback(measurementText(event));}));
  document.querySelectorAll('[data-repair]').forEach(button=>button.addEventListener('click',()=>{if(!flushWriting()||!act({type:'repair',repair:button.dataset.repair}))return;const v=C.select(state),t=v.latestTrial,changed=t.before.summary.peakMeasuredCmS!==t.after.summary.peakMeasuredCmS;feedback(changed?'The drive response changed. Compare the before-and-after readings below, then explain which measurement supports the repair.':'The wheel speed is unchanged. The repair comparison below preserves that result; take another measurement to guide your next choice.',changed);animate(t.after);}));
  $('restore-rover').addEventListener('click',()=>{if(flushWriting()&&act({type:'restore-condition'}))feedback('The starting condition is restored. Earlier measurements and repair comparisons remain in your notebook.');});
  $('rule-threshold').addEventListener('input',()=>$('threshold-value').textContent=$('rule-threshold').value+'%');
  $('apply-rule').addEventListener('click',()=>{if(!flushWriting())return;const patch={speedCmS:Number($('rule-speed').value),consecutiveReadings:Number($('rule-count').value),thresholdPct:Number($('rule-threshold').value),latchStop:$('rule-latch').checked};if(act({type:'set-rule',patch}))feedback('Your rule is ready. Predict the result, then run the rover. '+C.select(state).ruleSummary);});
  $('new-course').addEventListener('click',()=>{if(flushWriting()&&act({type:'new-course'})){feedback('A new course is ready with your controller unchanged. The repair state and observations start fresh. Make a prediction and test your explanation.');$('lab').scrollIntoView({behavior:reduced()?'auto':'smooth'});}});
  document.querySelectorAll('[data-writing]').forEach(el=>el.addEventListener('change',()=>{if(act({type:'write',field:el.dataset.writing,text:el.value},false)&&!$('notebook').hidden)renderNotebook();}));
  $('hint-toggle').addEventListener('click',()=>{const open=$('hint').hidden;$('hint').hidden=!open;$('hint-toggle').setAttribute('aria-expanded',String(open));});
  $('open-notebook').addEventListener('click',openNotebook);
  $('close-notebook').addEventListener('click',()=>{$('notebook').hidden=true;$('open-notebook').focus();$('lab').scrollIntoView({behavior:reduced()?'auto':'smooth'});});
  $('download-record').addEventListener('click',exportNotebook);$('export-json').addEventListener('click',exportNotebook);$('download-report').addEventListener('click',readableReport);
  $('import-json').addEventListener('change',async event=>{
    const file=event.target.files[0];if(!file)return;
    try{
      if(file.size>C.LIMITS.bytes)throw Error('Choose a notebook smaller than 12 MB.');
      const candidate=C.importJSON(await file.text());
      if(!flushWriting())return;
      if(state.revision>0&&!window.confirm('Restore this notebook in place of the current learner? Cancel to export the current notebook first.'))return;
      state=candidate;preserveBrokenRecord=false;save();render();$('notebook-message').hidden=true;toast('Notebook restored. Its recorded results reproduced successfully.');
    }catch(error){$('notebook-message').hidden=false;$('notebook-message').textContent='Notebook was not replaced: '+error.message;toast('This file could not be restored. Your current notebook is unchanged.');}
    finally{event.target.value='';}
  });
  $('fresh-learner').addEventListener('click',()=>{
    if(!flushWriting())return;
    if((state.revision>0||preserveBrokenRecord)&&!window.confirm('Start a new learner with an empty notebook? Export or save the current report first if you need to keep it.'))return;
    const cleared=persistence.clear();if(!cleared.ok){toast(cleared.error);return;}
    state=C.createState();preserveBrokenRecord=false;save();render();feedback('A new learner has an empty notebook. Start with a prediction.');toast('New learner ready. The previous local notebook has been cleared.');
  });
  $('read-briefing').addEventListener('click',()=>{
    if(!('speechSynthesis' in window)){toast('Read the briefing above. Spoken playback is unavailable in this browser.');return;}
    if(window.speechSynthesis.speaking){window.speechSynthesis.cancel();$('read-briefing').textContent='Listen to the briefing';return;}
    const voice=window.speechSynthesis.getVoices().find(v=>v.localService&&/^en\b/i.test(v.lang));
    if(!voice){toast('Read the briefing above. A local English voice is unavailable on this device.');return;}
    const b=BRIEF[state.activeLevel],utterance=new SpeechSynthesisUtterance(b.title+' '+b.description);utterance.voice=voice;utterance.rate=.94;utterance.onend=utterance.onerror=()=>{$('read-briefing').textContent='Listen to the briefing';};window.speechSynthesis.speak(utterance);$('read-briefing').textContent='Stop briefing';
  });
  const menu=document.querySelector('.menu-toggle');menu.addEventListener('click',()=>{const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));$('site-nav').classList.toggle('open',open);});
  $('site-nav').querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>{menu.setAttribute('aria-expanded','false');$('site-nav').classList.remove('open');}));
  $('print-guide').addEventListener('click',()=>{const details=[...document.querySelectorAll('#educator-guide details')],previous=details.map(d=>d.open);details.forEach(d=>d.open=true);document.body.classList.add('printing-guide');window.print();document.body.classList.remove('printing-guide');details.forEach((d,i)=>d.open=previous[i]);});
  window.addEventListener('pagehide',()=>{flushWriting();if('speechSynthesis' in window)window.speechSynthesis.cancel();});
  render();
  if(currentSave.ok){$('storage-status').textContent=currentSave.status==='restored'?'Your previous notebook is restored on this device.':'Your work will be saved on this device.';}
  else{$('storage-status').textContent=currentSave.error;}
  const art=$('ufi-art');if(art&&!reduced()&&window.innerWidth>600){art.play().catch(()=>{});}
  document.documentElement.dataset.labReady='true';
})();
