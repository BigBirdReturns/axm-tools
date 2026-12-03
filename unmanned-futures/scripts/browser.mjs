// UFI Ground Robotics Lab acceptance: real HTTP, browser controls and downloads.
// No module calls, storage writes or test-only application mutations are used.
// Examples:
//   node browser.mjs --page-root /checkout/unmanned-futures
//   node browser.mjs --page-root /checkout/unmanned-futures --playwright /path/to/playwright
// AXM_CHROMIUM_PATH selects an already installed browser. This script downloads nothing.

import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir, stat } from 'node:fs/promises';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';

const here = dirname(fileURLToPath(import.meta.url));
const args = {};
const positional = [];
for (let i = 2; i < process.argv.length; i++) {
  const arg = process.argv[i];
  if (arg.startsWith('--')) args[arg.slice(2)] = process.argv[++i];
  else positional.push(arg);
}
let inferredPageRoot;
for (const candidate of [resolve(here, '..'), resolve(here, '../../axm-tools/unmanned-futures'), resolve(here, '../../unmanned-futures')]) {
  try { if ((await stat(join(candidate, 'index.html'))).isFile() && (await stat(join(candidate, 'lab-core.js'))).isFile()) { inferredPageRoot = candidate; break; } } catch {}
}
const pageRootArgument = args['page-root'] || positional[0] || process.env.AXM_UFI_PAGE_ROOT || inferredPageRoot;
assert(pageRootArgument, 'Supply --page-root pointing to the unmanned-futures directory.');
const PAGE_ROOT = resolve(pageRootArgument);
const PW_MODULE = args.playwright || positional[1] || process.env.AXM_PLAYWRIGHT_MODULE;
const OUT = resolve(args.output || process.env.AXM_UFI_QA_DIR || join(tmpdir(), `ufi-browser-${Date.now()}`));
const ROUTE = '/unmanned-futures/';
assert(!OUT.startsWith(PAGE_ROOT + sep) && OUT !== PAGE_ROOT, 'Keep QA output outside the publishable page directory.');
await mkdir(OUT, { recursive: true });

const MIME = { '.html':'text/html; charset=utf-8', '.js':'text/javascript; charset=utf-8', '.css':'text/css; charset=utf-8', '.json':'application/json', '.svg':'image/svg+xml', '.png':'image/png', '.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.webp':'image/webp', '.woff2':'font/woff2', '.webm':'video/webm', '.mp4':'video/mp4' };
const report = { startedAt:new Date().toISOString(), pageRoot:PAGE_ROOT, outputDirectory:OUT, status:'pending', steps:[], screenshots:[], sourceHashes:{}, pageErrors:[], failedResources:[], externalRequests:[], dialogs:[], browserInstalledByHarness:false, applicationStateMutatedByHarness:false };
for (const name of ['index.html','style.css','app.js','lab-core.js','investigation-model.js','browser-compat.js','assets/fonts.css']) {
  const bytes = await readFile(join(PAGE_ROOT, name));
  report.sourceHashes[name] = createHash('sha256').update(bytes).digest('hex');
}
const server = createServer(async (req, res) => {
  try {
    const pathname = decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname);
    let root, relative;
    if (pathname.startsWith(ROUTE)) { root = PAGE_ROOT; relative = pathname.slice(ROUTE.length) || 'index.html'; }
    else if (pathname.startsWith('/__qa__/')) { root = OUT; relative = pathname.slice('/__qa__/'.length); }
    else { res.writeHead(404).end('not found'); return; }
    let path = resolve(root, relative);
    if (path !== root && !path.startsWith(root + sep)) { res.writeHead(403).end('forbidden'); return; }
    if ((await stat(path)).isDirectory()) path = join(path, 'index.html');
    const bytes = await readFile(path);
    res.writeHead(200, { 'content-type':MIME[extname(path)] || 'application/octet-stream', 'cache-control':'no-store' });
    res.end(bytes);
  } catch { res.writeHead(404).end('not found'); }
});
await new Promise((done, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', done); });
const origin = `http://127.0.0.1:${server.address().port}`;
const url = origin + ROUTE;
report.url = url;

function loadPlaywright() {
  const require = createRequire(import.meta.url);
  const candidates = [PW_MODULE, 'playwright', process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES && join(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES,'playwright'), '/opt/node22/lib/node_modules/playwright'].filter(Boolean);
  const errors = [];
  for (const candidate of candidates) {
    try { return require(candidate); } catch (error) { errors.push(`${candidate}: ${error.message}`); }
  }
  throw Error('An installed Playwright module is required. Use --playwright or AXM_PLAYWRIGHT_MODULE.\n' + errors.join('\n'));
}
function done(name, detail = {}) { report.steps.push({ name, ok:true, ...detail }); console.log('PASS', name); }
function track(page) {
  page.on('pageerror', error => report.pageErrors.push(error.message));
  page.on('request', request => {
    const u = request.url();
    if (!u.startsWith(origin + '/') && !u.startsWith('blob:' + origin + '/') && !u.startsWith('data:')) report.externalRequests.push(u);
  });
  page.on('response', response => { if (response.status() >= 400) report.failedResources.push({ url:response.url(), status:response.status() }); });
  page.on('dialog', async dialog => { report.dialogs.push({ type:dialog.type(), message:dialog.message() }); await dialog.accept(); });
}
async function ready(page) {
  await page.goto(url, { waitUntil:'networkidle' });
  await page.waitForFunction(() => document.documentElement.dataset.labReady === 'true');
  await page.evaluate(() => document.fonts.ready);
}
async function shot(page, name, selector) {
  const path = join(OUT, name + '.png');
  if (selector) await page.locator(selector).screenshot({ path, animations:'disabled' });
  else await page.screenshot({ path, fullPage:false, animations:'disabled' });
  report.screenshots.push({ name, path, viewport:page.viewportSize(), selector:selector || null });
}
async function number(page, selector, expected, tolerance = .011) {
  const text = (await page.locator(selector).innerText()).trim();
  const actual = Number.parseFloat(text);
  assert(Number.isFinite(actual) && Math.abs(actual - expected) <= tolerance, `${selector}: expected ${expected}, saw ${text}`);
  return actual;
}
async function instrument(page, test, expected) {
  await page.locator(`[data-measure="${test}"]`).click();
  await number(page, '#reading-' + test, expected);
}
async function writeReason(page, selector, value) { await page.locator(selector).fill(value); await page.locator(selector).press('Tab'); }
async function rule(page, count) {
  await page.locator('#rule-speed').selectOption('12');
  await page.locator('#rule-count').selectOption(String(count));
  await page.locator('#rule-latch').check();
  await page.locator('#apply-rule').click();
}
async function run(page, expected) {
  const before = Number(await page.locator('#notebook-count').innerText());
  await page.locator('#run-rover').click();
  await page.waitForFunction(n => Number(document.getElementById('notebook-count').textContent) > n, before);
  const value = Number.parseFloat(await page.locator('#stop-position').innerText());
  assert(Number.isFinite(value), 'A completed run must expose its final position.');
  if (expected !== undefined) assert(Math.abs(value - expected) <= .06, `Expected final position ${expected}; saw ${value}`);
  return value;
}
async function download(page, selector, name) {
  const pending = page.waitForEvent('download');
  await page.locator(selector).click();
  const item = await pending;
  const path = join(OUT, name);
  await item.saveAs(path);
  assert.equal(await item.failure(), null, 'The user download must complete.');
  return path;
}
async function exportRecord(page, name) {
  if (!await page.locator('#notebook').isVisible()) await page.locator('#open-notebook').click();
  const path = await download(page, '#export-json', name);
  return { path, record:JSON.parse(await readFile(path, 'utf8')) };
}
async function noOverflow(page, width, label) {
  const data = await page.evaluate(() => ({ viewport:innerWidth, document:document.documentElement.scrollWidth, body:document.body.scrollWidth }));
  assert.equal(data.viewport, width);
  assert(data.document <= width + 1 && data.body <= width + 1, `${label}: horizontal page overflow ${JSON.stringify(data)}`);
  done(label, data);
}

let browser, context, page;
let launchCompleted = false;
try {
  const { chromium } = loadPlaywright();
  const executablePath = args.chromium || process.env.AXM_CHROMIUM_PATH;
  browser = await chromium.launch({ headless:true, ...(executablePath ? { executablePath } : {}) });
  launchCompleted = true;
  report.browserVersion = browser.version();
  context = await browser.newContext({ viewport:{ width:1440, height:1000 }, acceptDownloads:true, reducedMotion:'reduce' });
  page = await context.newPage(); track(page); page.setDefaultTimeout(15000);
  await ready(page);
  assert.equal(await page.locator('h1').count(), 1);
  assert.equal(await page.locator('#tab-technical').getAttribute('aria-selected'), 'true');
  assert(await page.evaluate(() => [...document.images].every(i => i.complete && i.naturalWidth > 0)));
  assert(await page.evaluate(() => document.fonts.check('600 16px "Chakra Petch"') && document.fonts.check('400 16px "IBM Plex Sans"')));
  await shot(page, 'desktop-home');
  done('Page, local identity assets and fonts load through HTTP');

  // Keyboard users traverse the tablist through its declared roving focus model.
  await page.locator('#tab-technical').focus();
  await page.keyboard.press('Home');
  assert.equal(await page.locator('#tab-elementary').getAttribute('aria-selected'), 'true');
  assert(await page.locator('#tab-elementary').evaluate(el => el === document.activeElement));
  await page.keyboard.press('ArrowRight');
  assert.equal(await page.locator('#tab-school').getAttribute('aria-selected'), 'true');
  await page.keyboard.press('End');
  assert.equal(await page.locator('#tab-technical').getAttribute('aria-selected'), 'true');
  assert.equal(await page.locator('[role="tab"][tabindex="0"]').count(), 1);
  done('Keyboard Home, ArrowRight and End change pathway and preserve one tab stop');

  const predictionA = 'Case A: I expect wheel drag because healthy voltage can coexist with slow motion.';
  const conclusionA = 'At 6.0 V the rover moved at 4.8 cm/s and drew 0.90 A. Replacing the supply did nothing; freeing the wheel restored 12 cm/s and 0.30 A.';
  await writeReason(page, '#prediction', predictionA);
  await number(page, '#command-speed', 12); await number(page, '#wheel-speed', 4.8);
  await instrument(page, 'supply', 6); await instrument(page, 'current', .9); await instrument(page, 'freewheel', 6);
  await shot(page, 'desktop-instruments', '#workbench');
  await page.locator('[data-repair="replace-supply"]').click();
  await number(page, '#wheel-speed', 4.8);
  assert.match(await page.locator('#comparison-explanation').innerText(), /stayed at 4\.8/);
  await page.locator('[data-repair="release-drag"]').click();
  await number(page, '#wheel-speed', 12);
  await instrument(page, 'current', .3); await instrument(page, 'supply', 6);
  assert.equal(await page.locator('#comparison-body tr').count(), 4);
  assert.match(await page.locator('#comparison-explanation').innerText(), /0\.90 to 0\.30/);
  await run(page, 120.7);
  await writeReason(page, '#conclusion', conclusionA);
  await shot(page, 'desktop-repair-comparison', '#comparison-section');
  done('Rover A retains the unsuccessful supply repair and verifies the mechanical repair');

  const predictionB = 'Case B: measure loaded voltage before choosing a repair.';
  await page.locator('[data-case="B"]').click();
  assert.equal(await page.locator('#prediction').inputValue(), '');
  await writeReason(page, '#prediction', predictionB);
  await instrument(page, 'supply', 2.4); await instrument(page, 'current', .3); await instrument(page, 'freewheel', 15);
  await page.locator('[data-repair="release-drag"]').click(); await number(page, '#wheel-speed', 4.8);
  await page.locator('[data-repair="replace-supply"]').click(); await number(page, '#wheel-speed', 12);
  await instrument(page, 'supply', 6); await run(page, 120.7);
  await page.locator('[data-case="A"]').click();
  assert.equal(await page.locator('#prediction').inputValue(), predictionA);
  assert.equal(await page.locator('#conclusion').inputValue(), conclusionA);
  assert.equal(await page.locator('#comparison-body tr').count(), 4);
  await number(page, '#wheel-speed', 12);
  done('Rover B requires the supply repair; switching cases restores separate writing and trials');

  const elementaryPrediction = 'One reading should stop at the narrow patch; three readings should reach the bay.';
  await page.locator('#tab-elementary').click();
  assert(!await page.locator('#school-controls').isVisible());
  assert(!await page.locator('#technical-controls').isVisible());
  await writeReason(page, '#prediction', elementaryPrediction);
  await rule(page, 1); await run(page, 51.1);
  await rule(page, 3); await run(page, 120.7);
  done('Elementary one-reading rule stops early; three-reading rule parks in the bay');

  const schoolPrediction = 'I will use the pale and dark reference readings and check the same rule on a new course.';
  await page.locator('#tab-school').click();
  assert(await page.locator('#school-controls').isVisible());
  await writeReason(page, '#prediction', schoolPrediction);
  await page.locator('[data-measure="reference"]').click();
  assert.match(await page.locator('#readings-strip').innerText(), /82%/);
  assert.match(await page.locator('#readings-strip').innerText(), /18%/);
  await rule(page, 3); await run(page, 120.7);
  await page.locator('#new-course').click();
  assert.notEqual(await page.locator('#course-name').innerText(), 'Practice course');
  assert.equal(await page.locator('#rule-count').inputValue(), '3');
  await writeReason(page, '#prediction', 'Transfer: the rule remains the same; the course supplies fresh evidence.');
  const transferPosition = await run(page);
  await page.locator('#tab-elementary').click();
  assert.equal(await page.locator('#prediction').inputValue(), elementaryPrediction);
  assert.equal(await page.locator('#rule-count').inputValue(), '3');
  done('School reference measurements and unfamiliar course retain the rule; pathway writing remains separate', { transferPosition });

  await page.locator('#tab-technical').click();
  await page.locator('[data-case="A"]').click();
  const beforeRestore = await exportRecord(page, 'before-condition-reset.json');
  await page.locator('#restore-rover').click(); await number(page, '#wheel-speed', 4.8);
  assert.equal(await page.locator('#prediction').inputValue(), predictionA);
  const beforeReload = await exportRecord(page, 'before-reload.json');
  assert.equal(beforeReload.record.paths.technical.ledger.length, beforeRestore.record.paths.technical.ledger.length + 1);
  assert.deepEqual(beforeReload.record.paths.technical.ledger.slice(0, -1), beforeRestore.record.paths.technical.ledger);
  await page.reload({ waitUntil:'networkidle' });
  await page.waitForFunction(() => document.documentElement.dataset.labReady === 'true');
  assert.equal(await page.locator('#prediction').inputValue(), predictionA);
  await number(page, '#wheel-speed', 4.8);
  const exported = await exportRecord(page, 'learner-notebook.json');
  assert.deepEqual(exported.record, beforeReload.record);
  const notebookText = await page.locator('#notebook-content').textContent();
  for (const text of [predictionA, predictionB, elementaryPrediction, schoolPrediction, conclusionA]) assert(notebookText.includes(text), `Notebook omits ${text}`);
  await shot(page, 'desktop-notebook');
  done('Starting-condition reset preserves historical evidence; reload preserves the complete record');

  const reportPath = await download(page, '#download-report', 'learner-report.html');
  const reportBytes = await readFile(reportPath, 'utf8');
  assert(reportBytes.includes(predictionA) && reportBytes.includes(conclusionA));
  const reportPage = await context.newPage(); track(reportPage);
  await reportPage.goto(origin + '/__qa__/learner-report.html', { waitUntil:'networkidle' });
  assert((await reportPage.locator('body').innerText()).includes(predictionA));
  await reportPage.close();
  done('Readable report downloads and opens independently through an ordinary browser page');

  // A malformed file must leave the current notebook byte-for-byte intact.
  for (const [name, contents] of [['malformed','{"unfinished":'], ['unsupported','{"schema":"unexpected","version":1}']]) {
    await page.locator('#import-json').setInputFiles({ name:name + '-notebook.json', mimeType:'application/json', buffer:Buffer.from(contents) });
    await page.waitForFunction(() => document.getElementById('import-json').value === '' && !document.getElementById('notebook-message').hidden);
    assert.match(await page.locator('#notebook-message').innerText(), /not replaced/i);
    const afterInvalid = await exportRecord(page, `after-${name}-import.json`);
    assert.deepEqual(afterInvalid.record, exported.record);
  }
  done('Malformed JSON and unsupported notebook imports report failure and preserve the current record exactly');

  await page.locator('#fresh-learner').click();
  assert.equal(await page.locator('#notebook-count').innerText(), '0');
  assert.equal(await page.locator('#prediction').inputValue(), '');
  assert(!(await page.locator('#notebook-content').textContent()).includes(predictionA));
  await page.locator('#import-json').setInputFiles(exported.path);
  await page.waitForFunction(() => document.getElementById('toast').textContent.includes('Notebook restored'));
  const restored = await exportRecord(page, 'restored-notebook.json');
  assert.deepEqual(restored.record, exported.record);
  done('Fresh learner starts empty; importing the downloaded notebook restores all cases and pathways');

  const receiver = await browser.newContext({ viewport:{width:1440,height:1000}, acceptDownloads:true, reducedMotion:'reduce' });
  const receiverPage = await receiver.newPage(); track(receiverPage); await ready(receiverPage);
  assert.equal(await receiverPage.locator('#notebook-count').innerText(), '0');
  await receiverPage.locator('#open-notebook').click();
  await receiverPage.locator('#import-json').setInputFiles(exported.path);
  await receiverPage.waitForFunction(() => document.getElementById('toast').textContent.includes('Notebook restored'));
  const received = await exportRecord(receiverPage, 'fresh-profile-restored.json');
  assert.deepEqual(received.record, exported.record);
  await receiver.close();
  done('A fresh browser profile reproduces and restores the exported notebook');

  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height:844 });
    await ready(page);
    await noOverflow(page, width, `${width}px entry has no page-wide overflow`);
    await shot(page, `phone-${width}-home`);
    await page.locator('.menu-toggle').click();
    assert.equal(await page.locator('.menu-toggle').getAttribute('aria-expanded'), 'true');
    await noOverflow(page, width, `${width}px open menu has no page-wide overflow`);
    await page.locator('#site-nav a[href="#lab"]').click();
    assert.equal(await page.locator('.menu-toggle').getAttribute('aria-expanded'), 'false');
    await page.locator('#workbench').scrollIntoViewIfNeeded();
    await shot(page, `phone-${width}-workbench`);
    await noOverflow(page, width, `${width}px workbench has no page-wide overflow`);
    await page.locator('#open-notebook').click();
    await noOverflow(page, width, `${width}px populated notebook has no page-wide overflow`);
  }

  assert.deepEqual(report.externalRequests, [], 'The lab must not issue remote requests.');
  assert.deepEqual(report.failedResources, [], 'Every requested static resource must load.');
  assert.deepEqual(report.pageErrors, [], 'The browser must report no uncaught JavaScript errors.');
  done('Zero remote requests, missing resources or uncaught browser errors');
  report.status = 'passed';
} catch (error) {
  report.status = launchCompleted ? 'failed' : 'blocked';
  report.error = { message:error.message, stack:error.stack };
  console.error(report.status.toUpperCase(), error.stack || error.message);
  if (page && !page.isClosed()) { try { await shot(page, 'failure'); } catch {} }
  process.exitCode = launchCompleted ? 1 : 2;
} finally {
  report.finishedAt = new Date().toISOString();
  await writeFile(join(OUT, 'results.json'), JSON.stringify(report, null, 2) + '\n');
  if (browser) await browser.close();
  await new Promise(done => server.close(done));
  console.log(`UFI_BROWSER_RESULT ${JSON.stringify({ status:report.status, path:join(OUT,'results.json'), steps:report.steps.length, screenshots:report.screenshots.length })}`);
}
