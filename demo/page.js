// Stands where src/first.js stands in an installed Recollie. There is no service behind the example: this answers from answers.json, stops the
// clock at the moment the answers were made, and keeps the address of a page behind a #, because the web server knows only one page.
import { screen, together } from '../src/lib/data.js';

const root = document.documentElement;
let prefs = {};
try {
  prefs = JSON.parse(localStorage.getItem('recollie.prefs')) || {};
  if (prefs.theme && prefs.theme !== 'system') root.setAttribute('data-theme', prefs.theme);
  const icon = localStorage.getItem('recollie.icon');
  if (icon) document.querySelector('link[rel="icon"]').href = icon;
} catch { /* storage is switched off */ }

window.EXAMPLE = true;
// Who reads Turkish gets the Turkish example, unless they chose the English one.
if (root.lang === 'en' && !new URLSearchParams(location.search).has('lang') && /^tr\b/i.test(navigator.language)) location.replace(`tr/${location.hash}`);
const fetched = window.fetch.bind(window);
// Everything that comes after this script waits for the clock, so it is asked for at once and in a way that waits, too.
const request = new XMLHttpRequest();
request.open('GET', 'answers.json', false);
request.send();
const { made, language, answers } = JSON.parse(request.responseText);
window.LANGUAGE = language;

const Real = Date, started = Real.now(), base = Real.parse(made);
window.Date = class Date extends Real {
  constructor(...given) { if (given.length) super(...given); else super(Date.now()); }
  static now() { return base + Real.now() - started; }
};

const lower = (text) => String(text || '').toLocaleLowerCase(language.code);
const records = answers['/api/v3/records?limit=1000'].items;
const talks = answers['/api/conversation-list?limit=200'].items;
const projects = answers['/api/v2/projects'].items;
const spoken = (hash) => answers[`/api/conversations/${hash}`]?.turns || [];

/** The part of a text around the first of these words. */
function around(text, words) {
  const at = Math.max(0, Math.min(...words.map((w) => lower(text).indexOf(w)).filter((i) => i >= 0)) - 60);
  return (at ? '…' : '') + text.slice(at, at + 190) + (text.length > at + 190 ? '…' : '');
}
function search(q) {
  const words = lower(q).split(/\s+/).filter(Boolean), items = [];
  const hit = (...texts) => words.every((w) => texts.some((t) => lower(t).includes(w)));
  for (const p of projects) if (hit(p.title, p.purpose, p.next_step)) items.push({ kind: 'project', score: hit(p.title) ? 9 : 4, id: p.id, title: p.title, preview: p.purpose });
  for (const r of records) if (hit(r.title, r.excerpt)) items.push({ kind: 'record', score: hit(r.title) ? 6 : 5, id: r.id, title: r.title, preview: r.excerpt, project: r.project, status: r.status, validity: r.validity, created: r.createdAt });
  for (const t of talks) {
    const found = spoken(t.hash).map((turn, i) => [turn.text, i]).filter(([text]) => hit(text));
    if (found.length || hit(t.title)) items.push({ kind: 'conversation', score: hit(t.title) ? 4.5 : 3, id: t.hash, conversation: t.hash, turn: found[0]?.[1] || 0, title: t.title, project: t.project, agent: t.agent, created: t.last_at,
      matches: found.length || 1, preview: found.length ? around(found[0][0], words) : spoken(t.hash)[0]?.text });
  }
  for (const t of answers['/api/v2/workspace'].tasks) if (hit(t.title)) items.push({ kind: 'task', score: 4, id: t.id, title: t.title, preview: '', project: projects.find((p) => p.id === t.project_id)?.title });
  return { items: items.sort((a, b) => b.score - a.score).slice(0, 24), query: q };
}
function list(from, query, keep) {
  const items = from.filter(keep), offset = Number(query.get('offset') || 0), limit = Number(query.get('limit') || 40);
  return { items: items.slice(offset, offset + limit), total: items.length, offset, limit };
}

/** What the service would have said, as far as the example knows it. */
function answer(address) {
  if (answers[address]) return answers[address];
  const { pathname: path, searchParams: query } = new URL(address, 'http://example');
  if (path === '/api/v2/search') return search(query.get('q') || '');
  if (path === '/api/v3/records') {
    const q = lower(query.get('q')), whole = answers['/api/v3/records?limit=1000'];
    const found = list(records, query, (r) => (!q || lower(r.title + ' ' + r.excerpt).includes(q)) && ['kind', 'project', 'status', 'agent'].every((key) => !query.get(key) || r[key] === query.get(key)) && !query.get('pinned') && query.get('lifecycle') !== 'archived');
    return { ...whole, ...found };
  }
  if (path === '/api/conversation-list') {
    const q = lower(query.get('query')), project = projects.find((p) => p.id === query.get('project'))?.title || query.get('project');
    const found = list(talks, query, (t) => (!query.get('agent') || t.agent === query.get('agent')) && (!project || t.project === project) && !query.get('like') && (!q || lower(t.title).includes(q) || spoken(t.hash).some((turn) => lower(turn.text).includes(q))));
    return { ...answers['/api/conversation-list?limit=200'], ...found };
  }
  // Another limit or another part of a list that is known: that list. Otherwise nothing.
  return ['/api/file-catalog', '/api/v3/triage', '/api/v3/sources'].includes(path) ? answers[Object.keys(answers).find((known) => known.startsWith(path + '?'))] : undefined;
}

const TURKISH = language.code === 'tr';
const NOTHING = TURKISH ? 'Bu bir örnek, o yüzden hiçbir şey kaydedilmez. Kendi Recollie’nde çalışır.' : 'This is an example, so nothing is saved. In your own Recollie this works.';
const MISSING = TURKISH ? 'Bu, örnekte yok.' : 'This does not stand in the example.';
const reply = (body, status = 200, more = {}) => new Response(typeof body === 'string' ? body : JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...more } });
let answered = 0;
window.fetch = async (address, options = {}) => {
  const where = String(address?.url || address);
  if (!where.startsWith('/api/')) return fetched(address, options);
  if ((options.method || 'GET') !== 'GET') {
    // The dog's own question can be answered here, until the page is opened again.
    const open = answers['/api/v3/contradictions'], one = where.startsWith('/api/v3/contradictions/') && open?.items.find((item) => where.endsWith(item.id));
    if (!one) return reply({ detail: NOTHING }, 403);
    answers['/api/v3/contradictions'] = { ...open, items: open.items.filter((item) => item !== one) };
    return reply(JSON.parse(options.body), 200, { 'X-Recollie-Moved': `relationships=${++answered}` });
  }
  if (!where.startsWith('/api/answers?')) { const data = answer(where); return data ? reply(data) : reply({ detail: MISSING }, 404); }
  const lines = new URL(where, 'http://example').searchParams.getAll('for').map((one) => {
    const name = one.split('#')[0], data = answer(name);
    return JSON.stringify(data ? { address: name, etag: `example-${answered}`, built: name === '/api/v3/contradictions' ? { relationships: answered } : {}, data } : { address: name, error: { detail: MISSING }, status: 404 });
  });
  return reply(lines.join('\n') + '\n');
};
window.EventSource = class extends EventTarget { close() { /* nothing changes in the example */ } };

const here = new URL(location.hash.slice(1) || '/', 'http://example');
const addresses = screen(decodeURI(here.pathname), here.searchParams);
window.firstAnswers = { addresses, request: window.fetch(together(addresses)) };
