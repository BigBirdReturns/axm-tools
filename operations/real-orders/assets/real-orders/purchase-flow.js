/* Playback of recorded purchase-order events. Twin of purchase_flow.py and source_bpi2019.py.
   Reads retained records and recalculates. No network, storage or system effects. */
(function(root) {
"use strict";
const CASE_SCHEMA="axm.recorded.purchase-case/1", RUN_SCHEMA="axm.recorded.purchase-run/1";
const DAY_MS=86400000, QUIET_DAYS=90, YEAR_DAYS=365;
const FUNCTIONS=["order","receive","receive-reversed","invoice","invoice-reversed","pay",
  "vendor-invoice-dated","vendor-note-dated","revise-quantity","revise-price","delete","reactivate","note"];
const RULES={
  "order-after-vendor-invoice":"The order was written after the vendor's invoice date.",
  "date-out-of-range":"A date on the record is more than a year before the order, or after the record ends.",
  "invoice-before-receipt":"An invoice was recorded before any goods receipt, on a line that requires receipt first.",
  "paid-before-receipt":"An invoice was cleared for payment with no goods receipt on record.",
  "paid-without-invoice":"A payment was cleared with no invoice on record.",
  "billed-on-consignment":"An invoice or payment was recorded on a consignment line, which is billed outside this record.",
  "activity-on-deleted-line":"A receipt, invoice or payment was recorded on a deleted line."
};
const STANDINGS={
  "closed-paid":[null,"Received, invoiced and cleared. Nothing is waiting."],
  "closed-paid-no-receipt-needed":[null,"Invoiced and cleared. This line needs no goods receipt."],
  "closed-consignment":[null,"Received on consignment. Billing is handled outside this record."],
  "closed-cancelled":[null,"Deleted with nothing received or invoiced."],
  "return-or-credit":[null,"A return or credit: the record shows a reversal with nothing before it to reverse."],
  "open-delivery":["Vendor and receiving","No goods receipt is on record."],
  "open-invoice":["Vendor and accounts payable","Goods are received. No invoice is on record."],
  "open-invoice-no-receipt-needed":["Vendor and accounts payable","No invoice is on record."],
  "open-receipt-for-invoice":["Receiving","An invoice is on record with no goods receipt."],
  "open-payment":["Accounts payable","The latest invoice has not been cleared."],
  "open-reversal":["Accounts payable","An invoice was cancelled after it had been cleared for payment. The cancellation has not been cleared."],
  "open-receipt-after-payment":["Receiving and purchasing","Cleared for payment with no goods receipt on record."]
};
class PurchaseError extends Error {}

function canonical(x) {
  if(Array.isArray(x)) return "["+x.map(canonical).join(",")+"]";
  if(x && typeof x==="object") return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
  if(typeof x==="number"&&!Number.isFinite(x)) throw new PurchaseError("Nonfinite number refused.");
  return JSON.stringify(x);
}
const K=new Uint32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
  0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
  0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
  0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
  0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
  0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
  0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
  0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]);
const W=new Uint32Array(64), ENCODER=new TextEncoder();
function sha256(text) {
  const input=ENCODER.encode(text), length=input.length;
  const bytes=new Uint8Array(Math.ceil((length+9)/64)*64); bytes.set(input); bytes[length]=128;
  const view=new DataView(bytes.buffer);
  view.setUint32(bytes.length-8,Math.floor(length*8/4294967296));
  view.setUint32(bytes.length-4,(length*8)>>>0);
  let h0=0x6a09e667,h1=0xbb67ae85,h2=0x3c6ef372,h3=0xa54ff53a,h4=0x510e527f,h5=0x9b05688c,h6=0x1f83d9ab,h7=0x5be0cd19;
  for(let offset=0;offset<bytes.length;offset+=64) {
    for(let i=0;i<16;i++) W[i]=view.getUint32(offset+i*4);
    for(let i=16;i<64;i++) {
      const a=W[i-15], b=W[i-2];
      W[i]=(W[i-16]+(((a>>>7)|(a<<25))^((a>>>18)|(a<<14))^(a>>>3))+W[i-7]+(((b>>>17)|(b<<15))^((b>>>19)|(b<<13))^(b>>>10)))>>>0;
    }
    let a=h0,b=h1,c=h2,d=h3,e=h4,f=h5,g=h6,h=h7;
    for(let i=0;i<64;i++) {
      const t1=(h+(((e>>>6)|(e<<26))^((e>>>11)|(e<<21))^((e>>>25)|(e<<7)))+((e&f)^(~e&g))+K[i]+W[i])>>>0;
      const t2=((((a>>>2)|(a<<30))^((a>>>13)|(a<<19))^((a>>>22)|(a<<10)))+((a&b)^(a&c)^(b&c)))>>>0;
      h=g; g=f; f=e; e=(d+t1)>>>0; d=c; c=b; b=a; a=(t1+t2)>>>0;
    }
    h0=(h0+a)>>>0; h1=(h1+b)>>>0; h2=(h2+c)>>>0; h3=(h3+d)>>>0;
    h4=(h4+e)>>>0; h5=(h5+f)>>>0; h6=(h6+g)>>>0; h7=(h7+h)>>>0;
  }
  let out="";
  for(const word of [h0,h1,h2,h3,h4,h5,h6,h7]) out+=word.toString(16).padStart(8,"0");
  return out;
}
const digest=value=>sha256(canonical(value));
function sealed(value) {
  const plain=Object.assign({},value); delete plain.sha256;
  plain.sha256=digest(plain); return plain;
}
function verifySeal(value,schema) {
  if(!value||typeof value!=="object"||value.schema!==schema) throw new PurchaseError("Unexpected record schema.");
  const plain=Object.assign({},value), expected=plain.sha256; delete plain.sha256;
  if(expected!==digest(plain)) throw new PurchaseError("Retained record digest differs from its contents.");
}
function ms(text) {
  if(typeof text!=="string"||text.length!==24||text[23]!=="Z") throw new PurchaseError("Use an exact UTC instant.");
  const n=[text.slice(0,4),text.slice(5,7),text.slice(8,10),text.slice(11,13),text.slice(14,16),text.slice(17,19),text.slice(20,23)].map(Number);
  if(n.some(x=>!Number.isInteger(x))) throw new PurchaseError("Use an exact UTC instant.");
  return Date.UTC(n[0],n[1]-1,n[2],n[3],n[4],n[5])+n[6];
}
function initialState() {
  return {ordered:false,deleted:false,receipts:0,invoices:0,invoicesRecorded:0,pays:0,invoiceOpen:false,returnFlow:false,reversalOpen:false,
    changesAfterReceipt:0,vendorInvoiceMs:null,lastRecordedMs:null};
}
function applyEvent(state,event,line,asOfMs) {
  const kind=event.function, at=ms(event.at), found=[];
  const vendorDated=kind==="vendor-invoice-dated"||kind==="vendor-note-dated";
  if(at>asOfMs) found.push("date-out-of-range");
  if(!vendorDated) state.lastRecordedMs=at;
  if(kind==="vendor-invoice-dated") {
    if(state.vendorInvoiceMs===null||at<state.vendorInvoiceMs) state.vendorInvoiceMs=at;
  } else if(kind==="order") {
    if(state.vendorInvoiceMs!==null&&!state.ordered) {
      const gap=Math.floor((at-state.vendorInvoiceMs)/DAY_MS);
      if(gap>YEAR_DAYS) found.push("date-out-of-range");
      else if(gap>=1) found.push("order-after-vendor-invoice");
    }
    state.ordered=true;
  } else if(kind==="receive") {
    if(state.deleted) found.push("activity-on-deleted-line");
    state.receipts+=1;
  } else if(kind==="receive-reversed") {
    if(state.receipts<=0) state.returnFlow=true;
    state.receipts-=1;
  } else if(kind==="invoice") {
    if(state.deleted) found.push("activity-on-deleted-line");
    if(!line.invoiceExpected) found.push("billed-on-consignment");
    else if(line.receiptBeforeInvoice&&state.receipts<=0) found.push("invoice-before-receipt");
    state.invoices+=1; state.invoicesRecorded+=1; state.invoiceOpen=true;
  } else if(kind==="invoice-reversed") {
    if(state.invoices<=0) state.returnFlow=true;
    if(state.pays>0&&!state.invoiceOpen) state.reversalOpen=true;
    state.invoices-=1;
    if(state.invoices<=0) state.invoiceOpen=false;
  } else if(kind==="pay") {
    if(state.returnFlow) { /* a return or credit line: purchase payment rules do not apply */ }
    else if(!line.invoiceExpected) found.push("billed-on-consignment");
    else if(state.invoicesRecorded===0) found.push("paid-without-invoice");
    else if(state.invoices>0) {
      if(state.deleted) found.push("activity-on-deleted-line");
      if(line.requiresReceipt&&state.receipts<=0) found.push("paid-before-receipt");
    }
    state.pays+=1; state.invoiceOpen=false; state.reversalOpen=false;
  } else if(kind==="revise-quantity"||kind==="revise-price") {
    if(state.receipts>0) state.changesAfterReceipt+=1;
  } else if(kind==="delete") {
    state.deleted=true;
  } else if(kind==="reactivate") {
    state.deleted=false;
  } else if(kind!=="note"&&kind!=="vendor-note-dated") {
    throw new PurchaseError("Unknown event function.");
  }
  return found;
}
function settle(state,line) {
  const liveInvoice=state.invoices>0, received=state.receipts>0;
  if(state.returnFlow) return "return-or-credit";
  if(state.deleted&&!received&&!liveInvoice) return "closed-cancelled";
  if(!line.invoiceExpected) return received?"closed-consignment":"open-delivery";
  if(!line.requiresReceipt) {
    if(liveInvoice&&state.invoiceOpen) return "open-payment";
    if(state.reversalOpen) return "open-reversal";
    return liveInvoice?"closed-paid-no-receipt-needed":"open-invoice-no-receipt-needed";
  }
  if(liveInvoice&&state.invoiceOpen) return received?"open-payment":"open-receipt-for-invoice";
  if(state.reversalOpen) return "open-reversal";
  if(liveInvoice) return received?"closed-paid":"open-receipt-after-payment";
  return received?"open-invoice":"open-delivery";
}
const snapshot=state=>({receipts:state.receipts,invoices:state.invoices,pays:state.pays,deleted:state.deleted,invoiceOpen:state.invoiceOpen,returnFlow:state.returnFlow});
function run(caseRecord) {
  verifySeal(caseRecord,CASE_SCHEMA);
  const line=caseRecord.line, asOf=ms(caseRecord.asOf), state=initialState();
  const rows=[], findings=[], seen=new Set();
  let previous=null;
  for(const event of caseRecord.events) {
    if(!FUNCTIONS.includes(event.function)) throw new PurchaseError("Unknown event function.");
    if(seen.has(event.id)) throw new PurchaseError("One event identity appears twice.");
    seen.add(event.id);
    const found=applyEvent(state,event,line,asOf);
    const row={eventId:event.id,at:event.at,by:event.by,function:event.function,name:event.name,
      payloadSha256:digest(event),findings:found,state:snapshot(state),previousSha256:previous};
    row.sha256=digest(row); previous=row.sha256; rows.push(row);
    for(const rule of found) findings.push({rule,eventId:event.id,at:event.at,by:event.by});
  }
  const standing=settle(state,line), owner=STANDINGS[standing][0], last=state.lastRecordedMs;
  const quiet=last===null?0:Math.max(0,Math.floor((asOf-last)/DAY_MS)), isOpen=owner!==null;
  const judged=!state.returnFlow;
  const summary={judged,held:judged&&findings.length===0,rules:[...new Set(findings.map(f=>f.rule))].sort(),
    firstBreak:findings.length?Object.assign({},findings[0]):null,changesAfterReceipt:state.changesAfterReceipt,
    standing,owner,open:isOpen,quietDays:quiet,stuck:isOpen&&quiet>QUIET_DAYS,
    eventCount:rows.length,worthCents:line.worthCents};
  return sealed({schema:RUN_SCHEMA,caseId:caseRecord.caseId,caseSha256:caseRecord.sha256,
    mode:"recorded-events-replay",externalEffects:0,rows,findings,summary,ledgerSha256:previous});
}

/* Source adapter: the only place that knows the source system's own words. */
const SOURCE={recordSet:"BPI Challenge 2019",doi:"10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1",license:"CC BY 4.0"};
const FUNCTION_OF={
  "Create Purchase Order Item":"order","Record Goods Receipt":"receive","Cancel Goods Receipt":"receive-reversed",
  "Record Invoice Receipt":"invoice","Cancel Invoice Receipt":"invoice-reversed","Clear Invoice":"pay",
  "Vendor creates invoice":"vendor-invoice-dated","Vendor creates debit memo":"vendor-note-dated",
  "Change Quantity":"revise-quantity","Change Price":"revise-price",
  "Delete Purchase Order Item":"delete","Reactivate Purchase Order Item":"reactivate"
};
const REQUIRES={
  "3-way match, invoice after GR":[true,true,true],
  "3-way match, invoice before GR":[true,false,true],
  "2-way match":[false,false,true],
  "Consignment":[true,false,false]
};
function buildCase(trace,asOf) {
  const requires=REQUIRES[trace.category];
  if(!requires) throw new PurchaseError("Unknown line kind.");
  const events=[]; let worth=0;
  trace.events.forEach((row,index)=>{
    const name=row[0], fn=Object.prototype.hasOwnProperty.call(FUNCTION_OF,name)?FUNCTION_OF[name]:"note";
    if(fn==="order"&&!worth) worth=row[3];
    events.push({id:"e"+String(index+1).padStart(4,"0"),at:row[1],by:row[2],function:fn,name,worthCents:row[3]});
  });
  const line={document:trace.document,item:trace.item,kind:trace.category,itemType:trace.itemType,
    documentType:trace.documentType,company:trace.company,vendor:trace.vendor,spendArea:trace.spendArea,
    subSpendArea:trace.subSpendArea,requiresReceipt:requires[0],receiptBeforeInvoice:requires[1],
    invoiceExpected:requires[2],worthCents:worth};
  return sealed({schema:CASE_SCHEMA,caseId:trace.id,source:SOURCE,asOf,line,events});
}

const api={CASE_SCHEMA,RUN_SCHEMA,QUIET_DAYS,RULES,STANDINGS,PurchaseError,canonical,sha256,digest,sealed,verifySeal,ms,run,
  sourceBpi2019:{SOURCE,FUNCTION_OF,REQUIRES,buildCase}};
if(typeof module!=="undefined"&&module.exports) module.exports=api;
else root.PurchaseFlow=api;
})(typeof globalThis!=="undefined"?globalThis:this);
