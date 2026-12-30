// Runs in the head of the page, before anything else is loaded: it puts on the theme and the icon this person chose and already asks for
// everything the opened address shows. scripts/build.mjs writes it into dist/index.html.
import { screen, together } from './lib/data.js';

const root = document.documentElement;
let prefs = {};
try {
  const old = localStorage.getItem('gabios.prefs');  // the name from before version 3
  if (old && !localStorage.getItem('recollie.prefs')) localStorage.setItem('recollie.prefs', old);
  for (const name of ['gabios.prefs', 'gabios.day', 'recollie.day']) localStorage.removeItem(name);
  prefs = JSON.parse(localStorage.getItem('recollie.prefs')) || {};
  if (prefs.theme && prefs.theme !== 'system') root.setAttribute('data-theme', prefs.theme);
  if (prefs.density) root.setAttribute('data-density', prefs.density);
  const icon = localStorage.getItem('recollie.icon');
  if (icon) document.querySelector('link[rel="icon"]').href = icon;
} catch { /* storage is switched off: the page starts with its usual look */ }

const addresses = screen(decodeURI(location.pathname), new URLSearchParams(location.search));
window.firstAnswers = { addresses, request: fetch(together(addresses)) };
