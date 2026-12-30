import { say } from '../../lib/lang.js';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useQuery, warm } from '../../lib/store.js';
import { at, calendarMonth, dayPath, historyDay } from '../../lib/data.js';
import { Link, useLocation, setParams, ahead } from '../../lib/router.js';
import { dayKey, fromDayKey, longDate, num, plain, time, weekday } from '../../lib/format.js';
import { ErrorNotice, IconButton, Skeleton } from '../../ui/index.jsx';
import { BUSY, MotionButton } from './DayArt.jsx';
import { SmallDrawing } from './Drawing.jsx';
import { Journal } from './Today.jsx';
import { useMotion } from '../../shell/prefs.js';

export const MONTHS = [say('January'), say('February'), say('March'), say('April'), say('May'), say('June'), say('July'), say('August'), say('September'), say('October'), say('November'), say('December')];
const SHORT = [say('Mon'), say('Tue'), say('Wed'), say('Thu'), say('Fri'), say('Sat'), say('Sun')];

function shiftMonth(month, delta) {
  const [y, m] = month.split('-').map(Number);
  const date = new Date(Date.UTC(y, m - 1 + delta, 1));
  return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}`;
}

const AT_ONCE = 5;

/** The month comes alive once when it opens: a few pictures at a time, newest first, each for one round of its film. */
function useWave(month, art) {
  const moving = useMotion();
  const order = Object.keys(art).filter((d) => art[d].mini).sort().reverse();
  const [state, setState] = useState({ month, over: new Set() });
  const over = state.month === month ? state.over : new Set();
  const finish = useCallback((day) => setState((s) => ({ month, over: new Set(s.month === month ? s.over : []).add(day) })), [month]);
  const playing = moving ? order.filter((d) => !over.has(d)).slice(0, AT_ONCE) : [];
  return { playing: new Set(playing), finish };
}

/** The history: a month of pictures, and beside it what was talked about on one day. */
export function History() {
  const { search } = useLocation();
  const today = dayKey();
  const month = calendarMonth(search);
  const project = search.get('proje') || '';
  const { data, error, reload } = useQuery(at.month(month), { keepPrevious: false }); // another month's days never stand under this month's name
  const { data: projects } = useQuery(at.projects);
  const [y, m] = month.split('-').map(Number);
  const lead = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() + 6) % 7;
  const cells = useMemo(() => Array.from({ length: new Date(Date.UTC(y, m, 0)).getUTCDate() }, (_, i) => `${month}-${String(i + 1).padStart(2, '0')}`), [month, y, m]);
  const days = data?.days || {}, art = data?.art || {};
  const lived = (d) => Boolean(days[d]?.messages) && (!project || Boolean(days[d].projects[project]));
  const last = cells.filter((d) => d <= today && lived(d)).at(-1);
  const day = historyDay(search) || (month === today.slice(0, 7) ? (lived(today) || !last ? today : last) : last);
  const wave = useWave(month, art);
  const ready = Boolean(data);
  useEffect(() => { // the months on either side are there before somebody turns the page
    if (!ready) return undefined;
    const timer = setTimeout(() => warm([at.month(shiftMonth(month, -1)), ...(month < today.slice(0, 7) ? [at.month(shiftMonth(month, 1))] : [])]), 300);
    return () => clearTimeout(timer);
  }, [ready, month, today]);
  const turn = (delta) => setParams({ ay: shiftMonth(month, delta), gun: null });
  return (
    <div className="page history">
      <header className="history-head">
        <h1>{MONTHS[m - 1]} {y}</h1>
        <div className="history-tools">
          <IconButton icon={ChevronLeft} label={say('Previous month')} onClick={() => turn(-1)} />
          <IconButton icon={ChevronRight} label={say('Next month')} disabled={month >= today.slice(0, 7)} onClick={() => turn(1)} />
          <MotionButton shown={Object.values(art).some((a) => a.animated)} />
          <select className="select" aria-label={say('Only one project')} value={project} onChange={(e) => setParams({ proje: e.target.value })}>
            <option value="">{say('All projects')}</option>
            {(projects?.items || []).map((p) => <option key={p.id} value={p.title}>{p.title}</option>)}
          </select>
        </div>
      </header>
      <ErrorNotice error={error} onRetry={reload} />
      <div className="history-grid">
        <div>
          <div className="month" role="group" aria-label={`${MONTHS[m - 1]} ${y}`} aria-busy={!data}>
            {SHORT.map((name) => <span key={name} className="month-name" aria-hidden="true">{name}</span>)}
            {cells.map((d, i) => (
              <Day key={d} day={d} first={i === 0 ? lead + 1 : undefined} art={art[d]} lived={lived(d)} faint={Boolean(project) && !lived(d)} future={d > today} chosen={d === day} today={d === today}
                messages={days[d]?.messages} turn={wave.playing.has(d)} onTurnEnd={wave.finish} />
            ))}
          </div>
          <YearStrip year={y} month={month} today={today} />
          <Painter />
        </div>
        {day ? <DayTalks key={day} day={day} project={project} art={art[day]} /> : data && <p className="row-empty">{say('Nothing was recorded in this month.')}</p>}
      </div>
      <p className="known-more"><Link to="/arsiv" className="link">{say('All conversations')}</Link><Link to="/arsiv/dosyalar" className="link">{say('Files')}</Link><Link to="/arsiv/kisiler" className="link">{say('People')}</Link><Link to="/arsiv/arsivlenenler" className="link">{say('Archived things')}</Link></p>
    </div>
  );
}

function Day({ day, first, art, lived, faint, future, chosen, today, messages, turn, onTurnEnd }) {
  const [looking, setLooking] = useState(false);
  const moving = useMotion() && looking;
  const cell = useRef(null);
  useEffect(() => {
    if (!turn) return;
    const box = cell.current.getBoundingClientRect();
    if (box.bottom < 0 || box.top > innerHeight) onTurnEnd(day); // nobody would see it
  }, [turn, day, onTurnEnd]);
  const soon = ahead(() => [at.day(day)]);
  return (
    <button ref={cell} type="button" className="month-day" style={{ gridColumnStart: first }} disabled={future} aria-pressed={chosen} data-lived={lived} data-faint={faint} data-today={today} {...soon}
      onPointerEnter={() => { setLooking(true); soon.onPointerEnter(); }} onPointerLeave={() => { setLooking(false); soon.onPointerLeave(); }}
      onClick={() => setParams({ gun: day })} title={art?.title}
      aria-label={`${longDate(fromDayKey(day))}${art?.title ? `, ${art.title}` : ''}${messages ? say(', {messages} message[s]', { messages }) : say(', empty day')}`}>
      {art?.url && <SmallDrawing art={art} playing={moving || turn} round={!moving} onRound={() => onTurnEnd(day)} />}
      <b>{Number(day.slice(8))}</b>
    </button>
  );
}

/** Who draws, and where that is changed. */
function Painter() {
  const { data: status } = useQuery(at.drawing);
  if (!status) return null;
  const nobody = status.model === 'none';
  return (
    <p className="muted painter">
      {nobody ? say('Nobody draws the days.') : status.running && status.current ? say('{current} is being drawn.', { current: status.current }) : say('The pictures are drawn by {model}.', { model: status.model })}{' '}
      <Link to="/ayarlar" className="link">{nobody ? say('Choose somebody') : say('Change it')}</Link>
    </p>
  );
}

function DayTalks({ day, project, art }) {
  const { data, loading } = useQuery(at.day(day), { keepPrevious: false });
  const { data: learned } = useQuery(at.learned);
  const [all, setAll] = useState(false);
  const work = (data?.work?.projects || []).filter((p) => !project || p.project === project);
  const talks = work.flatMap((p) => p.items.map((w) => ({ ...w, project: p.project }))).sort((a, b) => (b.yours > 0) - (a.yours > 0) || String(b.first_at).localeCompare(String(a.first_at)));
  const more = work.reduce((n, p) => n + p.lines_total, 0) - talks.length;
  const shown = all ? talks : talks.slice(0, 8);
  return (
    <section className="section day-talks">
      <div className="section-head"><h2>{weekday(fromDayKey(day))}, {longDate(fromDayKey(day)).replace(/\s*\d{4}$/, '')}</h2><span className="spacer" /><Link to={dayPath(day)} className="link">{say('Open the day')}</Link></div>
      {art?.title ? <p className="day-art-line"><strong>{art.title}.</strong> {art.caption}</p> : art && BUSY[art.status] ? <p className="muted">{BUSY[art.status]}</p> : null}
      {loading ? <Skeleton rows={4} /> : (
        <div className="rows">
          {shown.map((w) => (
            <Link key={w.source.hash} to={`/arsiv/konusma/${w.source.hash}?tur=${w.source.turn_idx}`} className="talk">
              <time className="tnum">{time(w.first_at)}</time>
              <span>
                <strong>{plain(w.title)}</strong>
                <small>{[w.project || say('No project'), w.agent, w.sessions > 1 && say('{sessions} time[s]', { sessions: num(w.sessions) })].filter(Boolean).join(', ')}</small>
                {learned?.learned?.[w.source.hash] > 0 && <em>{say('Learned {n} thing[s]', { n: learned.learned[w.source.hash] })}</em>}
              </span>
            </Link>
          ))}
          {!talks.length && <p className="row-empty">{say('No conversation on this day.')}</p>}
        </div>
      )}
      {(talks.length > shown.length || more > 0) && (talks.length > shown.length
        ? <button type="button" className="text-button" onClick={() => setAll(true)}>{say('Show {n} more', { n: num(talks.length - shown.length) })}</button>
        : <Link to={dayPath(day)} className="link">{say('{n} more on the page of the day', { n: num(more) })}</Link>)}
      <Journal day={day} entries={data?.journal?.items || []} />
    </section>
  );
}

function YearStrip({ year, month, today }) {
  const { data } = useQuery(at.year(year));
  const months = data?.months || {};
  const max = Math.max(1, ...Object.values(months).map((v) => v.messages));
  return (
    <div className="year-strip" role="group" aria-label={say('The year {year}', { year })}>
      {MONTHS.map((name, i) => {
        const key = `${year}-${String(i + 1).padStart(2, '0')}`;
        const info = months[key] || { messages: 0 };
        const future = key > today.slice(0, 7);
        return (
          <button key={key} type="button" className="year-month" aria-pressed={key === month} disabled={future}
            title={say('{name}: {messages} message[s], {active_days} day[s] with work, {drawn} drawing[s]', { name, messages: num(info.messages), active_days: info.active_days || 0, drawn: info.drawn || 0 })} {...ahead(() => [at.month(key)])} onClick={() => setParams({ ay: key === today.slice(0, 7) ? null : key, gun: null })}>
            <i style={{ height: `${info.messages ? Math.max(8, (info.messages / max) * 100) : 0}%` }} />
            <span>{name.slice(0, 3)}</span>
          </button>
        );
      })}
    </div>
  );
}
