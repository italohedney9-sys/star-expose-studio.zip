// Reel thumbnail (Instagram cover), from the story JSON's "thumb" (falls back to "cover").
// node cel/thumb.js cel/stories/<file>.json [out.jpg]   -> cel/work/<slug>/<slug>_cover.jpg (1080x1920, grid-safe 4:5 center)
// thumb: {kicker, name:"First|Last", lines:["HOOK LINE 1","HOOK LINE 2"], key:["WORD"], prop:"camera", tag:"VIA <b>TMZ</b> · DEC 8, 2026"}
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const story = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const T = { prop: story.scenes?.[0]?.prop, ...(story.cover || {}), ...(story.thumb || {}) };
  const out = process.argv[3] || path.join(__dirname, 'work', story.slug, `${story.slug}_cover.jpg`);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  // the line-art props are shared with the Reel template
  const tpl = fs.readFileSync(path.join(__dirname, 'lux3_template.html'), 'utf8');
  const m = tpl.match(/const P='[^\n]*\n(const PROPS=\{[\s\S]*?\n\};)/);
  const propsJs = tpl.match(/const P='[^\n]*/)[0] + '\n' + m[1];
  const html = fs.readFileSync(path.join(__dirname, 'thumb.html'), 'utf8').split('FONTDIR').join('file://' + path.join(__dirname, 'fonts'))
    .replace('<script>', `<script>${propsJs}\nwindow.PROPS=PROPS;</script><script>`);
  const tmp = path.join(path.dirname(out), '_thumb.html'); fs.writeFileSync(tmp, html);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + tmp);
  const r = await page.evaluate(T => window.renderThumb(T, window.PROPS), T);
  await page.waitForTimeout(150);
  await page.screenshot({ path: out, type: 'jpeg', quality: 93 });
  await browser.close(); fs.unlinkSync(tmp);
  if (r.bottom > 1600) console.warn('WARN: content reaches y=' + Math.round(r.bottom) + ' (grid crop ends at 1635)');
  console.log('thumb', out, JSON.stringify(r));
})();
