#!/usr/bin/env node
/* Browser acceptance for the built Operations page.
   node browser-test.cjs PAGE.html|URL [--out DIRECTORY] [--require-media]
   PLAYWRIGHT may name a Playwright module; CHROME may name an existing browser.
   Each scenario owns a fresh browser context. Inputs go through visible controls.
   The fallback scenario deliberately denies media playback and advances browser time.
   No generated audio, application-state injection, or remote application writes occur. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL, fileURLToPath } = require('node:url');
let playwright;
if (process.env.PLAYWRIGHT) playwright = require(process.env.PLAYWRIGHT);
else { try { playwright = require('playwright'); } catch { playwright = require('playwright-core'); } }
const [target, ...args] = process.argv.slice(2);
if (!target) throw Error('Usage: node browser-test.cjs PAGE.html|URL [--out DIRECTORY] [--require-media]');
const option = key => { const at = args.indexOf(key); return at < 0 ? undefined : args[at + 1]; };
const out = path.resolve(option('--out') || path.join(__dirname, 'out', 'browser-acceptance'));
const requireMedia = args.includes('--require-media');
const url = /^(https?|file):/i.test(target) ? target : pathToFileURL(path.resolve(target)).href;
fs.mkdirSync(out, { recursive: true });
const results = [], screenshots = [], startedAt = new Date().toISOString();
const clean = value => value.replace(/\s+/g, ' ').trim();
const read = async (page, selector) => clean(await page.locator(selector).innerText());
const idle = page => page.evaluate(() => window.AXMPage.idle());
const click = async (page, selector) => { await page.locator(selector).click(); await idle(page); };
const contains = async (page, selector, expected) => assert.match(await read(page, selector), expected);
const preset = async (page, label) => { await page.getByRole('button', { name: label, exact: true }).click(); await idle(page); };
const settle = page => click(page, '#work');
async function fact(page, id, values, who) {
  if (!await page.locator('#row-' + id).getAttribute('open').then(value => value !== null)) await click(page, '#s-row-' + id);
  for (const [field, value] of Object.entries(values)) {
    const input = page.locator('#' + id + '-' + field);
    if (await input.evaluate(element => element.tagName === 'SELECT')) await input.selectOption(String(value));
    else await input.fill(String(value));
  }
  if (who) await page.locator('#' + id + '-who').fill(who);
  await click(page, '#' + id + '-go');
}
async function shot(page, name) {
  const filename = name + '.png';
  await page.screenshot({ path: path.join(out, filename), fullPage: false });
  screenshots.push(filename);
  return filename;
}
async function layout(page, phase) {
  const size = await page.evaluate(() => ({
    viewport: innerWidth,
    document: document.documentElement.scrollWidth,
    body: document.body.scrollWidth
  }));
  assert.ok(size.document <= size.viewport + 1 && size.body <= size.viewport + 1,
    phase + ': horizontal overflow ' + JSON.stringify(size));
  return size;
}
async function watchReady(page) {
  await page.waitForFunction(() => document.querySelector('#walk').dataset.mode === 'watch' && document.querySelector('#walksay').textContent.length > 0);
}
async function run(browser, name, test, options = {}) {
  const context = await browser.newContext({
    viewport: options.viewport || { width: 1280, height: 900 },
    deviceScaleFactor: 1, colorScheme: 'light', locale: 'en-US',
    timezoneId: 'America/Chicago', reducedMotion: 'reduce', acceptDownloads: true
  });
  const page = await context.newPage(), errors = [];
  page.setDefaultTimeout(15000);
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(deny => {
    window.__acceptanceMedia = [];
    const original = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (...parameters) {
      if (!window.__acceptanceMedia.includes(this)) window.__acceptanceMedia.push(this);
      return deny ? Promise.reject(new DOMException('Playback denied by browser acceptance scenario', 'NotAllowedError')) : original.apply(this, parameters);
    };
  }, !!options.denyAudio);
  if (options.clock) await page.clock.install({ time: new Date('2026-12-23T14:00:00Z') });
  const began = Date.now();
  try {
    const response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    if (response) assert.ok(response.ok(), 'Page HTTP status ' + response.status());
    await page.waitForFunction(() => window.AXMPage && document.querySelector('#say').textContent !== 'Working it out.');
    await idle(page);
    const details = await test(page, context);
    assert.deepEqual(errors, [], 'Uncaught browser errors');
    results.push({ name, pass: true, milliseconds: Date.now() - began, ...(details || {}) });
    console.log((details?.skipped ? 'SKIP ' : 'PASS ') + name);
  } catch (error) {
    const filename = 'failure-' + String(results.length + 1).padStart(2, '0') + '.png';
    await page.screenshot({ path: path.join(out, filename), fullPage: true }).catch(() => {});
    results.push({ name, pass: false, milliseconds: Date.now() - began, error: error.stack || String(error), pageErrors: errors, screenshot: filename });
    console.error('FAIL ' + name + ': ' + error.message);
  } finally { await context.close(); }
}

(async () => {
  const browser = await playwright.chromium.launch({
    ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}),
    headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage']
  });
  try {
    await run(browser, 'Both lines start from the published example data', async page => {
      assert.deepEqual(await page.locator('#tabs button').allTextContents(), ['Own brand', 'Private label']);
      await contains(page, '.from', /Every number here is an example/);
      await contains(page, '#say', /^Yes, all four\.$/);
      const expected = { ship_4471: 120, ship_4480: 70, ship_4482: 150, ship_4485: 40 };
      for (const [id, cases] of Object.entries(expected)) await contains(page, '#order-' + id + '>summary', new RegExp('All ' + cases + ' cases can ship'));
      await click(page, '#tab-private-label');
      await contains(page, '#say', /^Yes, Harbor's order can ship\.$/);
      await contains(page, '#order-ship_7712>summary', /130 of 130 cases can ship/);
      await contains(page, '#more', /18 lb will be left to return to Harbor Foods/);
      return { ownBrandCases: expected, privateLabelCases: 130, materialReturnPounds: 18 };
    });

    await run(browser, 'Oregano correction invalidates its dependents and retains the other four answers', async page => {
      const before = {};
      for (const id of ['ship_4482', 'ship_4485']) before[id] = await read(page, '#order-' + id);
      await preset(page, 'Oregano weighs 22 lb light');
      await contains(page, '#say', /^Not settled\.$/);
      await contains(page, '#barsay', /5 answers rest on that\. 4 stand as they are/);
      await contains(page, '#order-ship_4480>summary', /Not settled/);
      for (const [id, text] of Object.entries(before)) assert.equal(await read(page, '#order-' + id), text);
      await settle(page);
      await contains(page, '#order-ship_4480>summary', /51 of 70 cases can ship, 19 short/);
      await contains(page, '#lastly', /5 answers worked out again\. 4 answers left alone/);
      await click(page, '#s-order-ship_4480');
      await contains(page, '#order-ship_4480 .because', /oregano lot O-431 is only enough for 513 lb of the 600 lb batch/);
      await contains(page, '#order-ship_4480 .replaced', /All 70 cases can ship/);
      await contains(page, '#log', /Pounds received 100 to 78|pounds received 100 to 78/);
      await contains(page, '#log', /Receiving/);
      await contains(page, '#log', /4 answers never touched/);
      return { order4480: '51 of 70', rechecked: 5, untouched: 4 };
    });

    await run(browser, 'Contradictory and invalid own-brand inputs cannot promise negative output', async page => {
      await fact(page, 'oregano', { received: '-1' });
      await contains(page, '#row-oregano .err', /needs a number/);
      assert.equal(await page.locator('#bar').isVisible(), false);
      await fact(page, 'oregano', { received: '0', sampled: '1' }, 'Receiving correction');
      await settle(page);
      await contains(page, '#say', /^Cannot say yet\.$/);
      await contains(page, '#order-ship_4480>summary', /Cannot say yet/);
      await contains(page, '#more', /oregano lot O-431 shows 1 lb pulled from only 0 lb received/i);
      await contains(page, '#order-ship_4482>summary', /All 150 cases can ship/);
      assert.doesNotMatch(await read(page, '#goods'), /(?:^|\s)-\d[\d,.]*\s+(?:cases|lb)/);
      return { contradictoryReceivedPounds: 0, sampledPounds: 1, downstreamAnswer: 'unknown', unaffectedSazonOrder: 150 };
    });

    await run(browser, 'A production release moves only the explicitly released garlic', async page => {
      for (const label of ['Oregano weighs 22 lb light', 'The lab holds the garlic', 'Swap in garlic lot G-2231, 300 lb']) {
        await preset(page, label); await settle(page);
      }
      await contains(page, '#s-row-sheet_adobo', /210 lb of garlic held/);
      await contains(page, '#s-row-pack_adobo', /171 of 200 cases can be packed/);
      await contains(page, '#s-row-pack_sazon', /128 of 200 cases can be packed/);
      await contains(page, '#more', /30 lb of the garlic held for Adobo is not needed/);
      await preset(page, "Release 30 lb of Adobo's garlic to Sazón");
      await contains(page, '#s-row-sheet_adobo', /180 lb of garlic held/);
      await contains(page, '#say', /^Not settled\.$/);
      await settle(page);
      await contains(page, '#s-row-pack_adobo', /171 of 200 cases can be packed/);
      await contains(page, '#s-row-pack_sazon', /173 of 200 cases can be packed/);
      await contains(page, '#order-ship_4482>summary', /All 150 cases can ship/);
      await contains(page, '#order-ship_4485>summary', /23 of 40 cases can ship/);
      await contains(page, '#log', /Production/);
      return { heldBeforePounds: 210, releasedPounds: 30, heldAfterPounds: 180, adoboCases: [171, 171], sazonCases: [128, 173] };
    });

    await run(browser, 'Private-label approval and the roll must agree before packing', async page => {
      await click(page, '#tab-private-label');
      await preset(page, 'Harbor approves label D');
      await contains(page, '#barsay', /3 answers rest on that\. 1 stands as it is/);
      await settle(page);
      await contains(page, '#say', /^No, nothing ships\.$/);
      await contains(page, '#s-row-use_bulk', /780 lb, enough for the order/);
      await contains(page, '#s-row-pack', /Do not run the line/);
      await contains(page, '#more', /label C is on the roll and Harbor approved D/i);
      await preset(page, 'Load the D labels'); await settle(page);
      await contains(page, '#order-ship_7712>summary', /130 of 130 cases can ship/);
      return { labelMismatchBlocksPacking: true, materialRemainsUsablePounds: 780, restoredShipmentCases: 130 };
    });

    await run(browser, 'Private-label ownership and allergen evidence control shipment', async page => {
      await click(page, '#tab-private-label');
      await fact(page, 'bulk', { belongs: 'Another customer' }, 'Receiving'); await settle(page);
      await contains(page, '#s-row-use_bulk', /Do not use/);
      await contains(page, '#order-ship_7712>summary', /Nothing can ship, 130 short/);
      await contains(page, '#more', /belongs to Another customer, not Harbor Foods/);
      await fact(page, 'bulk', { belongs: 'Harbor Foods' }); await settle(page);
      await preset(page, 'Line 2 has not been swabbed'); await settle(page);
      await contains(page, '#say', /^Cannot say yet\.$/);
      await contains(page, '#more', /line 2 has not been swabbed since sesame/i);
      await fact(page, 'line', { swab: '1' }); await settle(page);
      await contains(page, '#say', /^No, nothing ships\.$/);
      await contains(page, '#more', /line 2 failed its swab after sesame/i);
      await fact(page, 'line', { swab: '0' }); await settle(page);
      await contains(page, '#say', /^Yes, Harbor's order can ship\.$/);
      return { wrongOwner: 'stopped', missingSwab: 'unknown', failedSwab: 'stopped', passedSwab: '130 cases can ship' };
    });

    await run(browser, 'Contradictory customer material remains unknown with its reason', async page => {
      await click(page, '#tab-private-label');
      await fact(page, 'bulk', { received: '0', sampled: '1' }); await settle(page);
      await contains(page, '#say', /^Cannot say yet\.$/);
      await contains(page, '#order-ship_7712>summary', /Cannot say yet/);
      await contains(page, '#more', /lot HF-88 shows 1 lb pulled from only 0 lb received/i);
      assert.doesNotMatch(await read(page, '#goods'), /(?:^|\s)-\d[\d,.]*\s+(?:cases|lb)/);
    });

    await run(browser, 'Downloaded records reopen with provenance, replaced answers and persisted state', async page => {
      await preset(page, 'Oregano weighs 22 lb light'); await settle(page);
      const downloaded = page.waitForEvent('download');
      await click(page, '#save');
      const download = await downloaded;
      assert.equal(download.suggestedFilename(), 'own-brand-record.json');
      const file = path.join(out, download.suggestedFilename()); await download.saveAs(file);
      const record = JSON.parse(fs.readFileSync(file, 'utf8'));
      assert.equal(record.schema, 'axm-operation-record/1');
      assert.equal(record.operation.evidence_class, 'synthetic');
      assert.ok(record.log.some(entry => entry.kind === 'change' && entry.fact === 'oregano' && entry.who === 'Receiving'));
      assert.equal(record.boxes.ship_4480.decisions.length, 2);
      await click(page, '#reset'); await contains(page, '#say', /^Yes, all four\.$/);
      await page.locator('#file').setInputFiles(file); await idle(page);
      await page.waitForFunction(() => document.querySelector('#told').textContent.startsWith('Opened.'));
      await contains(page, '#order-ship_4480>summary', /51 of 70 cases can ship/);
      await click(page, '#s-order-ship_4480'); await contains(page, '#order-ship_4480 .replaced', /All 70 cases can ship/);
      await contains(page, '#log', /Receiving/);
      await click(page, '#recheck'); await contains(page, '#told', /Every one matches/);
      await click(page, '#alter'); await contains(page, '#told', /It would not open: that answer no longer follows from its numbers/);
      await page.reload({ waitUntil: 'domcontentloaded' });
      await page.waitForFunction(() => document.querySelector('#lastly').textContent.includes('Picked up where you left off.'));
      await contains(page, '#order-ship_4480>summary', /51 of 70 cases can ship/);
      return { filename: download.suggestedFilename(), changedBy: 'Receiving', order4480HistoricalAnswers: 2, reopenedAndRecomputed: true, survivesReload: true };
    });

    await run(browser, 'The wiring map exposes the actual oregano dependency boundary', async page => {
      await click(page, '#map-oregano');
      await contains(page, '#mapsay', /Oregano reaches 5 of 9 answers\. The other 4 are never touched/);
      assert.deepEqual(await page.locator('#map .hit').evaluateAll(elements => elements.map(element => element.id).sort()),
        ['blend_adobo', 'pack_adobo', 'ship_4471', 'ship_4480', 'spare_garlic'].map(id => 'map-' + id).sort());
      assert.ok(await page.locator('#map svg path.on').count() > 0);
    });

    await run(browser, 'Watch uses available narration and preserves the operator state on stop', async page => {
      await preset(page, 'Order 4471 adds 20 cases'); await settle(page);
      await contains(page, '#order-ship_4471>summary', /All 140 cases can ship/);
      const voice = await page.evaluate(() => window.AXM_SHOW.voice);
      if (requireMedia) assert.ok(voice, 'Narration source is required for published media acceptance');
      await click(page, '#go-watch'); await watchReady(page);
      await contains(page, '#order-ship_4471>summary', /All 120 cases can ship/);
      let narration = 'No voice is configured; reading pace is active';
      if (voice) {
        await page.waitForFunction(() => window.__acceptanceMedia.some(media => !media.paused && media.currentTime > 0.1), { timeout: 15000 });
        narration = await page.evaluate(() => { const media = window.__acceptanceMedia[0]; return { source: media.currentSrc, currentTime: media.currentTime, readyState: media.readyState }; });
      }
      await click(page, '#walk-pause'); await contains(page, '#walk-pause', /^Play$/);
      // Pause freezes the clock before the next animation frame paints its final width.
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const paused = await page.locator('#walkbar').evaluate(element => parseFloat(element.style.width));
      const pausedAudioTime = voice ? await page.evaluate(() => window.__acceptanceMedia[0].currentTime) : null;
      await page.waitForTimeout(220);
      const afterPause = await page.locator('#walkbar').evaluate(element => parseFloat(element.style.width));
      assert.ok(Math.abs(afterPause - paused) < 0.001);
      if (voice) {
        assert.equal(await page.evaluate(() => window.__acceptanceMedia[0].paused), true);
        assert.equal(await page.evaluate(() => window.__acceptanceMedia[0].currentTime), pausedAudioTime, 'Narration time must remain stopped while paused');
      }
      await click(page, '#walk-pause'); await contains(page, '#walk-pause', /^Pause$/);
      await page.waitForFunction(before => parseFloat(document.querySelector('#walkbar').style.width) > before, paused);
      await click(page, '#walk-stop'); assert.equal(await page.locator('#walk').isVisible(), false);
      await contains(page, '#order-ship_4471>summary', /All 140 cases can ship/);
      await click(page, '#go-watch'); await watchReady(page);
      assert.equal(await read(page, '#walksay'), await page.evaluate(() => AXM_SHOW.beats[0].say));
      await click(page, '#walk-stop'); await contains(page, '#order-ship_4471>summary', /All 140 cases can ship/);
      return { narration, stopRestoredOrder4471Cases: 140, pauseResumeRestart: true, pauseObservation: { progressBefore: paused, progressAfter: afterPause, audioTime: pausedAudioTime, observationMilliseconds: 220 } };
    });

    await run(browser, 'Watch completes its real controls when browser audio is unavailable', async page => {
      const show = await page.evaluate(() => ({ beats: AXM_SHOW.beats, seconds: AXM_SHOW.seconds }));
      await click(page, '#go-watch'); await watchReady(page);
      const began = await page.evaluate(() => performance.now());
      async function advanceTo(seconds) {
        const elapsed = await page.evaluate(start => performance.now() - start, began);
        await page.clock.fastForward(Math.max(0, Math.round(seconds * 1000 - elapsed)));
        await idle(page);
      }
      await advanceTo(show.beats[1].press[0] + 1);
      await page.waitForFunction(() => document.querySelector('#barsay').textContent.includes('5 answers rest on that'));
      await contains(page, '#say', /^Not settled\.$/);
      await advanceTo(show.beats[3].press[0] + 1);
      await page.waitForFunction(() => document.querySelector('#order-ship_4480>summary').textContent.includes('51 of 70'));
      await advanceTo(show.seconds + 2);
      await page.waitForFunction(() => document.querySelector('#walk').dataset.mode === 'end');
      await contains(page, '#walksay', /That was the page itself, on example numbers/);
      await contains(page, '#say', /^Yes, all four\.$/);
      await click(page, '#walk-watch'); await watchReady(page);
      assert.equal(await read(page, '#walksay'), show.beats[0].say);
      await click(page, '#walk-stop');
      return { simulatedCondition: 'HTMLMediaElement.play rejects', automaticCorrectionAndWork: true, completed: true, restart: true, browserTimeAdvanced: true };
    }, { denyAudio: true, clock: true });

    await run(browser, 'Walk me through it waits for each user action and finishes the full sequence', async page => {
      const beats = await page.evaluate(() => AXM_SHOW.beats);
      await click(page, '#go-try');
      for (let index = 0; index < beats.length; index++) {
        const beat = beats[index];
        await page.waitForFunction(say => document.querySelector('#walksay').textContent === say, beat.say);
        if (beat.press) {
          assert.equal(await page.locator('#walk-next').count(), 0, 'Required action must not be bypassed at beat ' + (index + 1));
          await click(page, beat.press[1]);
          const after = beat.ring.find(ring => ring[0] > beat.press[0] && !ring[2]);
          if (!after) continue;
        }
        await page.locator('#walk-next').waitFor({ state: 'visible' });
        if (index === beats.length - 1) await contains(page, '#walk-next', /^Done$/);
        await click(page, '#walk-next');
      }
      await page.waitForFunction(() => document.querySelector('#walk').hidden);
      await contains(page, '#order-ship_4480>summary', /51 of 70 cases can ship/);
      await contains(page, '#log', /Receiving/);
      return { completedBeats: beats.length, userActionsRequired: beats.filter(beat => beat.press).length, resultingOrder4480: '51 of 70' };
    });

    for (const viewport of [{ width: 1280, height: 900 }, { width: 360, height: 740 }]) {
      await run(browser, 'Controls fit the ' + viewport.width + 'px viewport in both lines and walkthrough', async page => {
        const phases = { ownBrand: await layout(page, 'Own brand') };
        await shot(page, viewport.width === 360 ? 'phone-own-brand' : 'desktop-own-brand');
        await fact(page, 'oregano', { received: '78' });
        phases.pending = await layout(page, 'Open fact and pending correction');
        const work = await page.locator('#work').boundingBox();
        assert.ok(work.x >= 0 && work.x + work.width <= viewport.width + 1 && work.y >= 0 && work.y + work.height <= viewport.height + 1, 'Work control must remain in the viewport');
        await settle(page);
        await click(page, '#tab-private-label');
        await click(page, '#s-row-label');
        phases.privateLabel = await layout(page, 'Private label with open label');
        await page.evaluate(() => scrollTo(0, 0));
        await shot(page, viewport.width === 360 ? 'phone-private-label' : 'desktop-private-label');
        await click(page, '#go-try');
        phases.walkthrough = await layout(page, 'Walkthrough');
        await click(page, '#walk-next');
        await click(page, '#try-0');
        await page.waitForFunction(() => !document.querySelector('#bar').hidden);
        phases.walkthroughPending = await layout(page, 'Walkthrough with pending correction');
        await page.keyboard.press('Escape');
        await page.waitForFunction(() => document.querySelector('#walk').hidden);
        return { viewport, phases };
      }, { viewport });
    }

    await run(browser, 'Published video links load playable media', async (page, context) => {
      const links = await page.locator('a[href]').evaluateAll(elements => [...new Set(elements.map(element => element.href).filter(href => /\.mp4(?:[?#]|$)/i.test(href)))]);
      if (!links.length && !requireMedia) return { skipped: true, mediaChecks: 'No video links in this build; --require-media makes this a failure' };
      assert.ok(links.length >= 2, 'Both desktop and phone video links must be present');
      const media = [];
      for (const link of links) {
        if (link.startsWith('file:')) {
          const file = fileURLToPath(link);
          assert.ok(fs.statSync(file).size > 1024, 'Video file is empty: ' + file);
        } else {
          const response = await context.request.get(link, { headers: { Range: 'bytes=0-31' }, timeout: 45000 });
          assert.ok(response.status() === 200 || response.status() === 206, link + ': HTTP ' + response.status());
          assert.match(response.headers()['content-type'] || '', /video\/mp4|application\/octet-stream/i);
          assert.ok((await response.body()).subarray(0, 64).includes(Buffer.from('ftyp')), 'MP4 container header missing: ' + link);
          await response.dispose();
        }
        const metadata = await page.evaluate(async source => {
          const video = [...document.querySelectorAll('video')].find(element =>
            element.currentSrc === source || element.src === source ||
            [...element.querySelectorAll('source')].some(child => child.src === source));
          if (!video) throw Error('Linked video has no embedded player: ' + source);
          if (!video.controls) throw Error('Embedded video needs visible playback controls');
          video.scrollIntoView({ block: 'center' });
          video.muted = true;
          const beforeTime = video.currentTime;
          const frameCounter = typeof video.webkitDecodedFrameCount === 'number' ? 'webkitDecodedFrameCount' : 'presentedVideoFrames';
          const decoded = () => frameCounter === 'webkitDecodedFrameCount' ? video.webkitDecodedFrameCount : video.getVideoPlaybackQuality().totalVideoFrames - video.getVideoPlaybackQuality().droppedVideoFrames;
          const beforeFrames = decoded();
          try {
            let playTimeout;
            try {
              await Promise.race([video.play(), new Promise((resolve, reject) => { playTimeout = setTimeout(() => reject(Error('Video playback did not start')), 15000); })]);
            } finally { clearTimeout(playTimeout); }
            await new Promise((resolve, reject) => {
              const began = performance.now();
              const check = () => {
                if (video.error) return reject(Error('Video playback error ' + video.error.code));
                if (video.currentTime >= beforeTime + 0.2 && decoded() > beforeFrames) return resolve();
                if (performance.now() - began > 15000) return reject(Error('Video playback did not advance and decode new frames'));
                setTimeout(check, 30);
              };
              check();
            });
            return {
              source, seconds: video.duration, width: video.videoWidth, height: video.videoHeight,
              advancedSeconds: video.currentTime - beforeTime,
              decodedFrames: decoded() - beforeFrames, frameCounter
            };
          } finally { video.pause(); }
        }, link);
        assert.ok(metadata.seconds > 1 && metadata.width > 0 && metadata.height > 0, 'Video must have duration and picture dimensions');
        assert.ok(metadata.advancedSeconds >= 0.2 && metadata.decodedFrames > 0, 'Video must advance playback and decode new frames');
        media.push(metadata);
      }
      assert.ok(media.some(video => video.width > video.height), 'A landscape video is required');
      assert.ok(media.some(video => video.height > video.width), 'A portrait video is required');
      return { media };
    });
  } finally { await browser.close(); }
  const failed = results.filter(result => !result.pass).length;
  const skipped = results.filter(result => result.skipped).length;
  const report = {
    schema: 'axm-operation-browser-acceptance/1', target: url, startedAt,
    finishedAt: new Date().toISOString(), status: failed ? 'FAIL' : 'PASS',
    passed: results.length - failed - skipped, total: results.length - skipped, skipped, requireMedia, screenshots, checks: results
  };
  fs.writeFileSync(path.join(out, 'browser-report.json'), JSON.stringify(report, null, 2) + '\n');
  console.log(report.status + ' ' + report.passed + '/' + report.total + (skipped ? ' (' + skipped + ' skipped)' : '') + ' - ' + path.join(out, 'browser-report.json'));
  process.exitCode = failed ? 1 : 0;
})().catch(error => { console.error(error); process.exitCode = 1; });
