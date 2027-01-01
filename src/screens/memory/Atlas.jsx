import { LOCALE, say } from '../../lib/lang.js';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Ban, Maximize, Minus, Play, Plus, SlidersHorizontal, Square, Table2, Waypoints, X } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { cut } from './actions.js';
import { Link, useLocation } from '../../lib/router.js';
import { Pull, weave } from '../../lib/net.js';
import { RELATION_TYPES, agentKey, kindLabel, projectName, statusLabel } from '../../lib/labels.js';
import { num, shortDate } from '../../lib/format.js';
import { Button, Empty, ErrorNotice, IconButton, Segmented, Skeleton, useToast } from '../../ui/index.jsx';
import { closePanel, openPanel } from '../../shell/ui-state.js';
import { parsePanel } from '../../shell/nav.js';
import { useMotion } from '../../shell/prefs.js';

const KEY = 'recollie.atlas';
const USUAL = { colour: 'project', projects: true, drafts: true, alone: true, size: 1, thread: 1, distance: 1, push: 1 };
const GROWS = 14000; // ms the memory takes to grow before one's eyes
const LINES = { contradicts: '--risk', supersedes: '--stamp', supports: '--ok', same: '--stamp' };
/** What a thread says, in words. */
export const tieName = (type) => ({ same: say('Says the same'), related: say('Belongs to it'), concerns: say('Speaks about it'), guess: say('Sounds alike, not checked yet') }[type] || RELATION_TYPES[type]);
const fold = (text) => String(text).toLocaleLowerCase(LOCALE);

function kept() {
  try { return { ...USUAL, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch { return USUAL; }
}
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888';
const dark = () => getComputedStyle(document.documentElement).colorScheme === 'dark';
/** Every group its own hue, far from that of the one before it. The first is the green of Recollie. */
const hue = (i) => `oklch(${dark() ? 0.76 : 0.6} ${i % 2 ? 0.13 : 0.16} ${(156 + i * 137.5) % 360})`;

/** The records as a net: a project in the middle of its own, and threads between those that speak of the same thing. */
export function Atlas() {
  const { search } = useLocation();
  const { data, loading, error, reload } = useQuery(at.atlas);
  const { data: known } = useQuery(at.projects);
  const [wish, setWish] = useState(kept);
  const [tools, setTools] = useState(() => innerWidth > 900);
  const [table, setTable] = useState(false);
  const [sought, setSought] = useState('');
  const [project, setProject] = useState(null);
  const [growing, setGrowing] = useState(null); // the day it has reached
  const [hover, setHover] = useState(null);
  const moving = useMotion();
  const canvas = useRef(null), stage = useRef(null), places = useRef(new Map());
  const { projects, drafts, alone } = wish;
  const net = useMemo(() => weave(data || { nodes: [], links: [] }, { projects, drafts, alone }, places.current), [data, projects, drafts, alone]);
  const panel = parsePanel(search.get('panel'));
  const chosen = panel?.type === 'record' ? panel.id : project && `project ${project}`;

  const groups = useMemo(() => {
    if (wish.colour === 'project') return null;
    const counts = new Map();
    for (const p of net.points) if (p.record) { const key = wish.colour === 'agent' ? p.record.agent || '' : p.record.kind; counts.set(key, (counts.get(key) || 0) + 1); }
    return [...counts].sort((a, b) => b[1] - a[1]).map(([key, count], i) => ({ key, count, i, label: wish.colour === 'agent' ? key || say('Unknown') : kindLabel(key) }));
  }, [net, wish.colour]);

  const change = (patch) => setWish((old) => {
    const next = { ...old, ...patch };
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* only for this visit */ }
    return next;
  });

  // What the drawing looks at while it runs; React does not have to redraw for it.
  const now = useRef({});
  Object.assign(now.current, { wish, groups, chosen, sought: fold(sought.trim()), moving });

  useEffect(() => {
    const board = canvas.current, room = stage.current;
    if (!board || !net.points.length) return undefined;
    const ctx = board.getContext('2d');
    const state = now.current;
    const view = state.view || (state.view = { x: 0, y: 0, k: 1, own: false });
    const wide = room.getBoundingClientRect();
    const pull = new Pull(net, { push: state.wish.push, distance: state.wish.distance, middle: Math.min(1.7, Math.max(0.55, wide.width / wide.height)) });
    let width = 0, height = 0, frame = 0, aim = null, over = null, colours = {}, grown = 0;
    const fresh = net.points.filter((p) => !p.known).length;
    // It comes to rest before it is shown, all but the last bit, so nobody has to watch a knot untie itself.
    const ahead = fresh > net.points.length / 3 ? (net.points.length > 600 ? 130 : 240) : 0;
    for (let i = 0; i < ahead; i += 1) pull.step();
    if (!state.moving) for (let i = 0; i < 160 && !pull.resting; i += 1) pull.step();
    pull.heat = state.moving ? (ahead ? 0.12 : 0.3) : 0;

    function paint() {
      colours = Object.fromEntries(['--canvas', '--ink', '--ink-2', '--ink-3', '--stamp', '--risk', '--ok'].map((name) => [name, css(name)]));
      const group = new Map((state.groups || []).map((g) => [g.key, state.wish.colour === 'agent' ? css(`--a-${agentKey(g.key)}`) : hue(g.i)]));
      for (const p of net.points) p.colour = !state.groups ? hue(p.order) : p.home ? colours['--ink-2'] : group.get(state.wish.colour === 'agent' ? p.record.agent || '' : p.record.kind);
    }
    const there = () => (pull.until === Infinity ? net.points : net.points.filter((p) => p.born < pull.until));

    /** Everything in view, with room for the tools. */
    function whole() {
      const points = there();
      if (!points.length) return null;
      const wide = width > 900 && state.tools ? width - 290 : width;
      let left, right, top, bottom, k = 1;
      for (let i = 0; i < 3; i += 1) { // a name keeps its size whatever the distance, so how much room it takes in the net depends on k
        left = Infinity; right = -Infinity; top = Infinity; bottom = -Infinity;
        for (const p of points) {
          const half = Math.max(p.r, p.home && width > 700 ? (Math.min(p.label.length, 40) * 4.9) / k : 0);
          left = Math.min(left, p.x - half); right = Math.max(right, p.x + half); top = Math.min(top, p.y - p.r); bottom = Math.max(bottom, p.y + p.r + (p.home ? 26 / k : 0));
        }
        k = Math.min(1.7, (wide - 36) / (right - left), (height - 120) / (bottom - top));
      }
      return { x: wide / 2 - ((left + right) / 2) * k, y: height / 2 + 24 - ((top + bottom) / 2) * k, k };
    }
    function glide(to) { aim = to; if (!state.moving) { Object.assign(view, to); aim = null; } wake(); }
    function find(point, k = Math.max(view.k, 1.5)) { view.own = true; glide({ x: width / 2 - point.x * k, y: height / 2 - point.y * k, k }); }

    function focus() {
      const points = there();
      const held = over || points.find((p) => p.id === state.chosen);
      if (held) return { main: held, lit: new Set([held, ...held.near]) };
      if (state.sought) return { main: null, lit: new Set(points.filter((p) => fold(p.label).includes(state.sought) || fold(p.project).includes(state.sought))) };
      return null;
    }

    function draw() {
      const { k } = view;
      const { size, thread } = state.wish;
      const look = focus();
      const points = there();
      const slow = state.moving ? 0.18 : 1;
      let busy = false;
      for (const p of points) {
        const near = look?.main === p || (look?.main && look.lit.has(p));
        const lit = !look || look.lit.has(p) ? 1 : 0.1;
        // A name comes when there is room for it: projects at once, records when one is close.
        const name = look ? (look.lit.has(p) ? (near && look.lit.size > 45 && !p.home && look.main !== p ? Math.min(1, Math.max(0, (k - 0.9) * 2)) : 1) : p.home ? 0.12 : 0) : p.home ? 1 : Math.min(1, Math.max(0, (k * (p.r / 7) - 1.55) * 2));
        p.lit += (lit - p.lit) * slow; p.name += (name - p.name) * slow;
        p.grow = Math.min(1, (p.grow ?? (pull.until === Infinity ? 1 : 0)) + (state.moving ? 0.08 : 1));
        if (Math.abs(lit - p.lit) > 0.01 || Math.abs(name - p.name) > 0.01 || p.grow < 1) busy = true;
      }
      ctx.clearRect(0, 0, width, height);
      ctx.save();
      ctx.translate(view.x, view.y);
      ctx.scale(k, k);
      for (const t of net.threads) {
        if (t.a.born >= pull.until || t.b.born >= pull.until) continue;
        const mine = look?.main && (t.a === look.main || t.b === look.main);
        const own = LINES[t.type];
        ctx.globalAlpha = mine ? 0.95 : Math.min(t.a.lit, t.b.lit) * (own ? 0.9 : t.type === 'home' ? 0.22 : t.type === 'guess' ? 0.3 : 0.55);
        ctx.setLineDash(t.type === 'guess' ? [3, 4] : []);
        ctx.strokeStyle = own ? colours[own] : mine ? look.main.colour : colours['--ink-3'];
        ctx.lineWidth = ((mine ? 1.7 : own ? 1.8 : 1) * thread) / Math.max(0.6, Math.sqrt(k));
        ctx.beginPath(); ctx.moveTo(t.a.x, t.a.y); ctx.lineTo(t.b.x, t.b.y); ctx.stroke();
      }
      ctx.setLineDash([]);
      for (const p of points) {
        const r = p.r * size * p.grow;
        ctx.globalAlpha = p.lit;
        ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
        if (p.record && p.record.status !== 'Geçerli') { // not approved yet: a hollow one
          ctx.fillStyle = colours['--canvas']; ctx.fill(); ctx.lineWidth = 1.6; ctx.strokeStyle = p.colour; ctx.stroke();
        } else { ctx.fillStyle = p.colour; ctx.fill(); }
        if (look?.main === p) {
          ctx.globalAlpha = 1; ctx.lineWidth = 2.2 / k; ctx.strokeStyle = colours['--ink'];
          ctx.beginPath(); ctx.arc(p.x, p.y, r + 3.5 / k, 0, Math.PI * 2); ctx.stroke();
        }
      }
      ctx.restore();
      // The names stand on the glass: they keep their size, and who would run into another one waits.
      const taken = points.filter((p) => p.home).map((p) => ({ of: p, l: (p.x - p.r * size) * k + view.x, r: (p.x + p.r * size) * k + view.x, t: (p.y - p.r * size) * k + view.y, b: (p.y + p.r * size) * k + view.y }));
      const named = points.filter((p) => p.name > 0.05).sort((a, b) => (look?.main === b) - (look?.main === a) || (b.home || 0) - (a.home || 0) || b.r - a.r);
      ctx.textAlign = 'center'; ctx.textBaseline = 'top'; ctx.lineJoin = 'round';
      for (const p of named) {
        const x = p.x * k + view.x, y = (p.y + p.r * size) * k + view.y + 5;
        if (x < -150 || x > width + 150 || y < -20 || y > height + 20) continue;
        const px = p.home ? Math.min(21, 12.5 + Math.sqrt(p.count) * 0.75) : 12.5;
        ctx.font = `${p.home ? 750 : look?.main === p ? 700 : 500} ${px}px "Schibsted Grotesk", system-ui, sans-serif`;
        const text = p.home ? projectName(p.label) : p.label.length > 46 && look?.main !== p ? `${p.label.slice(0, 44).trimEnd()}…` : p.label;
        const half = ctx.measureText(text).width / 2 + 3;
        const box = { l: x - half, r: x + half, t: y - 1, b: y + px + 3 };
        if (taken.some((o) => o.of !== p && box.l < o.r && box.r > o.l && box.t < o.b && box.b > o.t)) continue;
        taken.push(box);
        ctx.globalAlpha = p.name * (look && !look.lit.has(p) ? 0.9 : 1);
        ctx.lineWidth = 4; ctx.strokeStyle = colours['--canvas']; ctx.strokeText(text, x, y);
        ctx.fillStyle = p.home || look?.main === p ? colours['--ink'] : colours['--ink-2']; ctx.fillText(text, x, y);
      }
      ctx.globalAlpha = 1;
      return busy;
    }

    function turn(time) {
      frame = 0;
      let busy = false;
      if (grown) {
        const part = Math.min(1, (time - grown) / GROWS);
        const until = Math.max(1, Math.round(part * net.came.length));
        if (until !== pull.until) {
          for (const p of net.points) if (p.born >= (pull.until === Infinity ? 0 : pull.until) && p.born < until && !p.home) {
            const home = net.points.find((q) => q.home && q.project === p.project); // it is born where it belongs
            if (home) { p.x = home.x + ((p.born * 13) % 17) - 8; p.y = home.y + ((p.born * 7) % 17) - 8; }
          }
          pull.until = until; pull.stir(0.35);
          setGrowing(net.came[until - 1]?.record.createdAt || '');
        }
        if (part === 1) { grown = 0; pull.until = Infinity; setGrowing(null); }
        busy = true;
      }
      if (!pull.resting) { pull.step(); busy = true; }
      if (!view.own && !aim) { const to = whole(); if (to) { const ease = grown ? 0.06 : state.moving && view.seen ? 0.12 : 1; for (const key of ['x', 'y', 'k']) view[key] += (to[key] - view[key]) * ease; view.seen = true; if (Math.abs(to.k - view.k) > 0.001 || Math.abs(to.x - view.x) > 0.5) busy = true; } }
      if (aim) {
        for (const key of ['x', 'y', 'k']) view[key] += (aim[key] - view[key]) * 0.16;
        if (Math.abs(aim.x - view.x) + Math.abs(aim.y - view.y) < 0.6 && Math.abs(aim.k - view.k) < 0.002) { Object.assign(view, aim); aim = null; }
        busy = true;
      }
      if (draw()) busy = true;
      if (busy) wake();
    }
    const wake = () => { if (!frame) frame = requestAnimationFrame(turn); };

    function measure() {
      const box = room.getBoundingClientRect();
      const ratio = devicePixelRatio || 1;
      ({ width, height } = box);
      board.width = Math.round(width * ratio); board.height = Math.round(height * ratio);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      wake();
    }
    const sizes = new ResizeObserver(measure);
    sizes.observe(room);
    const theme = () => { paint(); wake(); };
    const scheme = matchMedia('(prefers-color-scheme: dark)');
    scheme.addEventListener('change', theme);
    const marks = new MutationObserver(theme);
    marks.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'style'] });
    document.fonts?.ready.then(wake);

    // ---- the hand ------------------------------------------------------------
    const spot = (event) => { const box = board.getBoundingClientRect(); return { x: event.clientX - box.left, y: event.clientY - box.top }; };
    const world = ({ x, y }) => ({ x: (x - view.x) / view.k, y: (y - view.y) / view.k });
    function pick(event) {
      const p = world(spot(event));
      let best = null, close = Infinity;
      for (const one of there()) {
        const far = Math.hypot(one.x - p.x, one.y - p.y) - one.r * state.wish.size;
        if (far < (event.pointerType === 'touch' ? 14 : 6) / view.k && far < close) { best = one; close = far; }
      }
      return best;
    }
    function zoom(where, factor) {
      const k = Math.min(5, Math.max(0.15, view.k * factor));
      view.x = where.x - ((where.x - view.x) * k) / view.k; view.y = where.y - ((where.y - view.y) * k) / view.k;
      view.k = k; view.own = true; aim = null;
      wake();
    }
    const fingers = new Map();
    let hold = null, apart = 0;
    const show = (point, event) => {
      over = point;
      board.style.cursor = point ? 'pointer' : 'grab';
      setHover(point && { id: point.id, home: point.home, label: point.label, record: point.record, count: point.count, near: [...point.near].filter((q) => q.record).length, ...spot(event) });
      wake();
    };
    const down = (event) => {
      fingers.set(event.pointerId, spot(event));
      board.setPointerCapture(event.pointerId);
      if (fingers.size === 2) { const [a, b] = [...fingers.values()]; apart = Math.hypot(a.x - b.x, a.y - b.y); if (hold?.point) hold.point.held = null; hold = null; pull.warm = 0; return; }
      hold = { point: pick(event), from: spot(event), x: view.x, y: view.y, moved: false };
    };
    const move = (event) => {
      const here = spot(event);
      if (fingers.has(event.pointerId)) fingers.set(event.pointerId, here);
      if (fingers.size === 2) {
        const [a, b] = [...fingers.values()];
        const wide = Math.hypot(a.x - b.x, a.y - b.y);
        if (apart) zoom({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, wide / apart);
        apart = wide;
        return;
      }
      if (!hold) { const point = pick(event); if (point !== over) show(point, event); return; }
      if (!hold.moved && Math.hypot(here.x - hold.from.x, here.y - hold.from.y) < 4) return;
      hold.moved = true;
      view.own = true; aim = null;
      if (hold.point) { // the rest of the net comes along
        if (over !== hold.point) over = hold.point;
        setHover(null);
        hold.point.held = world(here);
        pull.warm = 0.28; pull.stir(0.28);
      } else { view.x = hold.x + here.x - hold.from.x; view.y = hold.y + here.y - hold.from.y; }
      board.style.cursor = 'grabbing';
      wake();
    };
    const up = (event) => {
      fingers.delete(event.pointerId);
      const was = hold;
      hold = null; pull.warm = 0;
      if (was?.point) was.point.held = null;
      board.style.cursor = 'grab';
      if (event.type === 'pointercancel' || !was || was.moved) { if (event.pointerType === 'touch') over = null; wake(); return; }
      if (event.pointerType === 'touch') { over = null; setHover(null); }
      if (was.point?.record) { setProject(null); openPanel('record', was.point.id); }
      else if (was.point) { setProject(was.point.project); if (panelOpen()) closePanel(); }
      else { setProject(null); if (panelOpen()) closePanel(); }
      wake();
    };
    const panelOpen = () => Boolean(state.chosen && !state.chosen.startsWith('project '));
    const leave = () => { if (!hold) { over = null; setHover(null); wake(); } };
    const wheel = (event) => { event.preventDefault(); zoom(spot(event), Math.exp(-event.deltaY * (event.deltaMode ? 0.05 : 0.0016))); setHover(null); };
    const keys = (event) => {
      const step = { ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60] }[event.key];
      if (step) { view.x += step[0]; view.y += step[1]; view.own = true; aim = null; wake(); }
      else if (event.key === '+' || event.key === '-') zoom({ x: width / 2, y: height / 2 }, event.key === '+' ? 1.25 : 0.8);
      else if (event.key === '0') state.centre();
      else return;
      event.preventDefault();
    };
    const hears = { pointerdown: down, pointermove: move, pointerup: up, pointercancel: up, pointerleave: leave, keydown: keys };
    for (const [name, done] of Object.entries(hears)) board.addEventListener(name, done);
    board.addEventListener('wheel', wheel, { passive: false });

    Object.assign(state, {
      wake, paint, pull,
      centre: () => { view.own = false; aim = null; wake(); },
      closer: (factor) => zoom({ x: width / 2, y: height / 2 }, factor),
      find: (test) => { const point = there().find(test); if (point) find(point); return Boolean(point); },
      grow: () => { for (const p of net.points) p.grow = 0; pull.until = 0; view.own = false; grown = performance.now(); wake(); },
      whole: () => { grown = 0; pull.until = Infinity; for (const p of net.points) p.grow = 1; pull.stir(0.3); setGrowing(null); wake(); },
    });
    paint();
    measure();
    return () => {
      for (const p of net.points) places.current.set(p.id, { x: p.x, y: p.y });
      cancelAnimationFrame(frame);
      sizes.disconnect(); marks.disconnect(); scheme.removeEventListener('change', theme);
      for (const [name, done] of Object.entries(hears)) board.removeEventListener(name, done);
      board.removeEventListener('wheel', wheel);
    };
  }, [net, table]);

  useEffect(() => { now.current.paint?.(); now.current.wake?.(); }, [wish.colour, groups, wish.size, wish.thread, sought, chosen, moving]);
  useEffect(() => { now.current.tools = tools; now.current.wake?.(); }, [tools]);
  useEffect(() => { const { pull, wake } = now.current; if (pull) { Object.assign(pull.forces, { push: wish.push, distance: wish.distance }); pull.stir(0.5); wake(); } }, [wish.push, wish.distance]);
  const came = useRef(false);
  useEffect(() => { // from a record to its place in the net
    if (came.current || !net.points.length) return;
    came.current = true;
    if (panel?.type === 'record') now.current.find?.((p) => p.id === panel.id);
  }, [net]); // eslint-disable-line

  const records = net.points.filter((p) => p.record);
  const tied = net.threads.filter((t) => t.type !== 'home');
  const card = project && net.points.find((p) => p.id === `project ${project}`);
  const page = (known?.items || []).find((p) => p.title === project);

  if (error) return <div className="page"><ErrorNotice error={error} onRetry={reload} /></div>;
  if (loading) return <div className="page"><Skeleton rows={6} /></div>;
  if (!data?.nodes.length) return <div className="page"><Empty center icon={Waypoints} title={say('Nothing to connect yet')}>{say('As soon as your agents learn something, it appears here and ties itself to what belongs to it.')}</Empty></div>;
  return (
    <div className={`atlas ${table ? 'listed' : ''}`}>
      <header className="atlas-head">
        <h1>{say('Atlas')}</h1>
        <p>{say('{n} record[s]', { n: num(records.length) })}, {say('{n} connection[s]', { n: num(tied.length) })}</p>
      </header>
      {table ? <AsTable points={net.points} threads={tied} /> : (
        <div className="atlas-stage" ref={stage}>
          <canvas ref={canvas} tabIndex={0} role="img" aria-label={say('Net of {n} record[s] with {n2} connection[s]. The same stands in the table.', { n: num(records.length), n2: num(tied.length) })} />
          {hover && !hover.home && (
            <div className="atlas-tip" style={{ left: Math.min(hover.x + 16, (stage.current?.clientWidth || 900) - 290), top: hover.y + 16 }}>
              <b>{hover.label}</b><span>{[projectName(hover.record.project), kindLabel(hover.record.kind), hover.record.status !== 'Geçerli' && statusLabel(hover.record.status)].filter(Boolean).join(', ')}</span>
            </div>
          )}
          {growing !== null && growing && <p className="atlas-day" aria-hidden="true">{shortDate(growing)}</p>}
        </div>
      )}
      <div className="atlas-buttons">
        {!table && <>
          <IconButton icon={Plus} label={say('Closer')} onClick={() => now.current.closer(1.35)} />
          <IconButton icon={Minus} label={say('Further away')} onClick={() => now.current.closer(0.74)} />
          <IconButton icon={Maximize} label={say('Show everything')} onClick={() => now.current.centre()} />
          {moving && <IconButton icon={growing !== null ? Square : Play} label={growing !== null ? say('Stop') : say('Watch the memory grow')} onClick={() => (growing !== null ? now.current.whole() : now.current.grow())} />}
        </>}
        <IconButton icon={table ? Waypoints : Table2} label={table ? say('Show it as a net') : say('Show it as a table')} onClick={() => { setTable(!table); setHover(null); setGrowing(null); }} />
        {!table && <IconButton icon={SlidersHorizontal} label={say('Search and settings of the atlas')} aria-expanded={tools} onClick={() => setTools(!tools)} />}
      </div>
      {!table && card && (
        <section className="atlas-card" aria-label={projectName(project)}>
          <div><h2>{projectName(project)}</h2><IconButton icon={X} label={say('Close')} onClick={() => setProject(null)} /></div>
          <p>{say('{n} record[s]', { n: num(card.count) })}</p>
          <Neighbours net={net} project={project} onChoose={(name) => { setProject(name); now.current.find((p) => p.home && p.project === name); }} />
          {page && <Link to={`/projeler/${page.id}`} className="btn">{say('Open the project')}</Link>}
        </section>
      )}
      {!table && tools && !(panel && innerWidth < 1700) && (
        <aside className="atlas-tools" aria-label={say('Search and settings of the atlas')}>
          <input className="input" type="search" placeholder={say('Search in the atlas')} aria-label={say('Search in the atlas')} value={sought} onChange={(e) => setSought(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && sought.trim()) now.current.find((p) => fold(p.label).includes(fold(sought.trim()))); }} />
          <div><h2>{say('Colours')}</h2>
            <Segmented label={say('Colours')} value={wish.colour} onChange={(colour) => change({ colour })} items={[{ value: 'project', label: say('Project') }, { value: 'agent', label: say('Agent') }, { value: 'kind', label: say('Kind') }]} />
            {groups && <ul className="atlas-groups">{groups.slice(0, 9).map((g) => <li key={g.key}><i style={{ background: wish.colour === 'agent' ? `var(--a-${agentKey(g.key)})` : hue(g.i) }} /><span>{g.label}</span><small>{num(g.count)}</small></li>)}</ul>}
          </div>
          <div><h2>{say('Show')}</h2>
            {[['projects', say('Projects')], ['drafts', say('What is not approved')], ['alone', say('Records without a connection')]].map(([key, label]) => (
              <label key={key} className="check"><input type="checkbox" checked={wish[key]} onChange={() => change({ [key]: !wish[key] })} />{label}</label>
            ))}
          </div>
          <div><h2>{say('Form')}</h2>
            {[['size', say('Size of the points'), 0.5, 2.2], ['thread', say('Thickness of the threads'), 0.4, 3], ['distance', say('Length of the threads'), 0.5, 2.2], ['push', say('Room between them'), 0.3, 3]].map(([key, label, min, max]) => (
              <label key={key} className="atlas-slide"><span>{label}</span><input type="range" min={min} max={max} step="0.05" value={wish[key]} onChange={(e) => change({ [key]: Number(e.target.value) })} /></label>
            ))}
            {['size', 'thread', 'distance', 'push'].some((key) => wish[key] !== USUAL[key]) && <Button size="sm" variant="quiet" onClick={() => change({ size: 1, thread: 1, distance: 1, push: 1 })}>{say('As it was')}</Button>}
          </div>
          <p className="muted">{data.judged ? say('An AI read every pair and kept only what really belongs together. A strong green thread: the same rule stands in both places.') : say('These connections are guesses: the steward has not read them yet. It does so by itself in its next runs.')}</p>
        </aside>
      )}
    </div>
  );
}

/** What a record is connected with, why, and the button that takes a wrong connection out. */
export function Ties({ threads, id, onChoose }) {
  const toast = useToast();
  const mine = threads.filter((t) => t.type !== 'home' && (t.a.id === id || t.b.id === id)).map((t) => ({ ...t, other: t.a.id === id ? t.b : t.a }));
  const order = ['contradicts', 'supersedes', 'same', 'concerns', 'related', 'guess'];
  mine.sort((a, b) => order.indexOf(a.type) - order.indexOf(b.type));
  if (!mine.length) return <p className="muted">{say('Nothing else speaks of the same thing.')}</p>;
  return (
    <ul className="ties">{mine.map((t) => (
      <li key={t.other.id} data-type={t.type}>
        <button type="button" disabled={!t.other.record} onClick={() => onChoose(t.other)}>
          <small>{tieName(t.type)}{t.other.record && `, ${projectName(t.other.project)}`}</small>
          <strong>{t.other.record ? t.other.label : projectName(t.other.label)}</strong>
          {t.why && <span>{t.why}</span>}
        </button>
        {['same', 'related', 'concerns', 'guess'].includes(t.type) && <IconButton icon={Ban} label={say('This connection is wrong')} onClick={() => cut(t, toast)} />}
      </li>
    ))}</ul>
  );
}

/** The projects whose records speak of the same things as those of this one. */
function Neighbours({ net, project, onChoose }) {
  const counts = new Map();
  for (const { a, b, type } of net.threads) {
    if (type === 'home' || type === 'guess' || a.project === b.project || (a.project !== project && b.project !== project)) continue;
    const other = a.project === project ? b.project : a.project;
    counts.set(other, (counts.get(other) || 0) + 1);
  }
  const first = [...counts].sort((a, b) => b[1] - a[1]).slice(0, 5);
  if (!first.length) return null;
  return <div className="atlas-near"><h3>{say('Has most in common with')}</h3>{first.map(([name, count]) => <button key={name} type="button" onClick={() => onChoose(name)}><span>{projectName(name)}</span><small>{num(count)}</small></button>)}</div>;
}

function AsTable({ points, threads }) {
  const [all, setAll] = useState(false);
  const rows = all ? threads : threads.slice(0, 100);
  return (
    <div className="page">
      <div className="table-wrap"><table className="table">
        <thead><tr><th>{say('Record')}</th><th>{say('Relationship')}</th><th>{say('Record')}</th></tr></thead>
        <tbody>{rows.map((t, i) => (
          <tr key={i}>{[t.a, null, t.b].map((p, j) => (p ? <td key={j}>{p.record ? <><button type="button" className="text-button" onClick={() => openPanel('record', p.id)}>{p.label}</button><br /><small className="muted">{projectName(p.project)}</small></> : projectName(p.label)}</td> : <td key={j}>{tieName(t.type)}{t.why && <><br /><small className="muted">{t.why}</small></>}</td>))}</tr>
        ))}</tbody>
      </table></div>
      {threads.length > rows.length && <Button onClick={() => setAll(true)}>{say('Show {n} more', { n: num(threads.length - rows.length) })}</Button>}
      <div className="table-wrap"><table className="table">
        <thead><tr><th>{say('Project')}</th><th className="num">{say('Record')}</th></tr></thead>
        <tbody>{points.filter((p) => p.home).map((p) => <tr key={p.id}><td>{projectName(p.project)}</td><td className="num">{num(p.count)}</td></tr>)}</tbody>
      </table></div>
    </div>
  );
}
