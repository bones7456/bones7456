// node render.mjs 输出.png 宽 高 dpr 图层svg...（叠放渲染；可用环境变量 CLIP=x,y,w,h 以 853 坐标裁剪）
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
const [out, w, h, dpr, ...svgs] = process.argv.slice(2);
const clip = process.env.CLIP?.split(',').map(Number);
const c = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + mkdtempSync(tmpdir() + '/chr-'), '--no-first-run', 'about:blank']);
setTimeout(() => { c.kill(); process.exit(1); }, 25000);
const ws = await new Promise(r => { let b = ''; c.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); });
const t = (await (await fetch(`http://127.0.0.1:${new URL(ws).port}/json`)).json()).find(x => x.type === 'page');
const s = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => s.onopen = r);
let id = 0; const q = {}; s.onmessage = e => { const m = JSON.parse(e.data); if (m.id) q[m.id](m.result ?? m); };
const send = (method, params = {}) => new Promise(r => { q[++id] = r; s.send(JSON.stringify({ id, method, params })); });
const k = clip ? w / clip[2] : w / 853, [ox, oy] = clip ?? [0, 0];
const html = '<body style="margin:0;overflow:hidden">' + svgs.map(f => `<img style="position:absolute;left:${-ox * k}px;top:${-oy * k}px;width:${853 * k}px;height:${479 * k}px" src="data:image/${f.endsWith('svg') ? 'svg+xml' : 'png'};base64,${readFileSync(f).toString('base64')}">`).join('');
await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: +dpr, mobile: false });
const { frameTree } = await send('Page.getFrameTree'); await send('Page.setDocumentContent', { frameId: frameTree.frame.id, html });
await send('Runtime.evaluate', { expression: 'Promise.all([...document.images].map(i=>i.decode()))', awaitPromise: true });
writeFileSync(out, Buffer.from((await send('Page.captureScreenshot')).data, 'base64')); c.kill(); process.exit(0);
