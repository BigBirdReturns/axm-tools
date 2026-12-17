/* Replay every order line with the browser engine and write "<id> <caseSha256> <runSha256>" per line.
   usage: node replay_all.js <orders.jsonl> <asOf> <out.txt> */
"use strict";
const fs=require("fs"), readline=require("readline"), path=require("path");
const flow=require(path.join(__dirname,"purchase_flow.js"));
const [source,asOf,target]=process.argv.slice(2);
(async()=>{
  const out=fs.createWriteStream(target);
  const lines=readline.createInterface({input:fs.createReadStream(source,{encoding:"utf8"}),crlfDelay:Infinity});
  let count=0;
  for await(const text of lines) {
    if(!text) continue;
    const trace=JSON.parse(text);
    const record=flow.sourceBpi2019.buildCase(trace,asOf);
    const result=flow.run(record);
    out.write(trace.id+" "+record.sha256+" "+result.sha256+"\n");
    count+=1;
  }
  out.end(()=>console.log(count+" order lines replayed by the browser engine"));
})();
