#!/usr/bin/env node
/* Record the walk. The film is the page playing itself one frame at a time, so it cannot show anything the page does not do.
   node show/record.cjs PAGE.html wide|phone OUT.mp4 [--sound narration.wav] [--fonts fonts.css]
   node show/record.cjs PAGE.html wide|phone OUT_FOLDER --stills 3,12.5,40
   PLAYWRIGHT = path of a playwright-core folder, CHROME = path of a browser. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process');
const {chromium}=require(process.env.PLAYWRIGHT||'playwright-core');
const [PAGE,shape,OUT,...rest]=process.argv.slice(2),opt=k=>{const i=rest.indexOf('--'+k);return i<0?null:rest[i+1];};
const SHAPES={wide:{width:1280,height:720,scale:1.5},phone:{width:360,height:640,scale:3}},V=SHAPES[shape],FPS=30;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox','--hide-scrollbars','--force-color-profile=srgb','--font-render-hinting=none']});
 const page=await browser.newPage({viewport:{width:V.width,height:V.height},deviceScaleFactor:V.scale,colorScheme:'light',timezoneId:'America/New_York',locale:'en-US'}),errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 // The film's clock is a plant morning, moving twenty seconds for every second of film.
 const morning=Date.parse('2026-12-22T08:02:00-05:00');await page.clock.setFixedTime(morning);
 await page.goto(require('node:url').pathToFileURL(path.resolve(PAGE)).href);if(opt('fonts'))await page.addStyleTag({content:fs.readFileSync(opt('fonts'),'utf8')});
 await page.waitForFunction(()=>window.AXMWalk&&document.querySelector('#say').textContent!=='Working it out.');
 await page.evaluate(async()=>{for(const f of window.AXM_FONTS)await document.fonts.load(f);await document.fonts.ready;await AXMWalk.film();});
 const fonts=await page.evaluate(()=>window.AXM_FONTS.every(f=>document.fonts.check(f))&&[...document.fonts].filter(f=>f.status==='loaded').length>=2);if(!fonts)throw Error('The page fonts did not load');
 const seconds=await page.evaluate(()=>AXMWalk.seconds),frames=Math.ceil(seconds*FPS),want=opt('stills')&&opt('stills').split(',').map(Number);
 const at=async n=>{if(n%FPS===0)await page.clock.setFixedTime(morning+n/FPS*20000);return page.evaluate(t=>AXMWalk.at(t),n/FPS);};
 const shot=()=>page.screenshot({type:'jpeg',quality:92});let last='',buf=null,drawn=0;
 if(want){fs.mkdirSync(OUT,{recursive:true});for(let n=0,k=0;k<want.length;n++){await at(n);if(n/FPS>=want[k]-1e-6)fs.writeFileSync(path.join(OUT,`${shape}_${want[k].toFixed(1).padStart(5,'0')}.jpg`),await shot()),k++;}}
 else{
  const tmp=OUT.replace(/\.mp4$/,'.part.mp4'),sound=opt('sound');
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-',...(sound?['-i',sound]:[]),
   '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-r',String(FPS),'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
   ...(sound?['-map','0:v','-map','1:a','-af','apad','-t',(frames/FPS).toFixed(3),'-c:a','aac','-b:a','160k']:[]),'-movflags','+faststart',tmp],{stdio:['pipe','inherit','inherit']});
  const end=new Promise((ok,no)=>ff.on('close',c=>c?no(Error('ffmpeg '+c)):ok()));
  for(let n=0;n<frames;n++){const key=await at(n);if(key!==last||!buf){buf=await shot();last=key;drawn++;}if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
  ff.stdin.end();await end;fs.renameSync(tmp,OUT);
 }
 await browser.close();console.log(JSON.stringify({out:OUT,shape,seconds,frames,drawn,errors}));if(errors.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1);});
