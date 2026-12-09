// node cel/cel_render.js <slug> stills t1 t2 ...   |   node cel/cel_render.js <slug> part <k> <n>   |   node cel/cel_render.js <slug> full [workers]
const { chromium } = require('playwright');
const { spawn, spawnSync } = require('child_process');
const fs = require('fs'), path = require('path');
const [,, name, mode, ...rest] = process.argv;
const W = path.join(__dirname, 'work', name);
const cfg = JSON.parse(fs.readFileSync(`${W}/cfg.json`, 'utf8'));
const fps = +(process.env.FPS||60), N = Math.round(cfg.dur * fps);

async function open() {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  const html = fs.readFileSync(path.join(__dirname, process.env.TEMPLATE||'cel_template.html'), 'utf8')
    .split('FONTDIR').join('file://' + path.join(__dirname, 'fonts')).replace('ANTON_URL', 'file://' + path.join(__dirname, '..', 'Anton-Regular.ttf'))
    .replace('<script>\nconst C', `<script>window.CFG=${JSON.stringify(cfg)};</script><script>\nconst C`);
  fs.writeFileSync(`${W}/page.html`, html);
  await page.goto('file://' + `${W}/page.html`);
  await page.evaluate(async () => { for (const f of ['Slab','Fat','Mono','Blk','Anton','italic 900 40px "Bodoni Moda"','900 40px "Bodoni Moda"','700 40px "Bodoni Moda"','700 40px "Archivo Narrow"','500 40px "DM Mono"']) { try { await document.fonts.load(f.includes('px') ? f : `40px ${f}`); } catch(e){} } await document.fonts.ready; });
  await page.waitForTimeout(200);
  return { browser, page };
}

(async () => {
  if (mode === 'full') {
    const n = +(rest[0] || 2), parts = [];
    await Promise.all([...Array(n)].map((_, k) => new Promise((res, rej) => {
      const p = spawn('node', [__filename, name, 'part', String(k), String(n)], { stdio: 'inherit' });
      p.on('close', c => c === 0 ? res() : rej(new Error('part ' + k + ' failed')));
    })));
    const list = [...Array(n)].map((_, k) => `file '${W}/part${k}.mp4'`).join('\n');
    fs.writeFileSync(`${W}/parts.txt`, list);
    spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', `${W}/parts.txt`, '-c', 'copy', `${W}/video_only.mp4`], { stdio: 'inherit' });
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${W}/video_only.mp4`, '-i', `${W}/mix.wav`, '-map', '0:v', '-map', '1:a',
      '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', `${W}/tmp_${cfg.out}.mp4`], { stdio: 'inherit' });
    if (r.status === 0) fs.renameSync(`${W}/tmp_${cfg.out}.mp4`, `${W}/${cfg.out}.mp4`);
    const { browser, page } = await open();
    await page.evaluate(() => (window.renderCover ? window.renderCover() : render(2.4)));
    await page.screenshot({ path: `${W}/${cfg.out}_cover.jpg`, type: 'jpeg', quality: 92 });
    await browser.close();
    // the post thumbnail: cel/thumb.js (grid-safe ReelCover) replaces the plain cover when the story file is found
    const sj = path.join(__dirname, 'stories', `${name}.json`);
    if (fs.existsSync(sj)) spawnSync('node', [path.join(__dirname, 'thumb.js'), sj, `${W}/${cfg.out}_cover.jpg`], { stdio: 'inherit' });
    else console.warn('WARN: no cel/stories/' + name + '.json, run node cel/thumb.js <story.json> for the thumbnail');
    console.log('done', `${W}/${cfg.out}.mp4`);
    return;
  }
  const { browser, page } = await open();
  if (mode === 'stills') {
    for (const t of rest.map(Number)) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: `${W}/still_${t}.jpg`, type: 'jpeg', quality: 85 });
    }
  } else if (mode === 'part') {
    const k = +rest[0], n = +rest[1], a = Math.floor(N * k / n), b = Math.floor(N * (k + 1) / n);
    const tmp = `${W}/part${k}.tmp.mp4`;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(fps), tmp]);
    // warm up state at frame a-1 so scene caches are right
    for (let i = a; i < b; i++) {
      await page.evaluate(t => render(t), i / fps);
      const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (k === 0 && i % 150 === 0) console.log('frame', i, '/', b);
    }
    ff.stdin.end();
    const code = await new Promise(r => ff.on('close', r));
    if (code === 0) fs.renameSync(tmp, `${W}/part${k}.mp4`);
  }
  await browser.close();
})();
