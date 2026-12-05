import puppeteer from '/opt/data/code/RuneStone0/resume/node_modules/puppeteer/lib/esm/puppeteer/puppeteer.js';

const base = process.argv[2] || 'http://127.0.0.1:8099';
const outdir = process.argv[3] || '/opt/data/profiles/alfred/cache/scratch';

const browser = await puppeteer.launch({
  executablePath: '/opt/hermes/tools/chromium-1254/chrome-linux64/chrome',
  args: ['--no-sandbox', '--font-render-hint=none'],
});

async function shot(name, width, height, scheme, fullPage) {
  const p = await browser.newPage();
  await p.setViewport({ width, height, deviceScaleFactor: 1 });
  await p.emulateMediaFeatures([{ name: 'prefers-color-scheme', value: scheme }]);
  await p.goto(base + '/', { waitUntil: 'networkidle0' });
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: `${outdir}/${name}.png`, fullPage });
  await p.close();
  console.log(name, width + 'x' + height, scheme, fullPage ? 'full' : 'viewport');
}

await shot('site-desktop-dark', 1440, 900, 'dark', false);
await shot('site-desktop-dark-full', 1440, 900, 'dark', true);
await shot('site-mobile-dark', 390, 844, 'dark', true);
await shot('site-mobile-light', 390, 844, 'light', true);
await shot('site-desktop-light', 1440, 900, 'light', false);
await browser.close();
