// Which answers the pages open with, asked of the interface itself (src/lib/data.js). In: {pages, timezone}; out: a list of addresses.
import esbuild from 'esbuild';

let text = '';
for await (const part of process.stdin) text += part;
const { pages, timezone } = JSON.parse(text);
globalThis.LANGUAGE = { locale: 'en-GB', timezone, words: {} };
const made = await esbuild.build({ entryPoints: ['src/lib/data.js'], bundle: true, write: false, format: 'esm', jsx: 'automatic', platform: 'node' });
const { screen } = await import('data:text/javascript;base64,' + Buffer.from(made.outputFiles[0].text).toString('base64'));
const wanted = new Set();
for (const page of pages) {
  const url = new URL(page, 'http://example');
  for (const address of screen(decodeURI(url.pathname), url.searchParams)) wanted.add(address);
}
process.stdout.write(JSON.stringify([...wanted]));
