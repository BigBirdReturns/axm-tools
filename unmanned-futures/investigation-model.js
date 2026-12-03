/* Fieldwork 2.2 classroom rover model.
 * The guide supplies steering. A learner-authored finite rule controls forward speed.
 * Measurements are calculated by this declared teaching model, not by a physical robot.
 * Distances: cm. Time: s. Speed: cm/s. Supply: V. Current: A. Reflection: percent.
 */
(() => {
  "use strict";
  const VERSION = "fieldwork.rover-investigation.v1";
  const RULE_SCHEMA = "fieldwork.rule.v1";
  const FAMILIES = Object.freeze(["supply", "drag", "sensor", "none"]);
  const INTERVENTIONS = Object.freeze(["replace-supply", "release-drag", "zero-sensor"]);
  const RULE_KEYS = Object.freeze(["schema", "name", "thresholdPct", "consecutiveReadings", "latchStop", "speedCmS"]);
  const DEFAULT_RULE = Object.freeze({schema:RULE_SCHEMA, name:"Three-reading stop", thresholdPct:50,
    consecutiveReadings:3, latchStop:true, speedCmS:12});
  const clamp = (x,a,b) => Math.max(a,Math.min(b,x));
  const rounded = (x,digits=3) => Math.round(x * 10 ** digits) / 10 ** digits;
  const finite = Number.isFinite;
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);

  function record(value) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return false;
    const proto = Object.getPrototypeOf(value);
    if (proto !== null && Object.getPrototypeOf(proto) !== null) return false;
    return Reflect.ownKeys(value).every(key => typeof key === "string" &&
      !Object.getOwnPropertyDescriptor(value,key).get && !Object.getOwnPropertyDescriptor(value,key).set);
  }
  function hash(value) {
    let result=2166136261;
    for (const ch of String(value)) result=Math.imul(result ^ ch.charCodeAt(0),16777619);
    return result >>> 0;
  }
  function seedNumber(seed) {
    return Number.isInteger(seed) ? seed >>> 0 : hash(String(seed));
  }
  function validParameters(parameters) {
    return record(parameters) && parameters.mode === "investigation" &&
      Object.keys(parameters).every(k => ["mode","courseSalt","caseFamily"].includes(k)) &&
      (parameters.courseSalt === undefined || (Number.isInteger(parameters.courseSalt) && parameters.courseSalt>=0 && parameters.courseSalt<=65535)) &&
      (parameters.caseFamily === undefined || ["mixed",...FAMILIES].includes(parameters.caseFamily));
  }
  function normalizeRule(raw) {
    if (!record(raw) || Object.keys(raw).some(k=>!RULE_KEYS.includes(k)) || RULE_KEYS.some(k=>!own(raw,k))) {
      throw new Error("Use the six fields in the Fieldwork rule format. Programs and extra fields are not accepted.");
    }
    if (raw.schema !== RULE_SCHEMA) throw new Error("Use rule format " + RULE_SCHEMA + ".");
    if (typeof raw.name !== "string" || !raw.name.trim() || raw.name.trim().length>80 || /[\u0000-\u001f\u007f]/.test(raw.name)) {
      throw new Error("Give the rule a name of 1 to 80 characters.");
    }
    if (!Number.isInteger(raw.thresholdPct) || raw.thresholdPct<5 || raw.thresholdPct>95) {
      throw new Error("Choose a whole-number reflection threshold from 5 to 95 percent.");
    }
    if (!Number.isInteger(raw.consecutiveReadings) || raw.consecutiveReadings<1 || raw.consecutiveReadings>5) {
      throw new Error("Require one to five consecutive readings.");
    }
    if (typeof raw.latchStop !== "boolean") throw new Error("Choose whether a stop stays latched.");
    if (![8,12,16].includes(raw.speedCmS)) throw new Error("Choose a drive speed of 8, 12 or 16 cm/s.");
    return {schema:RULE_SCHEMA,name:raw.name.trim(),thresholdPct:raw.thresholdPct,
      consecutiveReadings:raw.consecutiveReadings,latchStop:raw.latchStop,speedCmS:raw.speedCmS};
  }
  function ruleFingerprint(raw) {
    // A compact deterministic comparison label, not a signature or authenticity claim.
    return "R-" + hash(JSON.stringify(normalizeRule(raw))).toString(16).padStart(8,"0").toUpperCase();
  }
  function ruleSummary(raw) {
    const rule=normalizeRule(raw);
    return "Drive at " + rule.speedCmS + " cm/s. Stop when reflection is at or below " + rule.thresholdPct +
      "% for " + rule.consecutiveReadings + " consecutive " + (rule.consecutiveReadings===1?"reading":"readings") +
      (rule.latchStop ? ". Keep the stop latched until the next run." : ". Resume when that condition no longer holds.");
  }
  function canonicalInterventions(raw=[]) {
    if (!Array.isArray(raw) || raw.length>INTERVENTIONS.length || raw.some(x=>!INTERVENTIONS.includes(x))) {
      throw new Error("Choose the installed supply, wheel-drag or sensor intervention.");
    }
    return [...new Set(raw)].sort();
  }
  function scenarioFor(seed,caseFamily="mixed") {
    if (caseFamily === "mixed") return FAMILIES[seedNumber(seed)%3];
    if (FAMILIES.includes(caseFamily)) return caseFamily;
    throw new Error("Choose an installed case family.");
  }
  function courseFor(phase,seed=0) {
    const kind=phase === "transfer" || phase === "challenge" ? "challenge" : "practice";
    const key=kind === "challenge" ? hash(seedNumber(seed) + ":investigation-course") : 77;
    const markStartCm=kind === "practice" ? 112 : 108 + key%37;
    const markWidthCm=kind === "practice" ? 16 : 12 + (key>>>8)%5;
    const seamStartCm=kind === "practice" ? 46.8 : 40 + (key>>>12)%20 + .3;
    const phaseAngle=kind === "practice" ? .6 : (key%17)/3;
    const amplitude=kind === "practice" ? 14 : 10 + key%9;
    const period=kind === "practice" ? 25 : 18 + key%12;
    const lengthCm=180,path=[{s:0,x:0,y:0}];
    const wave=x=>amplitude*(Math.sin(x/period+phaseAngle)-Math.sin(phaseAngle));
    while(path[path.length-1].s<lengthCm) {
      const last=path[path.length-1],x=last.x+2,y=wave(x);
      path.push({s:last.s+Math.hypot(x-last.x,y-last.y),x,y});
    }
    return {kind,id:kind === "practice" ? "Investigation practice" : "Unfamiliar course " + (key%10000).toString().padStart(4,"0"),
      lengthCm,markStartCm,markEndCm:markStartCm+markWidthCm,seamStartCm,seamWidthCm:2.2,path,
      textureSeed:key};
  }
  function pointAt(course,distance) {
    const s=clamp(distance,0,course.lengthCm);
    const index=course.path.findIndex(p=>p.s>=s);
    if(index<1) return {x:course.path[0].x,y:course.path[0].y};
    const a=course.path[index-1],b=course.path[index],t=(s-a.s)/(b.s-a.s);
    return {x:a.x+t*(b.x-a.x),y:a.y+t*(b.y-a.y)};
  }
  function validateCourse(course) {
    if(!record(course) || !["practice","challenge"].includes(course.kind) || typeof course.id!=="string" ||
        ![course.lengthCm,course.markStartCm,course.markEndCm,course.seamStartCm,course.seamWidthCm].every(finite) ||
        course.lengthCm<=0 || course.lengthCm>1000 || course.markStartCm<0 || course.markEndCm<=course.markStartCm ||
        course.markEndCm>course.lengthCm || course.seamWidthCm<=0 || !Array.isArray(course.path) || course.path.length<2 ||
        course.path.length>1000 || !course.path.every((p,i)=>record(p)&&[p.s,p.x,p.y].every(finite)&&
          (i===0 ? p.s===0 : p.s>course.path[i-1].s)) || course.path.at(-1).s<course.lengthCm) {
      throw new Error("The course must provide a bounded, ordered guide and a marked bay.");
    }
  }
  function condition(caseKind,rawInterventions=[]) {
    if(!FAMILIES.includes(caseKind)) throw new Error("Choose an installed case family.");
    const interventions=canonicalInterventions(rawInterventions);
    return {interventions,
      weak:caseKind === "supply" && !interventions.includes("replace-supply"),
      drag:caseKind === "drag" && !interventions.includes("release-drag"),
      bias:caseKind === "sensor" && !interventions.includes("zero-sensor") ? -55 : 0};
  }
  function reflection(course,position,bias) {
    const inBay=position>=course.markStartCm && position<=course.markEndCm;
    const onPatch=position>=course.seamStartCm && position<=course.seamStartCm+course.seamWidthCm;
    // Both the transient patch and the delivery band can give the same sensor value.
    // Their different widths are observable through consecutive samples over time.
    return clamp((inBay||onPatch?18:82)+bias,0,100);
  }
  function driveResponse(requested,state) {
    const driveVolts=requested>0 && state.weak ? 2.4 : 6;
    const speedScale=(driveVolts/6)*(state.drag ? .4 : 1);
    return {driveVolts,attainable:requested*speedScale,
      currentAmps:requested>0 ? (.3 + (state.drag ? .6 : 0))*(requested/12) : 0};
  }
  function simulate(course,settings={}) {
    validateCourse(course);
    const rule=normalizeRule(settings.ruleProgram || DEFAULT_RULE);
    const state=condition(settings.scenario || "none",settings.interventions || []);
    const dt=.2,maxTicks=100;
    let position=0,speed=0,qualified=0,latched=false,peakRequested=0,peakMeasured=0,minLoad=6,maxCurrent=0;
    const samples=[];
    for(let tick=0;tick<maxTicks;tick++) {
      const sensorPosition=position,reading=reflection(course,sensorPosition,state.bias);
      qualified=reading<=rule.thresholdPct ? Math.min(qualified+1,rule.consecutiveReadings) : 0;
      const triggered=qualified>=rule.consecutiveReadings;
      if(triggered && rule.latchStop) latched=true;
      const stopped=rule.latchStop ? latched : triggered;
      const requested=stopped?0:rule.speedCmS,response=driveResponse(requested,state);
      const acceleration=response.attainable>=speed ? 30 : 24;
      const nextSpeed=speed+clamp(response.attainable-speed,-acceleration*dt,acceleration*dt);
      position=Math.min(course.lengthCm,position+(speed+nextSpeed)*.5*dt);
      const pt=pointAt(course,position);
      samples.push({timeS:rounded((tick+1)*dt),sensorPositionCm:rounded(sensorPosition),reflectancePct:reading,
        requestedCmS:requested,measuredCmS:rounded(nextSpeed),positionCm:rounded(position),
        driveVolts:response.driveVolts,currentAmps:rounded(response.currentAmps),qualifyingReadings:qualified,
        stopped,xCm:rounded(pt.x),yCm:rounded(pt.y)});
      peakRequested=Math.max(peakRequested,requested);peakMeasured=Math.max(peakMeasured,nextSpeed);
      if(requested>0) minLoad=Math.min(minLoad,response.driveVolts);
      maxCurrent=Math.max(maxCurrent,response.currentAmps);
      speed=nextSpeed;
      // With a latched stop, or a stationary qualifying sensor, another tick cannot restart motion.
      if(position>=course.lengthCm || (stopped && speed===0)) break;
    }
    const final=samples.at(-1),outcome=position<course.markStartCm ? (final.stopped?"early":"short") :
      position<=course.markEndCm && speed===0 ? "parked" : "passed";
    const fingerprint=ruleFingerprint(rule);
    const summary={course:course.kind,courseId:course.id,markStartCm:course.markStartCm,markEndCm:course.markEndCm,
      stopPositionCm:rounded(position),elapsedS:final.timeS,peakRequestedCmS:peakRequested,
      peakMeasuredCmS:rounded(peakMeasured),minLoadVolts:minLoad,maxCurrentAmps:rounded(maxCurrent),
      outcome,success:outcome==="parked",ruleFingerprint:fingerprint,
      threshold:rule.thresholdPct,consecutiveReadings:rule.consecutiveReadings,latchStop:rule.latchStop,speedCmS:rule.speedCmS};
    return {engineVersion:VERSION,ruleFingerprint:fingerprint,
      settings:{level:settings.level || "high-school",course:course.kind,ruleProgram:{...rule},interventions:[...state.interventions]},
      course:{id:course.id,kind:course.kind,lengthCm:course.lengthCm,markStartCm:course.markStartCm,
        markEndCm:course.markEndCm,seamStartCm:course.seamStartCm,seamWidthCm:course.seamWidthCm,
        guide:course.path.map(p=>[rounded(p.x),rounded(p.y)])},summary,samples};
  }
  function testMeasurement(test,caseKind,rawInterventions=[]) {
    const state=condition(caseKind,rawInterventions),response=driveResponse(12,state);
    let values,label;
    if(test === "supply") {
      values={loadedVolts:response.driveVolts,requestedCmS:12,measuredCmS:rounded(response.attainable)};
      label="Standard drive test: 12 cm/s requested; loaded supply " + values.loadedVolts.toFixed(1) +
        " V; settled wheel speed " + values.measuredCmS.toFixed(1) + " cm/s.";
    } else if(test === "current") {
      values={currentAmps:rounded(response.currentAmps),requestedCmS:12,measuredCmS:rounded(response.attainable)};
      label="Standard drive test: 12 cm/s requested; motor current " + values.currentAmps.toFixed(2) +
        " A; settled wheel speed " + values.measuredCmS.toFixed(1) + " cm/s.";
    } else if(test === "reference") {
      values={palePct:clamp(82+state.bias,0,100),darkPct:clamp(18+state.bias,0,100)};
      label="Stationary reference check: pale tile " + values.palePct + "%; dark tile " + values.darkPct +
        "%. Their reference values are 82% and 18%.";
    } else if(test === "freewheel") {
      values={travelCm:state.drag?6:15};
      label="Equal-push check with the drive disconnected: wheel travel " + values.travelCm.toFixed(1) +
        " cm. The freely moving reference travels 15.0 cm.";
    } else throw new Error("Choose supply, current, reference or freewheel measurement.");
    return {modelVersion:VERSION,test,label,values,configuration:{interventions:[...state.interventions]}};
  }
  function diagnosisFromEvidence(measurements) {
    if(!Array.isArray(measurements)) return null;
    const usable=measurements.map(m=>m?.measurement || m).filter(m=>record(m) &&
      ["supply","current","reference","freewheel"].includes(m.test) && record(m.values) &&
      Object.values(m.values).every(finite));
    if(!usable.length) return null;
    const configKey=m=>{
      try{return JSON.stringify(canonicalInterventions(m.configuration?.interventions || []));}
      catch{return null;}
    };
    const lastKey=configKey(usable.at(-1));
    if(lastKey===null) return null;
    const latest={};
    for(const m of usable) if(configKey(m)===lastKey) latest[m.test]=m.values;
    const causes=[];
    if(latest.supply?.loadedVolts>=0 && latest.supply.loadedVolts<4) causes.push("supply");
    if((latest.current?.currentAmps>.6) || (latest.freewheel?.travelCm>=0 && latest.freewheel.travelCm<10)) causes.push("drag");
    if(latest.reference?.palePct<50 && latest.reference?.darkPct<=5) causes.push("sensor");
    if(causes.length===1) return causes[0];
    if(causes.length>1) return null;
    const normalSupply=latest.supply?.loadedVolts>=5.8 && latest.supply.loadedVolts<=6.2;
    const normalCurrent=latest.current?.currentAmps>=.25 && latest.current.currentAmps<=.35;
    const normalReference=Math.abs((latest.reference?.palePct ?? -999)-82)<=1 && Math.abs((latest.reference?.darkPct ?? -999)-18)<=1;
    return normalSupply && normalCurrent && normalReference ? "none" : null;
  }
  const api=Object.freeze({VERSION,RULE_SCHEMA,DEFAULT_RULE,FAMILIES,INTERVENTIONS,validParameters,
    normalizeRule,ruleFingerprint,ruleSummary,courseFor,pointAt,scenarioFor,simulate,testMeasurement,diagnosisFromEvidence});
  (typeof window!=="undefined"?window:globalThis).RoverInvestigationModel=api;
  if(typeof module!=="undefined" && module.exports) module.exports=api;
})();
