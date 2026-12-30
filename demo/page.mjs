// demo/page.js as the one script in the head of the page.
import esbuild from 'esbuild';

const made = await esbuild.build({ entryPoints: ['demo/page.js'], bundle: true, write: false, format: 'iife', minify: true, target: ['chrome111', 'firefox115', 'safari16.4'], legalComments: 'none' });
process.stdout.write(made.outputFiles[0].text);
