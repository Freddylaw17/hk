/* Page check for the Hong Kong map (added 9 Dec 2026).
   Opens the real page in a headless browser, on a phone and a desktop screen, and fails if:
   - the page throws a JavaScript error;
   - the areas or church points on the map do not match the data;
   - the page jumps while loading (Cumulative Layout Shift above the budget);
   - the main controls (tabs, search, church card, Compare, About, saved-view link) stop working.
   Requests to other sites are blocked, so the result does not depend on the network.
   Run:  node tests/page_check.js   (needs: npm i playwright && npx playwright install chromium) */
const {chromium, devices} = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto');

const ROOT = path.resolve(__dirname, '..');
const CLS_BUDGET = 0.1;            // Google's "good" threshold
const SLOW_MS = 300;
const LEAFLET_SHA256 = '20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=';  // as published by leafletjs.com for 1.9.4
const TYPES = {'.html':'text/html; charset=utf-8', '.js':'application/javascript', '.json':'application/json', '.css':'text/css', '.png':'image/png', '.jpg':'image/jpeg', '.svg':'image/svg+xml', '.txt':'text/plain'};

function serve() {
  return new Promise(res => {
    const s = http.createServer((q, r) => {
      let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
      const f = path.join(ROOT, p);
      if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
      r.writeHead(200, {'content-type': TYPES[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r);
    }).listen(0, '127.0.0.1', () => res(s));
  });
}

const fails = [];
const check = (ok, what) => { console.log((ok ? '  ok   ' : '  FAIL ') + what); if (!ok) fails.push(what); };

async function open(browser, base, opt, hash) {
  const ctx = await browser.newContext(opt), page = await ctx.newPage(), errs = [];
  page.on('pageerror', e => errs.push(e.message));
  await page.addInitScript(() => {
    window.__cls = 0;
    new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true});
  });
  // a slow phone on a slow line: the page paints before its scripts and data arrive, which is when layout shift shows
  const cdp = await ctx.newCDPSession(page); await cdp.send('Emulation.setCPUThrottlingRate', {rate: 4});
  await page.route('**/*', async r => { if (!r.request().url().startsWith(base)) return r.abort();
    if (r.request().resourceType() !== 'document') await new Promise(f => setTimeout(f, SLOW_MS)); try { await r.continue(); } catch (e) {} });
  // the page keeps its map in a private scope; note it when Leaflet creates it
  await page.route('**/vendor/leaflet-1.9.4.js', r => r.fulfill({contentType: 'application/javascript',
    body: fs.readFileSync(path.join(ROOT, 'vendor/leaflet-1.9.4.js'), 'utf8') +
      '\n;L.Map.addInitHook(function(){(window.__maps=window.__maps||[]).push(this)});'}));
  await page.goto(base + '/' + (hash || ''), {waitUntil: 'load'});
  await page.waitForTimeout(7000);
  await cdp.send('Emulation.setCPUThrottlingRate', {rate: 1});   // full speed again for the control checks
  return {ctx, page, errs};
}
const onMap = page => page.evaluate(() => {
  const M = window.__maps.find(m => m._container.id === 'lmap'); let areas = 0, points = 0;
  M.eachLayer(l => { if (l instanceof L.CircleMarker) points++; else if (l instanceof L.Polygon && l.feature && l.options.fillColor) areas++; });
  return {areas, points};
});

(async () => {
  const sha = crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, 'vendor/leaflet-1.9.4.js'))).digest('base64');
  console.log('Leaflet file'); check(sha === LEAFLET_SHA256, 'vendor/leaflet-1.9.4.js is the published 1.9.4 file');
  const D = JSON.parse(fs.readFileSync(path.join(ROOT, 'data.json'), 'utf8')), G = JSON.parse(fs.readFileSync(path.join(ROOT, 'dcca.json'), 'utf8'));
  const nCh = D.churches.length, nPts = D.churches.filter(r => r.la).length, nAreas = G.features.length;

  const server = await serve(), base = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch();
  const screens = [['phone', {viewport: {width: 412, height: 823}, isMobile: true, hasTouch: true, userAgent: devices['Moto G4'].userAgent}], ['desktop', {viewport: {width: 1350, height: 940}}]];

  for (const [name, opt] of screens) {
    console.log(`${name}: home view`);
    let {ctx, page, errs} = await open(browser, base, opt);
    const m = await onMap(page);
    const s = await page.evaluate(() => ({count: document.getElementById('count').textContent, list: document.querySelectorAll('#list > *').length,
      boot: document.documentElement.classList.contains('hkboot'), side: getComputedStyle(document.getElementById('side')).visibility, cls: window.__cls,
      tabs: document.querySelectorAll('.stabs [role=tab]').length}));
    check(errs.length === 0, 'no JavaScript errors' + (errs.length ? ': ' + errs[0] : ''));
    check(m.areas === nAreas, `every area is drawn and coloured (${m.areas} of ${nAreas})`);
    check(s.count.replace(/,/g, '').includes(String(nCh)) && s.list > 0, `the list shows all ${nCh} churches ("${s.count.trim()}")`);
    check(!s.boot && s.side === 'visible' && s.tabs === 3, 'the side panel is built and visible');
    check(s.cls <= CLS_BUDGET, `layout shift ${s.cls.toFixed(3)} within ${CLS_BUDGET}`);
    await page.click('#dotsnow'); await page.waitForTimeout(800);
    const m2 = await onMap(page);
    check(m2.points === nPts, `"Show them now" draws one point for each church with a location (${m2.points} of ${nPts})`);

    console.log(`${name}: controls`);
    const tab = async id => { await page.click(id); return page.$eval(id, e => e.getAttribute('aria-selected')); };
    check(await tab('#tab-ar') === 'true' && await tab('#tab-ly') === 'true' && await tab('#tab-ch') === 'true', 'Churches / Areas / Layers tabs switch the panel');
    await page.click('#uxcmp'); await page.waitForTimeout(400);
    const tv = await page.$eval('#shell', e => e.dataset.view);
    await page.click('.views button[data-v="map"]'); await page.waitForTimeout(400);
    check(tv === 'table' && await page.$eval('#shell', e => e.dataset.view) === 'map', 'Compare opens the table and the map comes back');
    const onScreen = sel => page.evaluate(sel => { const e = document.querySelector(sel); if (!e || getComputedStyle(e).display === 'none') return false; const r = e.getBoundingClientRect(); return r.height > 0 && r.top < innerHeight && r.bottom > 0; }, sel);
    const shown = {};
    for (const [v, sel] of [['research', '#v-research'], ['method', '#v-method, #v-denom']]) {
      await page.click(`.views button[data-v="${v}"]`); await page.waitForTimeout(400); await page.evaluate(() => scrollTo(0, 0));
      shown[v] = await onScreen(sel) && !(await onScreen('#side')) && !(await onScreen('#lmap')); }
    await page.click('#uxcmp'); await page.waitForTimeout(400); await page.evaluate(() => scrollTo(0, 0));
    shown.table = await onScreen('#v-table') && !(await onScreen('#side')) && !(await onScreen('#lmap'));
    await page.click('.views button[data-v="map"]'); await page.waitForTimeout(400);
    check(shown.table && shown.research && shown.method && await onScreen('#lmap'), `Compare, Findings and Method each replace the map and list on screen (${JSON.stringify(shown)})`);

    await page.click('#aboutbtn'); await page.waitForTimeout(300);
    check(await page.evaluate(() => { const a = document.getElementById('aboutsheet'); return !!a && !a.hidden; }), 'the About sheet opens');
    await page.keyboard.press('Escape');
    await page.fill('#q', 'baptist'); await page.waitForTimeout(700);
    const found = parseInt((await page.$eval('#count', e => e.textContent)).replace(/,/g, ''), 10);
    check(found > 0 && found < nCh, `search narrows the list (${found} for "baptist")`);
    await page.click('#list > *'); await page.waitForTimeout(700);
    check(await page.evaluate(() => !document.getElementById('card').hidden), 'a church card opens from the list');
    await page.click('#sharev'); await page.waitForTimeout(300);
    const hash = await page.evaluate(() => location.hash);
    check(/^#v-/.test(hash), 'Copy link saves the view in the address');
    check(errs.length === 0, 'no JavaScript errors after using the controls' + (errs.length ? ': ' + errs[0] : ''));
    await ctx.close();

    console.log(`${name}: saved-view link`);
    ({ctx, page, errs} = await open(browser, base, opt, hash));
    check(errs.length === 0, 'no JavaScript errors' + (errs.length ? ': ' + errs[0] : ''));
    check(await page.evaluate(() => !document.getElementById('card').hidden && document.getElementById('q').value === 'baptist'), 'the link reopens the same search and church card');
    const cls = await page.evaluate(() => window.__cls);
    check(cls <= CLS_BUDGET, `layout shift ${cls.toFixed(3)} within ${CLS_BUDGET}`);
    await ctx.close();
  }
  await browser.close(); server.close();
  if (fails.length) { console.log(`\n${fails.length} check(s) failed:`); fails.forEach(f => console.log(' - ' + f)); process.exit(1); }
  console.log('\nAll page checks passed.');
})().catch(e => { console.error(e); process.exit(1); });
