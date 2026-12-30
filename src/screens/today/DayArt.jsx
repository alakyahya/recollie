import { say } from '../../lib/lang.js';
import React, { useEffect, useRef, useState } from 'react';
import { RefreshCw, Brush, Pause, Play, AlertTriangle, Maximize2, ChevronLeft, ChevronRight, X, ArrowUpRight } from 'lucide-react';
import { useQuery, warm } from '../../lib/store.js';
import { post } from '../../lib/api.js';
import { at, dayPath } from '../../lib/data.js';
import { Link } from '../../lib/router.js';
import { dayKey, shiftDay, fromDayKey, longDate, monthYear, weekday } from '../../lib/format.js';
import { Button, IconButton, useToast } from '../../ui/index.jsx';
import { setPrefs, useMotion } from '../../shell/prefs.js';
import { LargeDrawing, artSrc } from './Drawing.jsx';

export const BUSY = { queued: say('Waiting'), planning: say('Being planned…'), drawing: say('Being drawn…') };
const MOOD = { calm: say('calm'), focused: say('focused'), hopeful: say('hopeful'), energetic: say('energetic'), reflective: say('thoughtful'), playful: say('playful'),
  tired: say('tired'), melancholic: say('wistful'), curious: say('curious'), determined: say('determined'), cozy: say('cosy'), quiet: say('quiet'), warm: say('warm'),
  contemplative: say('absent-minded'), rhythmic: say('rhythmic'), persistent: say('persistent'), industrious: say('busy'), steady: say('steady'), nostalgic: say('nostalgic'),
  scattered: say('scattered'), productive: say('productive'), busy: say('intense'), restless: say('restless'), serene: say('serene'), joyful: say('cheerful'), patient: say('patient') };
export const moodLabel = (mood) => (mood ? MOOD[String(mood).toLowerCase()] || mood : '');

export function MotionButton({ shown = true }) {
  const moving = useMotion();
  if (!shown) return null;
  return <IconButton icon={moving ? Pause : Play} label={moving ? say('Stop the motion') : say('Play the motion')} onClick={() => setPrefs({ motion: !moving })} />;
}

function useDrawAction(day) {
  const toast = useToast();
  return async () => {
    try {
      await post(`/api/day-art/${day}/generate`);
      toast(say('The drawing is in the queue; it can take a few minutes'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  };
}

/** A tear-off calendar page: the whole drawing, and beside it the date on the drawing's own colour. */
export function DayCover({ day, isToday, greeting, lede, nav }) {
  // While another day loads, the previous drawing stays on screen instead of an empty page.
  const { data, refreshing } = useQuery(at.art(day));
  const own = data?.art;
  // Today is drawn after midnight; until then the page keeps the last finished drawing up.
  const last = isToday && !own?.url ? data?.last : null;
  const art = own?.url ? own : last || own;
  const status = data?.status;
  const busy = own && BUSY[own.status];
  const draw = useDrawAction(day);
  const [viewer, setViewer] = useState(false);
  const moving = useMotion();
  const date = fromDayKey(day);
  const reachable = !status || status.available;
  return (
    <section className="cover">
      <div className="cover-art">
        {art?.url ? (
          <button type="button" className="cover-art-button" onClick={() => setViewer(true)} aria-label={say('Open the drawing in full screen')}>
            <LargeDrawing art={art} moving={moving && !viewer} />
          </button>
        ) : (
          <div className="cover-blank">
            <p>{!data || refreshing ? '' : busy || (!reachable ? say('The assistant that draws cannot be reached.') : isToday ? say('Today is drawn once the day is over.') : say('This day has not been drawn yet.'))}</p>
            {data && !refreshing && !busy && <Button icon={Brush} onClick={draw} disabled={!reachable}>{say('Draw it now')}</Button>}
          </div>
        )}
      </div>
      <div className="leaf">
        {nav}
        <h1 aria-label={`${longDate(date)}, ${weekday(date)}`}>
          <span className="leaf-number">{Number(day.slice(8))}</span>
          <span className="leaf-month">{monthYear(date)}</span>
          <span className="leaf-weekday">{weekday(date)}</span>
        </h1>
        <div className="leaf-note">
          {greeting && <strong>{greeting}</strong>}
          <p>{lede}</p>
        </div>
      </div>
      <div className="cover-story">
        <div>
          <h2>{art?.title || (busy ? say('Being drawn') : say('No drawing yet'))}</h2>
          <p className="cover-caption">{art?.caption || say('The assistant you chose builds a scene from the work, the decisions and the note of that day and draws it in motion.')}</p>
        </div>
        <div className="cover-actions">
          {last && <span className="cover-when long">{say('Drawing of {day}. {part}', { day: longDate(fromDayKey(last.day)), part: busy ? say('Today: {busy}', { busy }) : say('Today\'s comes when the day is over, after midnight.') })}</span>}
          {!last && busy && art?.url && <span className="cover-when"><span className="spinner" /> {busy}</span>}
          {!last && art?.mood && <span className="cover-when">{moodLabel(art.mood)}</span>}
          {own?.error && own.status !== 'ready' && <span className="day-art-error"><AlertTriangle size={14} /> {own.error}</span>}
          {last && !busy && <Button size="sm" icon={Brush} onClick={draw} disabled={!reachable}>{say('Draw today now')}</Button>}
          <MotionButton shown={art?.animated} />
          {own?.url && !busy && <IconButton icon={RefreshCw} label={say('Draw it again')} onClick={draw} />}
          {art?.url && <IconButton icon={Maximize2} label={say('Full screen')} onClick={() => setViewer(true)} />}
        </div>
      </div>
      {viewer && <ArtViewer day={art?.day || day} onClose={() => setViewer(false)} />}
    </section>
  );
}

/** Full-screen drawing with its whole story; arrow keys walk through the days. */
export function ArtViewer({ day: startDay, onClose }) {
  const ref = useRef(null);
  const [day, setDay] = useState(startDay);
  const today = dayKey();
  const moving = useMotion();
  const { data } = useQuery(at.art(day), { keepPrevious: false });
  useEffect(() => { warm([at.art(shiftDay(day, -1)), at.art(shiftDay(day, 1))]); }, [day]);
  const art = data?.art;
  const draw = useDrawAction(day);
  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);
  function onKey(event) {
    if (event.key === 'ArrowLeft') { event.preventDefault(); setDay((d) => shiftDay(d, -1)); }
    if (event.key === 'ArrowRight' && day < today) { event.preventDefault(); setDay((d) => shiftDay(d, 1)); }
  }
  return (
    <dialog ref={ref} className="viewer" aria-label={say('Drawing of the day')} onKeyDown={onKey}
      onCancel={(e) => { e.preventDefault(); onClose(); }}
      onMouseDown={(e) => { if (e.target === ref.current) onClose(); }}>
      <div className="viewer-stage">
        <IconButton icon={ChevronLeft} label={say('Previous day (←)')} className="viewer-nav prev" onClick={() => setDay((d) => shiftDay(d, -1))} />
        {art?.url ? <img src={artSrc(art, moving)} alt={art.caption || art.title} /> : (
          <div className="viewer-empty">
            <Brush aria-hidden="true" />
            <span>{art && BUSY[art.status] ? BUSY[art.status] : say('No drawing for this day.')}</span>
            {!(art && BUSY[art.status]) && <Button size="sm" onClick={draw}>{say('Draw it now')}</Button>}
          </div>
        )}
        <IconButton icon={ChevronRight} label={say('Next day (→)')} className="viewer-nav next" disabled={day >= today} onClick={() => setDay((d) => shiftDay(d, 1))} />
      </div>
      <aside className="viewer-side">
        <div className="viewer-head">
          <strong>{longDate(fromDayKey(day))}, {weekday(fromDayKey(day))}</strong>
          <IconButton icon={X} label={say('Close (Esc)')} onClick={onClose} />
        </div>
        <h2>{art?.title || '—'}</h2>
        <p className="viewer-caption">{art?.caption || ''}</p>
        <dl className="viewer-meta">
          {art?.mood && <><dt>{say('Mood')}</dt><dd>{moodLabel(art.mood)}</dd></>}
          {art?.palette?.length > 0 && <><dt>{say('Palette')}</dt><dd className="swatches big">{art.palette.map((c) => <i key={c} style={{ background: c }} title={c} />)}</dd></>}
          {art?.models && <><dt>{say('Drawn by')}</dt><dd className="mono">{art.models}</dd></>}
        </dl>
        <div className="viewer-actions">
          <Link to={dayPath(day)} className="btn" onClick={onClose}><ArrowUpRight size={15} />{' '}{say('Open the day')}</Link>
          {art?.url && <Button variant="quiet" icon={RefreshCw} onClick={draw}>{say('Draw it again')}</Button>}
          <MotionButton shown={art?.animated} />
        </div>
        <p className="muted viewer-hint">{say('The left and right arrow keys walk through the days.')}</p>
      </aside>
    </dialog>
  );
}
