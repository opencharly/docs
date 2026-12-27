#!/usr/bin/env node
// Renders assets/brand/3d/poses/<name>.png from charly.glb: one still of each animation, flat, on a
// transparent ground, with the cream edge that keeps the outline visible on a dark page.
//
//   npm i --no-save three@0.170.0 playwright-core@1 && CHROME=/usr/bin/google-chrome node scripts/render-charly-poses.mjs
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import sharp from 'sharp';

const root = new URL('..', import.meta.url).pathname;
const out = `${root}assets/brand/3d/poses/`;
const page = `<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script><script type="module">
import * as T from 'three';
import { GLTFLoader } from '/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
const N = 1700, r = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); r.setSize(N, N); r.setClearColor(0, 0);
const g = await new GLTFLoader().loadAsync('/assets/brand/3d/charly.glb'), scene = new T.Scene(), mix = new T.AnimationMixer(g.scene), faces = []; scene.add(g.scene);
g.scene.traverse((o) => { o.frustumCulled = false; if (o.morphTargetDictionary) faces.push(o); });
window.names = g.animations.map((a) => a.name).filter((n) => n !== 'rest');
window.still = (name, t, turn) => {
  const clip = T.AnimationClip.findByName(g.animations, name); mix.stopAllAction(); mix.clipAction(clip).play(); mix.setTime(t * clip.duration);
  if (name !== 'meditate') for (const o of faces) for (const k of ['BlinkR', 'BlinkL']) o.morphTargetInfluences[o.morphTargetDictionary[k]] = 0;
  const wide = ['present', 'telescope'].includes(name), x = wide ? 0.45 : 0, a = turn * Math.PI / 180, cam = new T.PerspectiveCamera(wide ? 11.5 : 11, 1, 1, 90);
  cam.position.set(x + Math.sin(a) * 19, 2, Math.cos(a) * 19); cam.lookAt(x, 1.3, 0); r.render(scene, cam);
  const pad = 30, c = document.createElement('canvas'), e = document.createElement('canvas'); c.width = c.height = e.width = e.height = N + 2 * pad;
  const cx = c.getContext('2d'), ex = e.getContext('2d'); for (let i = 0; i < 48; i++) ex.drawImage(r.domElement, pad + 17 * Math.cos(i * Math.PI / 24), pad + 17 * Math.sin(i * Math.PI / 24));
  ex.globalCompositeOperation = 'source-in'; ex.fillStyle = '#FFF9F0'; ex.fillRect(0, 0, e.width, e.height); cx.drawImage(e, 0, 0); cx.drawImage(r.domElement, pad, pad);
  return c.toDataURL('image/png').split(',')[1];
};
window.ready = true;
</script>`;
const type = (f) => (f.endsWith('js') ? 'text/javascript' : 'application/octet-stream');
const server = createServer((q, a) => {
  if (q.url === '/') return a.writeHead(200, { 'content-type': 'text/html' }).end(page);
  if (!/^\/(node_modules\/three|assets\/brand\/3d)\/[\w./-]+$/.test(q.url) || q.url.includes('..')) return a.writeHead(404).end();
  a.writeHead(200, { 'content-type': type(q.url) }).end(readFileSync(root + q.url.slice(1)));
}).listen(0, '127.0.0.1');
await new Promise((done) => server.once('listening', done));
const browser = await chromium.launch({ executablePath: process.env.CHROME, args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const tab = await browser.newPage();
await tab.goto(`http://127.0.0.1:${server.address().port}/`);
await tab.waitForFunction('window.ready', null, { timeout: 60000 });
const moment = { idea: 0.45, jump: 0.5, check: 0.2, walk: 0.12, boxes: 0.12, point: 0.15, wave: 0.31, hover: 0.3, cheer: 0.2 };
const turn = { present: -6, telescope: -6, idea: 14, fly: -38 };
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
const names = await tab.evaluate('names');
for (const name of names) {
  const png = Buffer.from(await tab.evaluate(([n, t, a]) => still(n, t, a), [name, moment[name] ?? 0.35, turn[name] ?? -17]), 'base64');
  writeFileSync(`${out}${name}.png`, await sharp(png).trim().png({ palette: true, quality: 100, effort: 10 }).toBuffer());
}
await browser.close();
server.close();
console.log(`${names.length} poses`);
