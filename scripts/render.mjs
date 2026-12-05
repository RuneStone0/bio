import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from '/opt/data/code/RuneStone0/resume/node_modules/puppeteer/lib/esm/puppeteer/puppeteer.js';

const root = path.dirname(fileURLToPath(import.meta.url)) + '/..';
const out = path.join(root, 'public');
const font = (f) => fs.readFileSync(path.join(out, 'fonts', f)).toString('base64');

const serif = font('instrument-serif-normal-400.woff2');
const sans = font('inter-normal-400_600.woff2');
const mono = font('jetbrains-mono-normal-400_500.woff2');
const portrait = fs.readFileSync(path.join(out, 'img', 'portrait-480.jpg')).toString('base64');

const browser = await puppeteer.launch({
  executablePath: '/opt/hermes/tools/chromium-1254/chrome-linux64/chrome',
  args: ['--no-sandbox', '--font-render-hinting=none'],
});

const page = await browser.newPage();
await page.setViewport({ width: 1200, height: 630, deviceScaleFactor: 1 });

const og = `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: "IS"; src: url(data:font/woff2;base64,${serif}) format("woff2"); }
@font-face { font-family: "IN"; font-weight: 400 600; src: url(data:font/woff2;base64,${sans}) format("woff2"); }
@font-face { font-family: "JM"; font-weight: 400 500; src: url(data:font/woff2;base64,${mono}) format("woff2"); }
* { box-sizing: border-box; margin: 0; }
body { width: 1200px; height: 630px; background: #0b0c0e; color: #ecebe7; position: relative;
  background-image: radial-gradient(700px 380px at 88% 0%, rgba(247,147,26,.16), transparent 62%);
  font-family: "IN"; padding: 64px 72px; display: flex; flex-direction: column; }
.portrait { position: absolute; right: 72px; top: 50%; transform: translateY(-50%);
  width: 244px; height: 305px; object-fit: cover; border: 1px solid rgba(236,235,231,.18); border-radius: 2px; }
.top { display: flex; justify-content: space-between; align-items: baseline;
  font-family: "JM"; font-size: 17px; letter-spacing: .12em; text-transform: uppercase; color: #8b8e96; }
.top b { color: #f7931a; font-weight: 500; }
h1 { font-family: "IS"; font-weight: 400; font-size: 118px; line-height: .92; letter-spacing: -.035em; margin-top: 84px; }
.role { margin-top: 26px; font-size: 27px; color: #b9babf; letter-spacing: -.01em; max-width: 640px; }
.role span { color: #ecebe7; }
.rule { margin-top: auto; height: 1px; background: rgba(236,235,231,.16); }
.stats { display: flex; gap: 56px; padding-top: 24px; font-family: "JM"; font-size: 17px; color: #8b8e96; letter-spacing: .02em; }
.stats b { color: #ecebe7; font-weight: 500; }
.dot { color: #f7931a; }
</style></head><body>
  <div class="top"><span>me.rtk-cv.dk</span><b>RK<span class="dot">.</span></b></div>
  <img class="portrait" alt="" src="data:image/jpeg;base64,${portrait}">
  <h1>Rune<br>Kristensen</h1>
  <p class="role"><span>Security leader</span> and builder. Director of Security Engineering at FloQast.</p>
  <div class="rule"></div>
  <div class="stats"><span><b>20+</b> years in security</span><span><b>3 → 10</b> security team</span><span><b>€18M</b> nSense exit</span><span><b>250</b> bounty reports</span></div>
</body></html>`;

await page.setContent(og, { waitUntil: 'load' });
await page.evaluate(() => document.fonts.ready);
await page.screenshot({ path: path.join(out, 'og.png') });
console.log('og.png written');

// Icons from the SVG mark
const svg = fs.readFileSync(path.join(out, 'favicon.svg'), 'utf8');
for (const size of [180, 192, 512]) {
  const p = await browser.newPage();
  await p.setViewport({ width: size, height: size, deviceScaleFactor: 1 });
  await p.setContent(`<body style="margin:0;background:transparent">${svg.replace('<svg ', `<svg width="${size}" height="${size}" `)}</body>`);
  const name = size === 180 ? 'apple-touch-icon.png' : `icon-${size}.png`;
  await p.screenshot({ path: path.join(out, name), omitBackground: true });
  await p.close();
  console.log(`${name} written`);
}
await browser.close();
