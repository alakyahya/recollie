import { say } from '../lib/lang.js';
import React, { useEffect, useId, useRef, useState } from 'react';
import { Link } from '../lib/router.js';
import { ball, head, part } from '../lib/dog.js';
import { dog, edge } from './brand.js';
import { useMotion, usePrefs } from './prefs.js';

export function Dog({ form, className = '' }) {
  const mask = useId();
  return <svg className={`dog ${className}`} data-form={form} viewBox="10 8 180 188" aria-hidden="true" dangerouslySetInnerHTML={{ __html: dog(form, mask.replace(/[^a-z0-9]/gi, '')) }} />;
}

const swing = (at, times) => Math.sin(at * Math.PI * 2 * times) * (1 - at);
const jump = (at, high) => -Math.abs(Math.sin(at * Math.PI)) * high;
/** What it does when somebody touches it. at goes from 0 to 1; the answer says how the head stands and what the face does. */
const TRICKS = [
  { ms: 800, says: say('Woof!'), at: (t) => ({ y: jump(Math.min(1, t * 1.5), 26), turn: swing(t, 2) * 7, ears: -9 * (1 - t) }) },
  { ms: 1100, at: (t) => ({ turn: -11 * part(t, 0, .2) * (1 - part(t, .75, 1)), open: [1, t > .22 && t < .68 ? 0 : 1], ears: 3 }) }, // it winks
  { ms: 1300, at: (t) => ({ turn: swing(t, 6) * 24, ears: swing(t, 12) * 20, open: t < .7 ? 0 : 1 }) }, // as if it were wet
  { ms: 1500, at: (t) => ({ y: t < .35 ? 0 : jump(Math.min(1, (t - .35) * 3), 16), look: t < .35 ? [0, -4] : [0, 3], ears: t < .35 ? -6 : 3, tongue: false, // it catches the ball
    extra: `<g transform="translate(0 ${-190 * (1 - part(t, 0, .35) ** 2)})" opacity="${1 - part(t, .9, 1)}">${ball}</g>` }) },
  { ms: 1400, at: (t) => ({ turn: 17 * part(t, 0, .2) * (1 - part(t, .8, 1)), look: [3, -2], ears: -7 }), says: say('Hm?') },
  { ms: 1500, at: (t) => ({ open: t < .85 ? 0 : 1, turn: swing(t, 2) * 5, // it is happy
    extra: [[168, 60, 0], [22, 44, .18], [150, 20, .36]].map(([x, y, late]) => { const p = Math.max(0, Math.min(1, (t - late) / .6)); return p > 0 && p < 1 ? `<path fill="#ff7f7f" opacity="${1 - p}" transform="translate(${x} ${y - p * 50}) scale(${.7 + p * .6})" d="M0 10C-16-2-13-17-4-16-1-16 0-12 0-11 0-12 1-16 4-16 13-17 16-2 0 10Z"/>` : ''; }).join('') }) },
];
const WILD = { ms: 1200, says: say('Woof woof!'), at: (t) => ({ y: jump(t, 40), turn: part(t, .1, .9) * 360, ears: -12, open: 1 }) };

/** The dog of the logo, awake: it looks after the pointer, blinks, and answers when it is touched. The two flat forms have no face that could move, so they only jump and turn. */
function LiveDog({ form, trick }) {
  const moving = useMotion();
  const svg = useRef(null), body = useRef(null);
  const faced = form === 'classic' || form === 'outline';
  const now = useRef({ look: [0, 0], aim: [0, 0], blink: 0 });
  useEffect(() => {
    if (!moving) return undefined;
    const state = now.current;
    const mark = form === 'outline' ? edge.replace(' class="dog-edge"', '') : edge;
    let frame = 0, timer = 0;
    const draw = (time) => {
      frame = 0;
      let busy = false, pose = {};
      if (trick) {
        trick.from ??= time;
        const t = Math.min(1, (time - trick.from) / trick.ms);
        if (t < 1) { pose = trick.at(t); busy = true; }
      }
      for (const i of [0, 1]) { const step = state.aim[i] - state.look[i]; state.look[i] += step * 0.22; if (Math.abs(step) > 0.05) busy = true; }
      const shut = state.blink ? (time - state.blink) / 170 : 1;
      if (shut < 1) busy = true; else state.blink = 0;
      const { y = 0, turn = 0, extra = '', ...face } = pose;
      body.current.setAttribute('transform', `translate(0 ${y}) rotate(${turn} 100 110)`);
      if (faced) body.current.innerHTML = mark + head({ look: state.look, open: shut < 1 ? Math.abs(shut * 2 - 1) : 1, ...face }) + extra;
      if (busy) wake();
    };
    const wake = () => { if (!frame) frame = requestAnimationFrame(draw); };
    const follow = (event) => {
      const box = svg.current?.getBoundingClientRect();
      if (!box?.width) return;
      const x = event.clientX - box.left - box.width / 2, y = event.clientY - box.top - box.height / 2;
      const far = Math.hypot(x, y) || 1, some = Math.min(1, far / 120);
      state.aim = [(x / far) * 4 * some, (y / far) * 4.5 * some];
      wake();
    };
    const blink = () => { state.blink = performance.now(); wake(); timer = setTimeout(blink, 3500 + Math.random() * 5000); };
    if (faced) { timer = setTimeout(blink, 3000); window.addEventListener('pointermove', follow, { passive: true }); }
    wake();
    return () => { cancelAnimationFrame(frame); clearTimeout(timer); window.removeEventListener('pointermove', follow); };
  }, [form, faced, trick, moving]);
  const mask = useId();
  return <svg ref={svg} className="dog brand-dog" data-form={form} viewBox="10 8 180 188" aria-hidden="true"><g ref={body} dangerouslySetInnerHTML={{ __html: dog(form, mask.replace(/[^a-z0-9]/gi, '')) }} /></svg>;
}

function Name() {
  return (
    <svg className="brand-name" viewBox="0 0 448 118" aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeWidth="17" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 105V45M12 74C12 56 22 46 38 46M62 75H120A30 30 0 1 0 110 97M194 54A30 30 0 1 0 194 96" />
        <circle cx="244" cy="75" r="30" />
        <path d="M299 105V14M326 105V14M353 105V46M378 75H436A30 30 0 1 0 426 97" />
      </g>
      <circle cx="353" cy="16" r="12" fill="currentColor" />
    </svg>
  );
}

/** The dog the person chose, and the name. The letters are drawn, so they need no font; the ball is the dot of the i. A click leads to the
    start page, and the dog answers it, every time with something else. Who does not stop makes it wild. */
export function Brand({ to = '/' }) {
  const { dog: form } = usePrefs();
  const [trick, setTrick] = useState(null);
  const clicks = useRef([]), next = useRef(0);
  useEffect(() => {
    if (!trick) return undefined;
    const timer = setTimeout(() => setTrick((one) => (one === trick ? null : one)), trick.ms + 60);
    return () => clearTimeout(timer);
  }, [trick]);
  const touch = () => {
    const time = Date.now();
    clicks.current = [...clicks.current.filter((one) => time - one < 2200), time];
    const wild = clicks.current.length >= 5;
    if (wild) clicks.current = [];
    setTrick({ ...(wild ? WILD : TRICKS[next.current++ % TRICKS.length]) });
  };
  return (
    <Link to={to} className="wordmark" aria-label={say('Recollie start page')} onClick={touch}>
      <LiveDog form={form} trick={trick} />
      <Name />
      {trick?.says && <span className="dog-says" aria-hidden="true">{trick.says}</span>}
    </Link>
  );
}
