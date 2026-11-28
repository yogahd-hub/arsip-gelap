// Render sebagian frame (untuk dibagi ke banyak mesin GitHub Actions sekaligus).
// Jalankan dari folder library: node <ini> <film> <shard> <jumlahShard> <outDir> [--fps 24] [--size 1080x1920]
import fs from 'fs'; import path from 'path';
const LIB = process.env.LIB; if (!LIB) { console.error('set LIB'); process.exit(1); }
const { openDemo, closeServer, glLost, GL_LOST_HELP } = await import(path.join(LIB, 'core/render/page.mjs'));
const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(k); return i >= 0 ? a.splice(i, 2)[1] : d; };
const FPS = +opt('--fps', 24), [w, h] = opt('--size', '1080x1920').split('x').map(Number);
const [dir, si, sn, out] = a; const S = +si, N = +sn;
const dur = JSON.parse(fs.readFileSync(path.join(dir, 'events.json'))).dur, total = Math.ceil(dur * FPS);
const per = Math.ceil(total / N), f0 = S * per, f1 = Math.min(total, f0 + per);
fs.mkdirSync(out, { recursive: true });
const { browser, page } = await openDemo(dir, { w, h });
const T0 = Date.now();
for (let f = f0; f < f1; f++) {
  await page.evaluate(t => window.render(t), f / FPS);
  await page.screenshot({ path: path.join(out, `f_${String(f).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 95 });
  if ((f - f0) % 25 === 0) console.log(`shard ${S}: ${f - f0}/${f1 - f0}  ${Math.round((Date.now() - T0) / 1000)}s`);
  const lost = await glLost(page); if (lost) { console.error(`WebGL hilang di frame ${f}: ${GL_LOST_HELP}`); process.exit(1); }
}
console.log(`shard ${S} selesai: frame ${f0}–${f1 - 1} dari ${total}, ${Math.round((Date.now() - T0) / 1000)}s`);
await browser.close(); closeServer();
