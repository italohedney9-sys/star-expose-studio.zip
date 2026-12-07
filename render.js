const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const [,, name, mode, ...rest] = process.argv;
const W = path.join(__dirname, 'work', name);
(async () => {
  const cfg = JSON.parse(fs.readFileSync(`${W}/cfg.json`,'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  const html = fs.readFileSync(__dirname + '/template.html', 'utf8')
    .replace('<script>', `<script>window.CFG=${JSON.stringify(cfg)};</script><script>`)
    .replace('file:///usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf', 'file://' + path.join(__dirname, 'Anton-Regular.ttf'));
  fs.writeFileSync(`/tmp/${name}.html`, html);
  await page.goto(`file:///tmp/${name}.html`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  if (mode === 'stills') {
    for (const t of rest.map(Number)) {
      await page.evaluate(t => render(t), t);
      await page.screenshot({ path: `${W}/prev_${t}.jpg`, type: 'jpeg', quality: 85 });
    }
  } else {
    const fps = 30, n = Math.round(cfg.dur * fps);
    const out = `${W}/${cfg.out}.mp4`;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-i', `${W}/mix.wav`, '-shortest',
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
      '-c:a', 'aac', '-b:a', '128k', out]);
    ff.stderr.on('data', d => process.stderr.write(d));
    for (let i = 0; i < n; i++) {
      await page.evaluate(t => render(t), i / fps);
      const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
    // cover
    await page.evaluate(t => render(t), 2.2);
    await page.screenshot({ path: `${W}/${cfg.out}_cover.jpg`, type: 'jpeg', quality: 92 });
    console.log('done', out);
  }
  await browser.close();
})();
