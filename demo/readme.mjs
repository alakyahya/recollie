// Makes the moving pictures of both READMEs in assets/readme: the banner, and the interface with the invented data of the example.
//   pnpm build && python demo/make.py && node demo/readme.mjs [banner memory search history memory.tr search.tr history.tr]
// Needs Node 22, Chrome (or CHROME=<path>) and ffmpeg. Nothing of this computer is shown.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..'), out = join(root, 'assets', 'readme'), PORT = 8125;
const wanted = process.argv.slice(2), sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const chromes = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome'];
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = http.createServer((asked, answer) => {
  const path = join(root, decodeURI(asked.url.split('?')[0]));
  const file = existsSync(path) && statSync(path).isDirectory() ? join(path, 'index.html') : path;
  if (!existsSync(file)) return answer.writeHead(404).end();
  answer.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream' }).end(readFileSync(file));
}).listen(PORT, '127.0.0.1');

async function browser(width, height, port) {
  const home = mkdtempSync(join(tmpdir(), 'recollie-readme-'));
  const chrome = spawn(chromes.find((path) => path && existsSync(path)), ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${home}`, '--hide-scrollbars', '--no-first-run', '--lang=en-US', 'about:blank'], { stdio: 'ignore' });
  let page;
  for (let i = 0; i < 60 && !page; i++) {
    await sleep(200);
    try { page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((tab) => tab.type === 'page'); } catch { /* not there yet */ }
  }
  const socket = new WebSocket(page.webSocketDebuggerUrl), waiting = new Map();
  await new Promise((done) => (socket.onopen = done));
  let id = 0;
  socket.onmessage = ({ data }) => { const said = JSON.parse(data), one = waiting.get(said.id); waiting.delete(said.id); if (one) said.error ? one[1](new Error(said.error.message)) : one[0](said.result); };
  const send = (method, params = {}) => new Promise((...one) => { waiting.set(++id, one); socket.send(JSON.stringify({ id, method, params })); });
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }, { name: 'prefers-reduced-motion', value: 'no-preference' }] });
  const run = async (expression) => {
    const said = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (said.exceptionDetails) throw new Error(said.exceptionDetails.exception?.description || said.exceptionDetails.text);
    return said.result.value;
  };
  return { send, run, picture: async () => Buffer.from((await send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true })).data, 'base64'),
    close: async () => { const gone = new Promise((done) => chrome.once('exit', done)); await send('Browser.close').catch(() => {}); await Promise.race([gone, sleep(5000)]);
      try { rmSync(home, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }); } catch { /* a part of Chrome still holds it; it is a temporary folder */ } } };
}

/** Pictures with their seconds become one GIF; a picture that stays the same costs nothing. */
function gif(name, pictures, colors = 128) {
  const folder = mkdtempSync(join(tmpdir(), 'recollie-gif-'));
  const list = pictures.map(([picture, seconds], n) => { writeFileSync(join(folder, `${n}.png`), picture); return `file '${n}.png'\nduration ${seconds.toFixed(3)}`; });
  writeFileSync(join(folder, 'list.txt'), `${list.join('\n')}\nfile '${pictures.length - 1}.png'\n`);
  const made = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-i', join(folder, 'list.txt'), '-fps_mode', 'vfr', '-filter_complex',
    `split[a][b];[a]palettegen=max_colors=${colors}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, '-loop', '0', join(out, `${name}.gif`)], { stdio: 'inherit' });
  rmSync(folder, { recursive: true, force: true });
  if (made.status) throw new Error('ffmpeg did not make the picture');
  console.log(`${name}.gif: ${pictures.length} pictures, ${(statSync(join(out, `${name}.gif`)).size / 1e6).toFixed(2)} MB`);
}

async function banner(language, port) {
  const page = await browser(1280, 520, port), rate = 20, pictures = [];
  await page.send('Page.navigate', { url: `http://127.0.0.1:${PORT}/demo/banner.html?lang=${language}` });
  await sleep(800);
  await page.run('draw(0); document.fonts.ready.then(() => 0)');
  const count = (await page.run('LENGTH')) * rate;
  for (let n = 0; n < count; n++) { await page.run(`draw(${n / rate})`); pictures.push([await page.picture(), 1 / rate]); }
  await page.close();
  gif(language === 'en' ? 'banner' : `banner.${language}`, pictures, 64);
}

/** Films the interface while `story` uses it, with a pointer that can be seen. */
async function film(name, hash, port, story) {
  const place = name.endsWith('.tr') ? 'tr/' : '';
  const page = await browser(1280, 800, port);
  await page.send('Page.navigate', { url: `http://127.0.0.1:${PORT}/release/demo/${place}index.html${hash}` });
  await sleep(2500);
  await page.run(`(() => {
    document.querySelector('.example').remove();
    const style = document.createElement('style'); style.textContent = '#pointer{position:fixed;left:0;top:0;z-index:99999;pointer-events:none;transition:transform .55s cubic-bezier(.3,.1,.2,1)}#pointer svg{transition:transform .12s}#pointer.down svg{transform:scale(.8)}'; document.head.append(style);
    const pointer = document.createElement('div'); pointer.id = 'pointer'; pointer.style.transform = 'translate(700px,560px)';
    pointer.innerHTML = '<svg width="26" height="30" viewBox="0 0 26 30"><path d="M3 2l19 15-9 1.500 5 8.500-4.500 2.500-5-8.700L3 27z" fill="#10201a" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>'; document.body.append(pointer); })()`);
  const pictures = [];
  let filming = true, before = null;
  const camera = (async () => {
    while (filming) {
      const at = performance.now(), picture = await page.picture();
      if (before && before.picture.equals(picture)) { await sleep(40); continue; }
      if (before) pictures.push([before.picture, (at - before.at) / 1000]);
      before = { picture, at };
      await sleep(Math.max(0, 70 - (performance.now() - at)));
    }
    pictures.push([before.picture, Math.max(.1, (performance.now() - before.at) / 1000)]);
  })();
  const find = (what) => `(() => { const all = [...document.querySelectorAll('a, button, input, [role=button], [role=option], [role=gridcell]')].filter((el) => el.offsetParent); return ${what}; })()`;
  await story({
    wait: sleep, run: page.run,
    click: async (what) => {
      const place = await page.run(`(() => { const el = ${find(what)}; if (!el) return null; el.scrollIntoView({ block: 'nearest' }); const r = el.getBoundingClientRect(); return [r.x + Math.min(r.width / 2, 120), r.y + r.height / 2]; })()`);
      if (!place) throw new Error(`${name}: not found: ${what}`);
      await page.run(`pointer.style.transform = 'translate(${place[0]}px,${place[1]}px)'`);
      await page.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: place[0], y: place[1] });
      await sleep(650);
      await page.run(`pointer.className = 'down'`);
      for (const type of ['mousePressed', 'mouseReleased']) await page.send('Input.dispatchMouseEvent', { type, x: place[0], y: place[1], button: 'left', clickCount: 1 });
      await sleep(130);
      await page.run(`pointer.className = ''`);
    },
    type: async (text) => { for (const letter of text) { await page.send('Input.insertText', { text: letter }); await sleep(95); } },
  });
  filming = false;
  await camera;
  await page.close();
  gif(name, pictures);
}

// Days with a drawing in one month, whenever this runs: story.py has one 12, 10, 8, 6 and 4 days ago.
const drawn = [12, 10, 8, 6, 4].map((ago) => { const day = new Date(); day.setDate(day.getDate() - ago); return day; });
const inMonth = [drawn[0], drawn.at(-1)].map((one) => drawn.filter((day) => day.getMonth() === one.getMonth())).sort((a, b) => b.length - a.length)[0].slice(-3);
const days = inMonth.map((day) => String(day.getDate())), month = `${inMonth[0].getFullYear()}-${String(inMonth[0].getMonth() + 1).padStart(2, '0')}`;

/** The three films of the interface in one language. */
const interfaceFilms = (end, port, words) => ({
  [`memory${end}`]: () => film(`memory${end}`, '#/hafiza', port, async ({ click, wait }) => {
    await wait(900);
    await click(`all.find((el) => el.textContent.trim() === 'Codex')`); await wait(1500);
    await click(`all.find((el) => el.textContent.trim() === 'Claude')`); await wait(1200);
    await click(`all.find((el) => el.textContent.includes('${words.record}'))`); await wait(2600);
  }),
  [`search${end}`]: () => film(`search${end}`, '#/', port + 1, async ({ click, type, wait }) => {
    await wait(900);
    await click(`all.find((el) => el.textContent.trim().startsWith('${words.search}'))`); await wait(500);
    await type(words.word); await wait(2600);
  }),
  [`history${end}`]: () => film(`history${end}`, `#/takvim?ay=${month}`, port + 2, async ({ click, wait }) => {
    await wait(900);
    for (const day of days) { await click(`all.find((el) => el.textContent.trim() === '${day}')`); await wait(1100); }
    await click(`all.find((el) => el.textContent.trim() === '${words.open}')`); await wait(4000);
  }),
});

const films = {
  banner: async () => { await Promise.all([banner('en', 9341), banner('tr', 9342)]); },
  ...interfaceFilms('', 9343, { record: 'No letter is longer', search: 'Search everything', word: 'account', open: 'Open the day' }),
  ...interfaceFilms('.tr', 9346, { record: 'Hiçbir mektup telefonda', search: 'Her yerde ara', word: 'üye', open: 'Günü aç' }),
};
mkdirSync(out, { recursive: true });
const done = await Promise.allSettled(Object.entries(films).filter(([name]) => !wanted.length || wanted.includes(name)).map(([, make]) => make()));
server.close();
const wrong = done.filter((one) => one.status === 'rejected');
wrong.forEach((one) => console.error(one.reason));
process.exit(wrong.length ? 1 : 0);
