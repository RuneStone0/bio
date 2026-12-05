import puppeteer from '/opt/data/code/RuneStone0/resume/node_modules/puppeteer/lib/esm/puppeteer/puppeteer.js';

const base = process.argv[2] || 'http://127.0.0.1:8098';
const browser = await puppeteer.launch({
  executablePath: '/opt/hermes/tools/chromium-1254/chrome-linux64/chrome',
  args: ['--no-sandbox'],
});

const results = {};

for (const [label, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844], ['small', 320, 700]]) {
  const page = await browser.newPage();
  const logs = [];
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(`${m.type()}: ${m.text()}`); });
  page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
  page.on('requestfailed', (r) => logs.push('requestfailed: ' + r.url() + ' ' + r.failure()?.errorText));
  await page.setViewport({ width, height });
  await page.goto(base + '/', { waitUntil: 'networkidle0' });
  await page.evaluate(() => document.fonts.ready);

  const info = await page.evaluate(() => {
    const overflow = document.documentElement.scrollWidth - window.innerWidth;
    const h1 = document.querySelector('h1');
    const fonts = {
      h1: getComputedStyle(h1).fontFamily,
      loaded: {
        instrument: document.fonts.check('400 100px "Instrument Serif"'),
        inter: document.fonts.check('400 16px "Inter"'),
        mono: document.fonts.check('400 12px "JetBrains Mono"'),
      },
    };
    const ld = document.querySelector('script[type="application/ld+json"]');
    let jsonld = 'missing';
    if (ld) { try { JSON.parse(ld.textContent); jsonld = 'valid'; } catch (e) { jsonld = 'invalid: ' + e.message; } }
    const imgs = [...document.images].map((i) => ({ src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0 }));
    const desc = document.querySelector('meta[name="description"]')?.content || '';
    const title = document.title;
    const internal = [...document.querySelectorAll('a[href^="/"]')].map((a) => a.getAttribute('href'));
    const tap = [...document.querySelectorAll('a')].map((a) => {
      const r = a.getBoundingClientRect();
      return { text: a.textContent.trim().slice(0, 30), h: Math.round(r.height), w: Math.round(r.width) };
    }).filter((t) => t.h < 24 && t.w > 0);
    return { overflow, fonts, jsonld, imgs, descLen: desc.length, titleLen: title.length, internal, smallTargets: tap, scrollWidth: document.documentElement.scrollWidth };
  });

  const links = {};
  for (const href of [...new Set(info.internal)]) {
    const res = await page.evaluate(async (u) => {
      const r = await fetch(u, { method: 'GET' });
      return r.status;
    }, href).catch((e) => 'ERR ' + e.message);
    links[href] = res;
  }

  results[label] = { logs, ...info, links };
  await page.close();
}

console.log(JSON.stringify(results, null, 2));
await browser.close();
