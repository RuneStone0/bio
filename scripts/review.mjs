import puppeteer from '/opt/data/code/RuneStone0/resume/node_modules/puppeteer/lib/esm/puppeteer/puppeteer.js';

const base = process.argv[2] || 'https://me.rtk-cv.dk';
const browser = await puppeteer.launch({
  executablePath: '/opt/hermes/tools/chromium-1254/chrome-linux64/chrome',
  args: ['--no-sandbox'],
});

const page = await browser.newPage();
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 140)); });
page.on('response', (r) => { if (r.status() >= 400) errors.push(r.status() + ' ' + r.url()); });

const scheme = process.argv[3] === 'light' ? 'light' : 'dark';
await page.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
await page.setViewport({ width: 1440, height: 900 });
await page.goto(base + '/', { waitUntil: 'networkidle0' });
await page.evaluate(() => document.fonts.ready);

const contrast = await page.evaluate(() => {
  const parse = (s) => {
    const m = s.match(/[\d.]+/g).map(Number);
    return { r: m[0], g: m[1], b: m[2], a: m[3] === undefined ? 1 : m[3] };
  };
  const lum = ({ r, g, b }) => {
    const f = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return +( (x + 0.05) / (y + 0.05) ).toFixed(2); };
  const bodyBg = parse(getComputedStyle(document.body).backgroundColor);
  const bg = bodyBg.a === 1 ? bodyBg : parse(getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() === '' ? 'rgb(11,12,14)' : (() => {
    const d = document.createElement('div'); d.style.color = 'var(--bg)'; document.body.appendChild(d);
    const c = getComputedStyle(d).color; d.remove(); return c;
  })());
  const sel = ['.eyebrow', '.label', '.stats dt', '.stats dd', '.card-tag', '.card-link', '.stack', '.foot-inner', '.socials a', '.lede-sub', '.entry-role', '.fact-label', '.points li', '.book-sub', '.book-by', '.book-body p', '.book-take', '.book-take-label', '.oss-total', '.oss-desc', '.contrib-note', '.contrib-legend span', 'h1', 'h2'];
  return sel.map((s) => {
    const el = document.querySelector(s);
    if (!el) return { sel: s, missing: true };
    const cs = getComputedStyle(el);
    const fg = parse(cs.color);
    const size = parseFloat(cs.fontSize);
    const weight = parseInt(cs.fontWeight, 10);
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    return { sel: s, size, weight, fg: cs.color, bg: `rgb(${bg.r}, ${bg.g}, ${bg.b})`, ratio: ratio(fg, bg), need: large ? 3 : 4.5 };
  });
});

const anchor = await page.evaluate(async () => {
  const head = document.querySelector('.site-head').getBoundingClientRect().height;
  document.querySelector('a[href="#projects"]').click();
  await new Promise((r) => setTimeout(r, 700));
  const top = document.querySelector('#projects').getBoundingClientRect().top;
  return { headerHeight: Math.round(head), sectionTopAfterJump: Math.round(top), hiddenUnderHeader: top < head - 1 };
});

const zoomPage = await browser.newPage();
await zoomPage.setViewport({ width: 720, height: 900 });
await zoomPage.goto(base + '/', { waitUntil: 'networkidle0' });
const zoom = await zoomPage.evaluate(() => ({
  overflow: document.documentElement.scrollWidth - window.innerWidth,
  headerOverflow: document.querySelector('.head-inner').scrollWidth - document.querySelector('.head-inner').clientWidth,
  navVisible: getComputedStyle(document.querySelector('.site-head nav')).display !== 'none',
}));

const cache = await page.evaluate(async () => {
  const urls = ['/styles.css', '/site.webmanifest', '/og.png', '/llms.txt', '/health'];
  const out = {};
  for (const u of urls) {
    try {
      const r = await fetch(u, { cache: 'no-store' });
      out[u] = `${r.status} ${r.headers.get('content-type') || ''}|cache:${r.headers.get('cache-control') || 'none'}`;
    } catch (e) { out[u] = 'blocked-by-csp'; }
  }
  return out;
});

console.log(`SCHEME ${scheme}`);
for (const c of contrast) {
  if (c.missing) { console.log(`  MISSING ${c.sel}`); continue; }
  const flag = c.ratio < c.need ? 'FAIL' : 'ok  ';
  console.log(`  ${flag} ${c.sel} ${c.size}px ratio=${c.ratio} need=${c.need} fg=${c.fg}`);
}
console.log('ANCHOR', JSON.stringify(anchor));
console.log('ZOOM720', JSON.stringify(zoom));
console.log('CACHE', JSON.stringify(cache));
console.log('ERRORS', errors.length ? errors.join(' || ') : 'none');
await browser.close();