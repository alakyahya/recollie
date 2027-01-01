import { say } from '../../lib/lang.js';
import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at, dayPath, reviewWeek } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { Link, setParams, useLocation } from '../../lib/router.js';
import { dayKey, fromDayKey, fromTo, num, plain, shiftDay, shortDay, weekday } from '../../lib/format.js';
import { Button, ErrorNotice, Facts, IconButton, Skeleton, useToast } from '../../ui/index.jsx';
import { opens } from '../../shell/ui-state.js';
import { SmallDrawing } from './Drawing.jsx';


/** What was done in a week, what was decided and what is left half done. */
export function Week() {
  const { search } = useLocation();
  const start = reviewWeek(search);
  const { data, error, reload } = useQuery(at.week(start), { keepPrevious: false });
  const go = (days) => setParams({ gun: shiftDay(start, days) });
  const decided = data && data.projects.reduce((n, p) => n + p.decided.length, 0) + data.decided_elsewhere.reduce((n, p) => n + p.decided.length, 0);
  return (
    <div className="page">
      <header className="history-head">
        <h1>{fromTo(start, shiftDay(start, 6))}</h1>
        <div className="history-tools">
          <IconButton icon={ChevronLeft} label={say('The week before')} onClick={() => go(-7)} />
          <IconButton icon={ChevronRight} label={say('The week after')} disabled={shiftDay(start, 7) > dayKey()} onClick={() => go(7)} />
        </div>
      </header>
      <ErrorNotice error={error} onRetry={reload} />
      {!data ? !error && <Skeleton rows={8} /> : (
        <>
          {data.text && <p className="week-text">{data.text}</p>}
          <div className="week-days">
            {data.days.map((d) => (
              <Link key={d.day} to={dayPath(d.day)} className="month-day" data-lived={d.messages > 0} title={d.art?.title} aria-label={[weekday(fromDayKey(d.day)), d.art?.title].filter(Boolean).join(', ')}>
                {d.art?.url && <SmallDrawing art={d.art} />}<b>{shortDay(d.day)}</b>
              </Link>
            ))}
          </div>
          <Facts items={[
            [say('Conversations'), num(data.conversations)], [say('Messages in them'), num(data.messages)], [say('Decisions'), num(decided)], [say('Finished tasks'), num(data.finished.length)],
            data.told.times > 0 && [say('Reminded'), num(data.told.times), say('times the memory came by itself')],
          ]} />
          <div>
            {data.projects.map((p) => <Project key={p.project || '-'} {...p} />)}
            {data.decided_elsewhere.map((p) => <section key={p.project} className="week-project"><div><h2>{p.project === 'Genel' ? say('In every project') : p.project}</h2></div><div><Decided items={p.decided} /></div></section>)}
            {!data.projects.length && !data.decided_elsewhere.length && <p className="row-empty">{say('Nothing was recorded in this week.')}</p>}
          </div>
          {data.finished.length > 0 && (
            <section className="section">
              <div className="section-head"><h2>{say('Finished tasks')}</h2></div>
              <div className="rows">{data.finished.map((t) => <button key={t.id} type="button" className="row-link" {...opens('task', t.id)}><strong>{t.title}</strong></button>)}</div>
            </section>
          )}
          {data.projects.length > 0 && <Writer start={start} written={Boolean(data.written_at)} current={data.current} />}
        </>
      )}
    </div>
  );
}

const Decided = ({ items }) => items.length > 0 && (
  <div><small className="label">{say('Decided')}</small><ul>{items.map((r) => <li key={r.id}><button type="button" {...opens('record', r.id)}>{plain(r.title)}</button></li>)}</ul></div>
);

function Project({ project, id, messages, conversations, done, left, next, blocker, tasks, talks, decided }) {
  const open = [left, blocker && say('In the way: {text}', { text: blocker }), !left && next && say('Next: {step}', { step: next })].filter(Boolean);
  return (
    <section className="week-project">
      <div><h2>{id ? <Link to={`/projeler/${id}`}>{project}</Link> : project || say('No project')}</h2><small className="muted">{say('{n} conversation[s]', { n: num(conversations) })}, {say('{n} message[s]', { n: num(messages) })}</small></div>
      <div>
        {done ? <p>{done}</p> : <ul>{talks.map((t) => <li key={t.hash}><Link to={`/arsiv/konusma/${t.hash}?tur=${t.turn}`}>{plain(t.title)}</Link></li>)}</ul>}
        <Decided items={decided} />
        {(open.length > 0 || tasks.length > 0) && (
          <div className="left"><small className="label">{say('Still open')}</small>{open.map((text) => <p key={text}>{text}</p>)}
            {tasks.length > 0 && <ul>{tasks.map((t) => <li key={t.id}><button type="button" {...opens('task', t.id)}>{t.title}</button></li>)}</ul>}</div>
        )}
      </div>
    </section>
  );
}

/** The sentences come by themselves once the week is over; before that, or for an older week, at the press of a button. */
function Writer({ start, written, current }) {
  const toast = useToast();
  const { data } = useQuery(at.weeks);
  if (!data) return null;
  const write = async () => { try { await post(at.week(start)); } catch (error) { toast(error.message, { tone: 'error' }); } };
  return (
    <section className="go-on">
      {data.available && <Button busy={data.writing === start} onClick={write}>{written ? say('Write the sentences again') : say('Write it in sentences')}</Button>}
      {current && !written && <span className="muted">{say('When the week is over, this happens by itself.')}</span>}
      {data.error && <span className="wrong">{data.error}</span>}
    </section>
  );
}
