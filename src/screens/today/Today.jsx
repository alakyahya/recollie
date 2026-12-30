import { say } from '../../lib/lang.js';
import React, { useMemo, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, MessageSquare, CheckCircle2, Circle, Plus, ArrowRight, ImagePlus, X } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { api, post, patch } from '../../lib/api.js';
import { at, dayPath } from '../../lib/data.js';
import { Link, navigate, ahead, behind } from '../../lib/router.js';
import { dayKey, shiftDay, weekOf, fromDayKey, greeting, time, num, longDate, weekday, relative, plain } from '../../lib/format.js';
import { MOODS, TASK_STATUS, agentKey, moodName, projectName } from '../../lib/labels.js';
import { Agent, Button, Section, Empty, Skeleton, ErrorNotice, Chip, useToast, IconButton } from '../../ui/index.jsx';
import { opens } from '../../shell/ui-state.js';
import { useMotion, usePrefs } from '../../shell/prefs.js';
import { DayCover } from './DayArt.jsx';
import { SmallDrawing } from './Drawing.jsx';

const near = (day) => ahead(() => behind(dayPath(day)));

export function Today({ day: routeDay }) {
  const today = dayKey();
  const day = routeDay && /^\d{4}-\d{2}-\d{2}$/.test(routeDay) ? routeDay : today;
  const isToday = day === today;
  const prefs = usePrefs();
  const summary = useQuery(at.day(day));
  const { data: overview } = useQuery(at.overview);
  const s = summary.data;
  const go = (key) => navigate(dayPath(key), { keepScroll: true });

  const name = prefs.displayName || overview?.owner_name;

  return (
    <div className="page today">
      <DayCover
        day={day}
        isToday={isToday}
        nav={(
          <div className="day-nav">
            <IconButton icon={ChevronLeft} label={say('Previous day')} {...near(shiftDay(day, -1))} onClick={() => go(shiftDay(day, -1))} />
            <IconButton icon={ChevronRight} label={say('Next day')} disabled={isToday} {...near(shiftDay(day, 1))} onClick={() => go(shiftDay(day, 1))} />
            {!isToday && <Button size="sm" variant="quiet" {...near(today)} onClick={() => go(today)}>{say('Back to today')}</Button>}
          </div>
        )}
        greeting={isToday ? `${greeting()}${name ? `, ${name}` : ''}.` : ''}
        lede={s ? <DaySentence summary={s} isToday={isToday} review={overview?.counts?.review} /> : '\u00a0'}
      />

      <WeekStrip day={day} today={today} onPick={go} />

      <div className="today-grid">
        <div className="today-main">
          <ErrorNotice error={summary.error} onRetry={summary.reload} />
          <WorkSection summary={s} loading={summary.loading} />
          <Decisions summary={s} />
          <MessageFlow day={day} total={s?.messages_total} />
        </div>
        <aside className="today-side">
          {isToday && overview?.counts?.review > 0 && <InboxTeaser count={overview.counts.review} />}
          <Journal day={day} entries={s?.journal?.items || []} />
          <Tasks day={day} summary={s} isToday={isToday} />
          {isToday && <Resume />}
        </aside>
      </div>
    </div>
  );
}

const sentence = (parts) => (parts.length > 1 ? say('{parts} and {parts2}', { parts: parts.slice(0, -1).join(', '), parts2: parts.at(-1) }) : parts[0]);

function DaySentence({ summary, isToday, review }) {
  const parts = [];
  if (summary.messages_total) parts.push(say('{messages_total} message[s] with {agents} agent[s]', { agents: summary.work.agents || 1, messages_total: num(summary.messages_total) }));
  if (summary.decisions?.total) parts.push(say('{total} new decision[s]', { total: summary.decisions.total }));
  if (summary.tasks?.completed?.total) parts.push(say('{total} task[s] done', { total: summary.tasks.completed.total }));
  if (!parts.length) return isToday ? say('You have not talked to an agent today. You can begin with a note for the day.') : say('No conversation or task is recorded for this day.');
  return <>{isToday ? say('Today') + ' ' : say('This day') + ' '}{sentence(parts)}.{isToday && review ? <>{' '}{say('{link} in the inbox wait for your decision.', { link: <Link to="/hafiza/bekleyen" className="link">{say('{review} record[s]', { review })}</Link> })}</> : null}</>;
}

function WeekStrip({ day, today, onPick }) {
  const days = weekOf(day);
  const [first, second] = [...new Set(days.map((d) => d.slice(0, 7)))];
  const a = useQuery(at.counts(first));
  const b = useQuery(second ? at.counts(second) : null, { keepPrevious: false });
  const counts = { ...a.data?.days, ...b.data?.days };
  const artA = useQuery(at.arts(first));
  const artB = useQuery(second ? at.arts(second) : null, { keepPrevious: false });
  const arts = Object.fromEntries([...(artA.data?.items || []), ...(artB.data?.items || [])].map((x) => [x.day, x]));
  const [looking, setLooking] = useState(null);
  const moving = useMotion();
  return (
    <div className="week" role="group" aria-label={say('Week')}>
      <IconButton icon={ChevronLeft} label={say('Previous week')} {...near(shiftDay(day, -7))} onClick={() => onPick(shiftDay(day, -7))} />
      <div className="week-days">
        {days.map((d) => {
          const n = counts[d]?.messages || 0;
          const future = d > today;
          const soon = near(d);
          return (
            <button key={d} type="button" className="week-day" aria-pressed={d === day} disabled={future} {...soon} onClick={() => onPick(d)}
              onPointerEnter={() => { setLooking(d); soon.onPointerEnter(); }} onPointerLeave={() => { setLooking(null); soon.onPointerLeave(); }}
              aria-label={say('{d}, {n} message[s]', { d: longDate(fromDayKey(d)), n })} data-today={d === today}>
              {arts[d]?.url ? <span className="week-art"><SmallDrawing art={arts[d]} playing={moving && looking === d} /></span> : <span className="week-art empty" aria-hidden="true" />}
              <span className="dn">{Number(d.slice(8))}</span>
              <span className="wd">{weekday(fromDayKey(d))}</span>
              <span className="n tnum">{n ? say('{n} message[s]', { n: num(n) }) : ''}</span>
            </button>
          );
        })}
      </div>
      <IconButton icon={ChevronRight} label={say('Next week')} disabled={shiftDay(days[0], 7) > today} onClick={() => onPick(shiftDay(day, 7) > today ? today : shiftDay(day, 7))} />
    </div>
  );
}

/** The day as a ledger: one entry per project, the person's conversations first; the same order given again and again is one line. */
function WorkSection({ summary, loading }) {
  const { projects = [], total = 0, yours = 0 } = summary?.work || {};
  const count = [yours && say('{yours} conversation[s]', { yours: num(yours) }), total > yours && say('{total} agent session[s]', { total: num(total - yours) })].filter(Boolean).join(', ');
  return (
    <Section title={say('What was worked on')} actions={count ? <span className="count">{count}</span> : null}>
      {loading ? <Skeleton rows={4} /> : projects.length ? (
        <div className="list">{projects.map((p) => <WorkProject key={p.project || '-'} entry={p} />)}</div>
      ) : <Empty icon={MessageSquare} title={say('No work sessions on this day')}>{say('Your conversations with agents appear here by project.')}</Empty>}
    </Section>
  );
}

function WorkProject({ entry }) {
  const [all, setAll] = useState(false);
  const yours = entry.items.filter((w) => w.yours).length;
  const shown = all ? entry.items : entry.items.slice(0, Math.min(Math.max(yours, 2), 4));
  const hidden = entry.lines_total - shown.length;
  return (
    <article className="work-project">
      <header>
        <h3>{entry.project || say('No project')}</h3>
        <span className="count">{say('{messages} message[s]', { messages: num(entry.messages) })}</span>
      </header>
      <ul>
        {shown.map((w) => (
          <li key={w.source.hash}>
            <Link to={`/arsiv/konusma/${w.source.hash}?tur=${w.source.turn_idx}`} className="work-line">
              <span className="time-col tnum">{time(w.first_at)}</span>
              <span className="work-title">{w.title}</span>
              <span className="work-meta"><Agent name={w.agent} />{w.sessions > 1 ? say('{sessions} time[s]', { sessions: num(w.sessions) }) : say('{messages} message[s]', { messages: num(w.messages) })}</span>
            </Link>
          </li>
        ))}
        {hidden > 0 && (all
          ? <li className="work-more muted">{say('{hidden} more topic[s] in the archive', { hidden: num(hidden) })}</li>
          : <li><button type="button" className="work-more" onClick={() => setAll(true)}>{say('{hidden} more topic[s]', { hidden: num(hidden) })}</button></li>)}
      </ul>
    </article>
  );
}

function Decisions({ summary }) {
  const items = summary?.decisions?.items || [];
  if (!items.length) return null;
  return (
    <Section title={say('Decisions')}>
      <div className="panel list">
        {items.map((d) => (
          <button key={d.id} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }} {...opens('record', d.id)}>
            <span className="item-main"><span className="item-title">{d.title}</span><span className="item-sub">{projectName(d.project)} · <Agent name={d.source.agent} /></span></span>
            <span className="item-meta tnum">{time(d.source.at)}</span>
          </button>
        ))}
      </div>
    </Section>
  );
}

/** Messages in order; the same automatic prompt sent many times is one line with a count. */
function MessageFlow({ day, total }) {
  const [show, setShow] = useState(10);
  const { data, loading } = useQuery(at.messages(day));
  const rows = useMemo(() => {
    const seen = new Map();
    for (const m of data?.items || []) {
      const text = plain(m.preview);
      const key = `${m.role}|${m.agent}|${text}`;
      if (seen.has(key)) seen.get(key).times += 1;
      else seen.set(key, { ...m, text, times: 1 });
    }
    return [...seen.values()];
  }, [data]);
  if (!total && !loading) return null;
  return (
    <Section title={say('Messages')} actions={<span className="count">{say('{total} message[s]', { total: num(data?.total ?? total ?? 0) })}</span>}>
      <ol className="flow">
        {rows.slice(0, show).map((m) => (
          <li key={m.id} data-agent={agentKey(m.agent)} data-role={m.role}>
            <Link to={`/arsiv/konusma/${m.hash}?tur=${m.turn_idx}`} className="flow-row">
              <span className="time-col">{time(m.at)}</span>
              <span className="flow-body">
                <span className="flow-who">{m.role === 'user' ? (m.origin === 'agent_task' ? say('Automatic task') : say('You')) : m.agent}
                  {m.title && !m.text.startsWith(m.title.slice(0, 24)) && <span className="muted">{m.title}</span>}
                  {m.times > 1 && <span className="count">{say('{times} time[s]', { times: num(m.times) })}</span>}</span>
                <span className="flow-text">{m.text}</span>
              </span>
            </Link>
          </li>
        ))}
      </ol>
      {rows.length > show ? <div><Button size="sm" onClick={() => setShow((n) => n + 20)}>{say('Show more')}</Button></div>
        : data?.total > data?.items.length && <p className="muted">{say('The other messages of the day are {link}.', { link: <Link to="/arsiv" className="link">{say('in the archive')}</Link> })}</p>}
    </Section>
  );
}

function InboxTeaser({ count }) {
  const { data } = useQuery(at.triage(1));
  const auto = (data?.counts?.approve || 0) + (data?.counts?.dismiss || 0) + (data?.counts?.merged || 0);
  return (
    <Link to="/hafiza/bekleyen" className="teaser">
      <b className="tnum">{num(count)}</b>
      <span>
        <strong>{say('records wait for a decision')}</strong>
        <span>{auto ? say('The other {auto} candidate[s] were sorted automatically.', { auto: num(auto) }) : say('Candidates for lasting rules from past conversations.')}</span>
      </span>
      <ArrowRight size={18} aria-hidden="true" />
    </Link>
  );
}

export function Journal({ day, entries }) {
  const toast = useToast();
  const existing = entries[0];
  const [text, setText] = useState('');
  const [mood, setMood] = useState(null);
  const [busy, setBusy] = useState(false);
  const currentMood = mood ?? existing?.mood ?? '';
  async function save() {
    if (!text.trim() && currentMood === (existing?.mood || '')) return;
    setBusy(true);
    try {
      if (existing) {
        const body = [existing.body, text.trim()].filter(Boolean).join('\n\n');
        await patch(`/api/v2/journal/${existing.id}`, { body, properties: { mood: currentMood }, expectedRevision: existing.source.revision });
      } else {
        await post('/api/v2/journal', { title: say('Journal · {day}', { day }), body: text.trim(), properties: { day, mood: currentMood } });
      }
      setText('');
      setMood(null);
      toast(say('Added to the journal'));
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <Section title={say('Note of the day')} actions={<PhotoCover day={day} />}>
      <div className="panel journal">
        {existing?.body && <div className="journal-body">{existing.body}</div>}
        <textarea className="journal-input" id={`journal-${day}`} value={text} onChange={(e) => setText(e.target.value)}
          placeholder={existing ? say('Add something…') : say('What is on your mind today? A short note is enough.')} rows={3}
          onKeyDown={(e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) save(); }} />
        <div className="journal-foot">
          <div className="chips" role="group" aria-label={say('Mood')}>
            {MOODS.slice(0, 5).map((m) => <Chip key={m} pressed={currentMood === m} onClick={() => setMood(currentMood === m ? '' : m)}>{moodName(m)}</Chip>)}
          </div>
          <Button size="sm" variant="primary" busy={busy} onClick={save} disabled={!text.trim() && currentMood === (existing?.mood || '')}>{say('Save')}</Button>
        </div>
      </div>
    </Section>
  );
}

function PhotoCover({ day }) {
  const toast = useToast();
  const input = useRef(null);
  const { data } = useQuery(at.cover(day));
  async function pick(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 8e6) { toast(say('A picture may have up to 8 MB.'), { tone: 'error' }); return; }
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
    try {
      await post(`/api/day-covers/${day}`, { data: dataUrl, filename: file.name, caption: '', expectedRevision: data?.revision ?? 0 }, { timeout: 60000 });
      toast(say('The cover of the day was added'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  async function clear() {
    try {
      await post(`/api/day-covers/${day}/clear`, { expectedRevision: data.revision });
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  return (
    <>
      <input ref={input} type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={pick} />
      {data?.cover ? (
        <span className="cover-thumb">
          <img src={data.cover.url} alt={say('Cover of {day}', { day })} width="36" height="24" />
          <button type="button" className="icon-btn" aria-label={say('Remove the cover')} onClick={clear}><X /></button>
        </span>
      ) : <IconButton icon={ImagePlus} label={say('Choose a cover for the day')} onClick={() => input.current?.click()} />}
    </>
  );
}

function Tasks({ day, summary, isToday }) {
  const toast = useToast();
  const { data: workspace } = useQuery(at.workspace);
  const [title, setTitle] = useState('');
  const open = useMemo(() => (workspace?.tasks || [])
    .filter((t) => !t.archived && t.status !== 'done')
    .sort((a, b) => (a.due_date || '9999').localeCompare(b.due_date || '9999') || ({ high: 0, normal: 1, low: 2 }[a.priority] - { high: 0, normal: 1, low: 2 }[b.priority])), [workspace]);
  const done = summary?.tasks?.completed?.items || [];
  async function add(event) {
    event.preventDefault();
    if (!title.trim()) return;
    try {
      await post('/api/v2/tasks', { title: title.trim(), properties: { status: 'todo', due_date: isToday ? day : '' } });
      setTitle('');
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  async function complete(task) {
    try {
      await patch(`/api/v2/tasks/${task.id}`, { properties: { status: 'done' }, expectedRevision: task.revision });
      toast(say('Task done'), { action: { label: say('Undo'), run: async () => {
        const fresh = await api(at.task(task.id));
        await patch(`/api/v2/tasks/${task.id}`, { properties: { status: task.status }, expectedRevision: fresh.revision });
      } } });
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  return (
    <Section title={say('Tasks')} actions={<Link to="/projeler/isler" className="link">{say('Board')}</Link>}>
      <div className="panel">
        <form onSubmit={add} className="quick-add">
          <Plus size={15} aria-hidden="true" />
          <input id="quick-task" value={title} onChange={(e) => setTitle(e.target.value)} placeholder={isToday ? say('Add a task for today') : say('Add a task')} aria-label={say('New task')} />
        </form>
        {open.length || done.length ? (
          <ul className="list task-list">
            {open.slice(0, 7).map((t) => (
              <li key={t.id} className="task-row">
                <button type="button" className="task-check" aria-label={say('Mark {title} as done', { title: t.title })} onClick={() => complete(t)}><Circle /></button>
                <button type="button" className="task-title" {...opens('task', t.id)}>
                  <span>{t.title}</span>
                  <span className="item-sub">{[t.project !== 'Kişisel' && t.project, t.due_date && (t.due_date < day ? say('late · {due_date}', { due_date: t.due_date }) : t.due_date === day ? say('today') : t.due_date), t.status !== 'todo' && TASK_STATUS[t.status]?.label].filter(Boolean).join(' · ')}</span>
                </button>
              </li>
            ))}
            {done.map((t) => (
              <li key={t.id} className="task-row done">
                <span className="task-check" aria-hidden="true"><CheckCircle2 /></span>
                <button type="button" className="task-title" {...opens('task', t.id)}><span>{t.title}</span></button>
              </li>
            ))}
          </ul>
        ) : <Empty icon={CheckCircle2} title={say('No open tasks')}>{say('Add one quickly above, or use the task board under Projects.')}</Empty>}
        {open.length > 7 && <Link to="/projeler/isler" className="more-link">{say('{n} more task[s]', { n: open.length - 7 })}</Link>}
      </div>
    </Section>
  );
}

function Resume() {
  const { data } = useQuery(at.recent);
  const projects = [];
  const seen = new Set();
  for (const c of data?.items || []) {
    const key = c.project || c.title;
    if (!c.project || seen.has(key)) continue;
    seen.add(key);
    projects.push(c);
    if (projects.length === 5) break;
  }
  if (!projects.length) return null;
  return (
    <Section title={say('Where you left off')}>
      <div className="panel list">
        {projects.map((c) => (
          <Link key={c.hash} to={`/arsiv/konusma/${c.hash}`} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
            <span className="item-main">
              <span className="item-title">{projectName(c.project)}</span>
              <span className="item-sub"><Agent name={c.agent} /> · {c.title}</span>
            </span>
            <span className="item-meta">{relative(c.last_at)}</span>
          </Link>
        ))}
      </div>
    </Section>
  );
}
