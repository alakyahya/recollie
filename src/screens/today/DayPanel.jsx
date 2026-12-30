import { moodName } from '../../lib/labels.js';
import { lower, say } from '../../lib/lang.js';
import React, { useState } from 'react';
import { ArrowUpRight, ChevronLeft, ChevronRight } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at, dayPath, panel } from '../../lib/data.js';
import { Link, setParams, ahead } from '../../lib/router.js';
import { fromDayKey, longDate, weekday, time, num, dayKey, shiftDay } from '../../lib/format.js';
import { Agent, IconButton, Skeleton } from '../../ui/index.jsx';
import { ArtViewer, BUSY, moodLabel } from './DayArt.jsx';
import { LargeDrawing } from './Drawing.jsx';
import { useMotion } from '../../shell/prefs.js';
import { opens } from '../../shell/ui-state.js';

/** The calendar's side panel: one day at a glance without leaving the month. */
export function DayPanel({ day }) {
  const today = dayKey();
  const { data: artData } = useQuery(at.art(day), { keepPrevious: false });
  const { data: summary, loading } = useQuery(at.day(day), { keepPrevious: false });
  const [viewer, setViewer] = useState(false);
  const moving = useMotion();
  const art = artData?.art;
  const busy = art && BUSY[art.status];
  const work = summary?.work?.projects || [];
  const decisions = summary?.decisions?.items || [];
  const journal = summary?.journal?.items?.[0];
  const go = (d) => ({ ...ahead(() => panel('day', d)), onClick: () => setParams({ panel: `day:${d}` }) });
  return (
    <div className="day-panel">
      <div className="day-panel-nav">
        <IconButton icon={ChevronLeft} label={say('Previous day')} {...go(shiftDay(day, -1))} />
        <div>
          <strong>{longDate(fromDayKey(day))}</strong>
          <span className="muted">{weekday(fromDayKey(day))}</span>
        </div>
        <IconButton icon={ChevronRight} label={say('Next day')} disabled={day >= today} {...go(shiftDay(day, 1))} />
      </div>
      {art?.url ? (
        <button type="button" className="day-panel-art" onClick={() => setViewer(true)} aria-label={say('Open the drawing in full screen')}>
          <LargeDrawing art={art} moving={moving && !viewer} />
        </button>
      ) : (
        <div className="day-panel-art empty">{busy || say('No drawing for this day')}</div>
      )}
      {art?.title && (
        <div className="day-panel-story">
          <h2>{art.title}</h2>
          <p>{art.caption}</p>
        </div>
      )}
      <p className="day-panel-stats">
        {say('{bold} message[s] {bold2} session[s] {bold3} decision[s]', { bold: <b className="tnum">{num(summary?.messages_total || 0)}</b>, bold2: <b className="tnum">{num(summary?.work?.total || 0)}</b>, bold3: <b className="tnum">{num(summary?.decisions?.total || 0)}</b> })}{art?.mood ? <span className="muted">{moodLabel(art.mood)}</span> : null}
      </p>
      {loading ? <Skeleton rows={3} /> : (
        <>
          {journal && (
            <section className="day-panel-section">
              <span className="label">{say('Note of the day{part}', { part: journal.mood ? `, ${lower(moodName(journal.mood))}` : '' })}</span>
              <p className="day-panel-journal">{journal.body}</p>
            </section>
          )}
          {work.length > 0 && (
            <section className="day-panel-section">
              <span className="label">{say('Work')}</span>
              {work.map((p) => (
                <div key={p.project || '-'} className="day-panel-project">
                  <h3>{p.project || say('No project')} <span className="count">{say('{messages} message[s]', { messages: num(p.messages) })}</span></h3>
                  {p.items.slice(0, 4).map((w) => (
                    <Link key={w.source.hash} to={`/arsiv/konusma/${w.source.hash}?tur=${w.source.turn_idx}`} className="day-panel-row">
                      <span className="time-col tnum">{time(w.first_at)}</span>
                      <span className="item-main"><span className="item-title">{w.title}</span><span className="item-sub"><Agent name={w.agent} />{w.sessions > 1 ? say(', {sessions} time[s]', { sessions: num(w.sessions) }) : ''}</span></span>
                    </Link>
                  ))}
                  {p.lines_total > 4 && <span className="count">{say('{lines_total} more topic[s]', { lines_total: num(p.lines_total - 4) })}</span>}
                </div>
              ))}
            </section>
          )}
          {decisions.length > 0 && (
            <section className="day-panel-section">
              <span className="label">{say('Decisions')}</span>
              {decisions.map((d) => <button type="button" key={d.id} className="day-panel-decision" {...opens('record', d.id)}>{d.title}</button>)}
            </section>
          )}
          {!work.length && !journal && !decisions.length && <p className="muted">{say('Nothing is recorded for this day.')}</p>}
        </>
      )}
      <Link to={dayPath(day)} className="btn btn-primary day-panel-open"><ArrowUpRight size={15} />{' '}{say('Open the day')}</Link>
      {viewer && <ArtViewer day={day} onClose={() => setViewer(false)} />}
    </div>
  );
}
