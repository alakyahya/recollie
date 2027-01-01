import { lower, say } from '../../lib/lang.js';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, Search, Copy, FileStack, BookmarkPlus, ChevronDown, FolderInput } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { api, post } from '../../lib/api.js';
import { Link, navigate, useLocation } from '../../lib/router.js';
import { fullDate, time, shortDate, num, dayKey, plain } from '../../lib/format.js';
import { Agent, Prose, Skeleton, ErrorNotice, IconButton, Badge, Button, Dialog, useToast, useDebounced } from '../../ui/index.jsx';
import { GoOn } from '../../ui/goon.jsx';
import { opens, openComposer } from '../../shell/ui-state.js';
import { agentKey, kindLabel, statusLabel, whyThere, projectName } from '../../lib/labels.js';
import { ChooseProject, moveConversations } from '../projects/ChooseProject.jsx';

const PAGE = 60;

/** The project of the conversation, why it is that one, and the way to say that it is another. */
function ItsProject({ conversation: { hash, project, project_rule: rule } }) {
  const toast = useToast();
  const button = useRef(null);
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  return (
    <span className="its-project">
      {project ? <Link to={`/arsiv?proje=${encodeURIComponent(project)}`} className="link">{projectName(project)}</Link> : <span>{say('No project')}</span>}
      <span ref={button}><IconButton icon={FolderInput} label={say('Change its project')} aria-expanded={open} onClick={() => setOpen((o) => !o)} /></span>
      <ChooseProject anchor={button.current} open={open} onClose={close} current={project} none fresh note={whyThere(rule, project)}
        onPick={(choice) => { close(); moveConversations(() => [hash], choice, toast); }} />
    </span>
  );
}

/** A message as it was written. What the agent put around the person's words, or a program wrote alone, stays folded. */
function Message({ turn, search }) {
  const cut = (text) => (text.length > 12000 ? `${text.slice(0, 12000)}\n\n… ${say('({n} more character[s] in this message)', { n: num(text.length - 12000) })}` : text);
  const style = turn.role === 'user' ? 'prose user-text' : 'prose';
  if (turn.said === undefined) return <Prose text={cut(turn.text)} className={style} />;
  return (
    <>
      {turn.said && <Prose text={cut(turn.said)} className={style} />}
      <details className="turn-rest" open={Boolean(search) || undefined}>
        <summary>{turn.said ? say('Show it with the text the agent added') : say('Show the text')}</summary>
        <Prose text={cut(turn.text)} className={style} />
      </details>
    </>
  );
}
const speaker = (turn, { agent, held }) => (turn.role !== 'user' ? agent : turn.said === '' ? say('Automatic message')
  : held === 'program' || turn.source_origin?.kind === 'agent_task' ? say('Automatic task') : say('You'));

export function ConversationPage({ hash }) {
  const location = useLocation();
  const target = Number(location.search.get('tur') ?? -1);
  const toast = useToast();
  const { data, loading, error, reload } = useQuery(at.conversation(hash), { keepPrevious: false });
  const { data: came } = useQuery(at.cameOf(hash), { keepPrevious: false });
  const [filter, setFilter] = useState('');
  const q = useDebounced(lower(filter.trim()), 200);
  const [windowStart, setWindowStart] = useState(null);
  const scroller = useRef(null);

  const turns = data?.turns || [];
  const matches = useMemo(() => (q ? turns.map((t, i) => (lower(t.text).includes(q) ? i : -1)).filter((i) => i >= 0) : []), [turns, q]);
  const start = windowStart ?? (target >= 0 ? Math.max(0, target - 10) : Math.max(0, turns.length - PAGE));
  const visible = q ? matches.map((i) => [i, turns[i]]) : turns.slice(start, start + PAGE + (windowStart === null && target >= 0 ? 40 : 0)).map((t, n) => [start + n, t]);

  useEffect(() => {
    if (!data || target < 0) return;
    requestAnimationFrame(() => document.getElementById(`turn-${target}`)?.scrollIntoView({ block: 'center' }));
  }, [data, target]);

  if (loading) return <div className="page narrow"><Skeleton rows={8} /></div>;
  if (error) return <div className="page narrow"><ErrorNotice error={error} onRetry={reload} /></div>;
  if (!data) return null;
  const learned = new Map();
  for (const item of came?.items || []) for (const { turn } of item.places) if (turn !== null) learned.set(turn, [...(learned.get(turn) || []).filter((r) => r.id !== item.id), item]);
  const users = turns.filter((t) => speaker(t, data) === say('You')).length;
  const first = turns.find((t) => t.time)?.time;
  const last = [...turns].reverse().find((t) => t.time)?.time;
  return (
    <div className="page reader" ref={scroller}>
      <header className="page-head">
        <div className="crumbs"><Link to={last ? `/takvim?ay=${dayKey(last).slice(0, 7)}&gun=${dayKey(last)}` : '/takvim'}><ArrowLeft size={14} />{' '}{say('Back to the history')}</Link></div>
        <h1>{data.title || say('Conversation')}</h1>
        <div className="project-facts">
          <Agent name={data.agent} solid />
          <ItsProject conversation={data} />
          <span>{say('{n} message[s]{part}', { n: num(turns.length), part: users ? ' ' + say('· {users} from you', { users: num(users) }) : '' })}</span>
          {first && <span>{fullDate(first)}{last && dayKey(last) !== dayKey(first) ? ` → ${shortDate(last)}` : ''}</span>}
          {!data.complete && <Badge tone="warn" title={say('This source may not hold the whole conversation')}>{say('Incomplete source')}</Badge>}
        </div>
        {data.cwd && <span className="mono muted" style={{ overflowWrap: 'anywhere' }}>{data.cwd.replace(/^\\\\\?\\/, '')}</span>}
      </header>
      <div className="reader-grid">
      <div className="reader-main">
      <div className="reader-tools">
        <div className="search-input" style={{ flex: 1 }}>
          <Search aria-hidden="true" />
          <input className="input" id="reader-filter" placeholder={say('Search in this conversation')} value={filter} onChange={(e) => setFilter(e.target.value)} />
        </div>
        {q && <span className="count">{say('{n} match[es]', { n: matches.length })}</span>}
      </div>
      {!q && start > 0 && <Button size="sm" variant="quiet" icon={ChevronDown} style={{ transform: 'none' }} onClick={() => setWindowStart(Math.max(0, start - PAGE))}>{say('Show the {PAGE} messages before', { PAGE: Math.min(PAGE, start) })}</Button>}
      <ol className="turns">
        {visible.map(([index, turn]) => (
          <li key={index} id={`turn-${index}`} className={`turn ${turn.role}`} data-agent={turn.role === 'assistant' ? agentKey(data.agent) : 'self'} data-target={index === target} data-learned={learned.has(index)}>
            <div className="turn-head">
              <span className="turn-who">{speaker(turn, data)}</span>
              <span className="turn-time tnum" title={fullDate(turn.time)}>{time(turn.time)}</span>
              <span className="rid">#{index}</span>
              <span className="turn-actions">
                <IconButton icon={Copy} label={say('Copy the text')} onClick={async () => { try { await navigator.clipboard.writeText(turn.text); toast(say('Copied')); } catch { toast(say('Could not be copied'), { tone: 'error' }); } }} />
                {turn.role === 'user' && <IconButton icon={BookmarkPlus} label={say('Make a memory record from this')} onClick={() => openComposer('record', { title: (turn.said || turn.text).slice(0, 100), body: turn.said || turn.text, project: data.project || 'Genel' })} />}
              </span>
            </div>
            {turn.attachments?.length > 0 && <span className="turn-files"><FileStack aria-hidden="true" /> {say('{n} attachment[s]', { n: turn.attachments.length })}</span>}
            <Message turn={turn} search={q} />
            {learned.get(index)?.map((r) => <p key={r.id} className="turn-learned">{say('Came into the memory:')} <button type="button" className="link" {...opens('record', r.id)}>{plain(r.title)}</button></p>)}
          </li>
        ))}
      </ol>
      {!q && start + PAGE + (windowStart === null && target >= 0 ? 40 : 0) < turns.length && <Button size="sm" variant="quiet" onClick={() => setWindowStart(start + PAGE)}>{say('Next messages')}</Button>}
      {data.sources?.length > 0 && (
        <details className="reader-sources">
          <summary>{say('Source files ({n})', { n: data.sources.length })}</summary>
          <ul>{data.sources.map((s) => <li key={s.path + s.selector} className="mono">{s.path}{s.selector ? ` · ${s.selector}` : ''}</li>)}</ul>
        </details>
      )}
      </div>
      <Aside conversation={data} came={came?.items || []} />
      </div>
    </div>
  );
}

/** What can be done with a conversation, and what came out of it. */
function Aside({ conversation, came }) {
  const { data: projects } = useQuery(at.projects);
  const card = (projects?.items || []).find((p) => p.title === conversation.project);
  return (
    <aside className="reader-side">
      {card && (
        <section className="dark-card on-dark">
          <h2>{say('Go on from here')}</h2>
          <p>{say('With any agent. It starts with what is known about {project}.', { project: card.title })}</p>
          <GoOn project={card.id} last={conversation.agent} dark />
        </section>
      )}
      <section className="section">
        <div className="section-head"><h2>{say('What came out of it')}</h2></div>
        <div className="rows">
          {came.map((r) => <button key={r.id} type="button" className="row-link" {...opens('record', r.id)}><strong>{plain(r.title)}</strong><small>{[kindLabel(r.kind), projectName(r.project), r.status !== 'Geçerli' && statusLabel(r.status)].filter(Boolean).join(', ')}</small></button>)}
          {!came.length && <p className="row-empty">{say('Nothing from it is in the memory.')}</p>}
        </div>
      </section>
      <Forget hash={conversation.hash} />
    </aside>
  );
}

function Forget({ hash }) {
  const toast = useToast();
  const [about, setAbout] = useState(null);
  const [busy, setBusy] = useState(false);
  const [copies, setCopies] = useState(true);
  const address = `/api/v3/conversations/${hash}/forget`;
  const look = async () => { try { setAbout(await api(address)); } catch (error) { toast(error.message, { tone: 'error' }); } };
  async function forget() {
    setBusy(true);
    try {
      await post(address, { copies: copies && about.copies > 0 }, { timeout: 300000 });
      navigate('/takvim', { replace: true });
      toast(say('Taken out of the memory'));
    } catch (error) { toast(error.message, { tone: 'error' }); setBusy(false); }
  }
  return (
    <>
      <button type="button" className="text-button" onClick={look}>{say('Take it out of the memory')}</button>
      <Dialog open={Boolean(about)} onClose={() => setAbout(null)} title={say('Take this conversation out?')}
        footer={<><Button onClick={() => setAbout(null)}>{say('Keep it')}</Button><Button variant="danger" busy={busy} onClick={forget}>{say('Take it out')}</Button></>}>
        <div className="dialog-body">
          <p>{about && say('{n} conversation[s] and {records} go for good, also from the copies Recollie keeps.', { n: num(about.conversations), records: say('{n} record[s]', { n: num(about.records) }) })}</p>
          {about?.copies > 0 && <label className="check"><input type="checkbox" checked={copies} onChange={(e) => setCopies(e.target.checked)} />{say('Also from the automatic backups: {n} of them still hold it, and one new backup takes their place', { n: num(about.copies) })}</label>}
          <p className="muted">{say('What the agent itself keeps is not touched. Recollie does not read it again unless you allow it in the settings.')}</p>
        </div>
      </Dialog>
    </>
  );
}
