import { say } from '../../lib/lang.js';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowLeft, Pin, PinOff, Pencil, Plus, Image, Archive, MessageSquare, FileText, History, Save, Ellipsis, Merge, CircleSlash, FolderInput } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { address, at, conversationFilters, lastConversations, projectConversations } from '../../lib/data.js';
import { api, patch, post, del } from '../../lib/api.js';
import { Link, useLocation, setParams, navigate } from '../../lib/router.js';
import { PROJECT_STATE, NO_PROJECT, TASK_STATUS, kindLabel, statusLabel } from '../../lib/labels.js';
import { num, plain, relative, shortDate, titleIsText } from '../../lib/format.js';
import { Button, IconButton, Badge, Chip, Empty, Skeleton, ErrorNotice, Field, Popover, useToast, When } from '../../ui/index.jsx';
import { GoOn } from '../../ui/goon.jsx';
import { ConversationList, Yours } from '../../ui/conversations.jsx';
import { opens, openComposer } from '../../shell/ui-state.js';
import { usePrefs, setPrefs } from '../../shell/prefs.js';
import { Kept, TaskBoard } from './TaskBoard.jsx';
import { CoverEditor } from './CoverEditor.jsx';
import { ChooseProject, moveConversations } from './ChooseProject.jsx';

const EVENT_TEXT = { workspace_created: say('created'), workspace_updated: say('updated'), workspace_archived: say('archived'), workspace_restored: say('taken back') };

const PARTS = { card: say('The card'), tasks: say('Board'), records: say('Decisions and records'), conversations: say('Conversations'), history: say('History') };

export function ProjectDetail({ id }) {
  const location = useLocation();
  const part = PARTS[location.search.get('sekme')] ? location.search.get('sekme') : '';
  const { data, loading, error, reload } = useQuery(at.project(id), { keepPrevious: false });
  const { data: workspace } = useQuery(at.workspace);
  if (loading) return <div className="page"><Skeleton rows={6} /></div>;
  if (error) return <div className="page"><ErrorNotice error={error} onRetry={reload} /></div>;
  if (!data) return null;
  const project = data.project;
  const tasks = (workspace?.tasks || data.tasks).filter((t) => t.project_id === id);
  if (!part) return <Front project={project} data={data} tasks={tasks} />;
  return (
    <div className={`page ${part === 'tasks' ? 'full' : ''}`}>
      <header className="page-head">
        <div className="crumbs"><Link to={`/projeler/${id}`}><ArrowLeft size={14} />{' '}{project.title}</Link></div>
        <div className="row"><h1>{PARTS[part]}</h1>{part === 'tasks' && <div className="actions"><Button variant="primary" onClick={() => openComposer('task', { project_id: id })}>{say('Add a task')}</Button></div>}</div>
      </header>
      {part === 'card' && <Card project={project} folders={data.folders} />}
      {part === 'tasks' && <Kept />}
      {part === 'tasks' && <TaskBoard tasks={tasks} projectId={id} showProject={false} />}
      {part === 'records' && <ProjectRecords notes={data.notes} project={project} />}
      {part === 'conversations' && <ProjectConversations project={project} total={data.conversation_count} />}
      {part === 'history' && <ProjectHistory events={data.events} />}
    </div>
  );
}

/** A project at a glance: go on with it, what an agent is told, what is to be done, what holds here and what was said last. */
function Front({ project, data, tasks }) {
  const { data: talks } = useQuery(at.conversations(lastConversations(project.id)));
  const rules = data.notes.filter((n) => n.status === 'Geçerli');
  const waiting = data.notes.length - rules.length;
  const to = (part) => `/projeler/${project.id}?sekme=${part}`;
  return (
    <div className="page project-front">
      <header className="project-head">
        <div>
          <h1>{project.title}</h1>
          <p>{[project.purpose, data.conversation_count > 0 && say('{n} conversation[s].', { n: num(data.conversation_count) })].filter(Boolean).join(' ')}</p>
          <div className="project-facts">
            {project.state && project.state !== 'unknown' && <Badge tone={{ active: 'ok', planned: 'info', paused: 'warn', completed: 'stamp' }[project.state]}>{PROJECT_STATE[project.state]}</Badge>}
            {project.dismissed && <Badge tone="warn">{NO_PROJECT[project.dismissed]}</Badge>}
            {project.archived && !project.dismissed && <Badge>{say('In the archive')}</Badge>}
          </div>
        </div>
        <div className="project-go"><GoOn project={project.id} last={data.last_conversation?.agent} /><More project={project} /></div>
      </header>
      <Told project={project} />
      <div className="two even">
        <Todo project={project} tasks={tasks} />
        <div className="stack">
          <section className="section">
            <div className="section-head"><h2>{say('What holds in this project')}</h2><span className="spacer" />{data.notes.length > 0 && <Link className="link" to={to('records')}>{say('All {n}', { n: num(data.notes.length) })}</Link>}</div>
            <div className="rows">
              {rules.slice(0, 6).map((n) => <button key={n.id} type="button" className="row-link" {...opens('record', n.id)}><strong>{plain(n.title)}</strong></button>)}
              {!rules.length && <p className="row-empty">{say('Nothing yet. Decisions from your conversations come here.')}</p>}
              {waiting > 0 && <p className="row-empty">{say('{n} more wait for a decision.', { n: num(waiting) })}</p>}
            </div>
          </section>
          <section className="section">
            <div className="section-head"><h2>{say('Last conversations')}</h2><span className="spacer" />{data.conversation_count > 0 && <Link className="link" to={to('conversations')}>{say('All of them')}</Link>}</div>
            <div className="rows">
              {(talks?.items || []).map((c) => <Link key={c.hash} to={`/arsiv/konusma/${c.hash}`} className="row-link"><strong>{plain(c.title)}</strong><small>{c.agent}, {relative(c.last_at)}</small></Link>)}
              {talks && !talks.items.length && <p className="row-empty">{data.conversation_count ? say('All conversations here were started by scripts and agents.') : say('No conversations in this project')}</p>}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

/** Word for word what an agent gets when you go on with the project in it. */
function Told({ project }) {
  const { data } = useQuery(at.handoff(project.id));
  const [open, setOpen] = useState(false);
  const facts = [[say('What it is'), project.purpose], [say('Next'), project.next_step], [say('In the way'), project.blocker]].filter(([, text]) => text);
  return (
    <section className="soft-card">
      <h2>{say('Your agent starts out knowing this')}</h2>
      {facts.length ? facts.map(([label, text]) => <p key={label} className="told"><b>{label}:</b> {text}</p>) : <p className="told">{say('Nobody has written down yet what this project is and what comes next.')}</p>}
      {open && <pre>{data?.text}</pre>}
      <div className="go-on">
        <Link className="btn" to={`/projeler/${project.id}?sekme=card`}>{say('Correct it')}</Link>
        <button type="button" className="btn btn-quiet" aria-expanded={open} onClick={() => setOpen((o) => !o)}>{open ? say('Show less') : say('Show all of it')}</button>
      </div>
    </section>
  );
}

function Todo({ project, tasks }) {
  const toast = useToast();
  const [title, setTitle] = useState('');
  const live = tasks.filter((t) => !t.archived);
  const open = live.filter((t) => t.status !== 'done').sort((a, b) => (a.due_date || '9999').localeCompare(b.due_date || '9999'));
  const done = live.filter((t) => t.status === 'done').sort((a, b) => (b.at || '').localeCompare(a.at || '')).slice(0, 3);
  const attempt = async (work) => { try { await work(); } catch (error) { toast(error.message, { tone: 'error' }); } };
  const flip = (t) => attempt(() => patch(at.task(t.id), { properties: { status: t.status === 'done' ? 'todo' : 'done' }, expectedRevision: t.revision }));
  const add = (event) => { event.preventDefault(); if (title.trim()) attempt(async () => { await post('/api/v2/tasks', { title: title.trim(), properties: { project_id: project.id, status: 'todo' } }); setTitle(''); }); };
  return (
    <section className="section">
      <div className="section-head"><h2>{say('To do')}</h2><span className="spacer" />{live.length > 0 && <Link className="link" to={`/projeler/${project.id}?sekme=tasks`}>{say('As a board')}</Link>}</div>
      <div className="rows">
        {[...open.slice(0, 8), ...done].map((t) => (
          <div key={t.id} className="todo" data-done={t.status === 'done'}>
            <input type="checkbox" checked={t.status === 'done'} onChange={() => flip(t)} aria-label={say('Mark {title} as done', { title: t.title })} />
            <button type="button" className="row-link" {...opens('task', t.id)}><strong>{t.title}</strong>{(t.due_date || !['todo', 'done'].includes(t.status)) && <small>{[t.status !== 'todo' && TASK_STATUS[t.status]?.label, t.due_date && shortDate(t.due_date)].filter(Boolean).join(', ')}</small>}</button>
          </div>
        ))}
        {!live.length && <p className="row-empty">{say('No open tasks')}</p>}
      </div>
      <form className="add-task" onSubmit={add}>
        <input className="input" id="new-task" aria-label={say('New task')} placeholder={say('New task; your agents see it, too')} value={title} onChange={(e) => setTitle(e.target.value)} />
        <Button type="submit">{say('Add')}</Button>
      </form>
    </section>
  );
}

/** What is done to a project as a whole. All of it can be taken back, so nothing asks twice. */
function More({ project }) {
  const toast = useToast();
  const button = useRef(null);
  const pinned = usePrefs().pinnedProjects.includes(project.id);
  const [open, setOpen] = useState('');
  const close = useCallback(() => setOpen(''), []);
  /** Leave the page, and offer the way back for a while. */
  async function change(work, to, text, undo) {
    close();
    try {
      const result = await work();
      navigate(to);
      toast(text, { timeout: 9000, action: { label: say('Undo'), run: async () => {
        try { await undo(result); navigate(`/projeler/${project.id}`); } catch (error) { toast(error.message, { tone: 'error' }); }
      } } });
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  const takeBack = ({ action }) => post(`/api/steward/actions/${action}/undo`);
  const merge = ({ project: into }) => change(() => post(`${at.projectStats}/${project.id}/merge`, { into: into.id }), `/projeler/${into.id}`, say('“{title}” is now in the project “{title2}”', { title: project.title, title2: into.title }), takeBack);
  const dismiss = () => change(() => post(`${at.projectStats}/${project.id}/dismiss`), '/projeler', say('“{title}” is no longer counted as a project', { title: project.title }), takeBack);
  const archive = () => change(() => del(address(at.project(project.id), { expectedRevision: project.revision })), '/projeler', say('Project archived'),
    ({ revision }) => patch(at.project(project.id), { archived: false, expectedRevision: revision }));
  const restore = () => patch(at.project(project.id), { archived: false, expectedRevision: project.revision }).then(() => toast(say('The project is back on the list')), (error) => toast(error.message, { tone: 'error' }));
  if (project.archived) return <Button onClick={restore}>{say('Put it back on the list')}</Button>;
  return (
    <>
      <span ref={button}><IconButton icon={Ellipsis} label={say('More actions')} aria-haspopup="menu" aria-expanded={Boolean(open)} onClick={() => setOpen((o) => (o ? '' : 'menu'))} /></span>
      <Popover anchor={button.current} open={open === 'menu'} onClose={close} align="end">
        <button type="button" className="menu-item" role="menuitem" onClick={() => { close(); setPrefs((p) => ({ pinnedProjects: pinned ? p.pinnedProjects.filter((x) => x !== project.id) : [...p.pinnedProjects, project.id] })); }}>{pinned ? <PinOff aria-hidden="true" /> : <Pin aria-hidden="true" />}{pinned ? say('Unpin') : say('Keep it at the top')}</button>
        <Link to={`/projeler/${project.id}?sekme=card`} className="menu-item" role="menuitem"><Pencil aria-hidden="true" />{say('Change the card')}</Link>
        <button type="button" className="menu-item" role="menuitem" onClick={() => setOpen('cover')}><Image aria-hidden="true" />{say('Change the cover')}</button>
        <Link to={`/projeler/${project.id}?sekme=history`} className="menu-item" role="menuitem"><History aria-hidden="true" />{say('What was changed')}</Link>
        <button type="button" className="menu-item" role="menuitem" onClick={() => setOpen('merge')}><Merge aria-hidden="true" />{say('Join it with another project')}</button>
        <button type="button" className="menu-item" role="menuitem" onClick={archive}><Archive aria-hidden="true" />{say('Archive it')}</button>
        <button type="button" className="menu-item" role="menuitem" onClick={dismiss}><CircleSlash aria-hidden="true" />{say('This is not a project')}</button>
      </Popover>
      {open === 'cover' && <CoverEditor project={project} onClose={close} />}
      <ChooseProject anchor={button.current} open={open === 'merge'} onClose={close} align="end" onPick={merge} without={project.id}
        note={say('Which project is “{title}” part of? Its conversations, records and tasks move there.', { title: project.title })} />
    </>
  );
}

const list = (text) => text.split(',').map((name) => name.trim()).filter(Boolean);
const cardOf = (project) => ({ title: project.title, purpose: project.purpose || '', next_step: project.next_step || '', blocker: project.blocker || '', state: project.state || 'unknown',
  aliases: (project.aliases || []).join(', '), body: project.body || '' });

function Card({ project, folders }) {
  const toast = useToast();
  const [form, setForm] = useState(() => cardOf(project));
  const [busy, setBusy] = useState(false);
  useEffect(() => { setForm(cardOf(project)); }, [project.revision]); // eslint-disable-line
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  const saved = cardOf(project);
  const dirty = Object.keys(saved).some((key) => form[key] !== saved[key]);
  async function save(event) {
    event?.preventDefault();
    setBusy(true);
    try {
      const { title, body, aliases, ...properties } = form;
      await patch(at.project(project.id), { title, body, properties: { ...properties, aliases: list(aliases) }, expectedRevision: project.revision });
      toast(say('Project updated'));
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <div className="page-form">
      <form className="section" onSubmit={save}>
        <Field label={say('Name')}><input className="input" id="project-title" value={form.title} onChange={set('title')} required maxLength={120} /></Field>
        <Field label={say('Purpose')}><textarea className="textarea" id="project-purpose" rows={3} value={form.purpose} onChange={set('purpose')} placeholder={say('Why does this project exist?')} /></Field>
        <div className="form-grid">
          <Field label={say('Status')}><select className="select" id="project-state" value={form.state} onChange={set('state')}>{Object.entries(PROJECT_STATE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Field>
          <Field label={say('Next step')}><input className="input" id="project-next" value={form.next_step} onChange={set('next_step')} /></Field>
        </div>
        <Field label={say('In the way')} hint={say('Agents see the open tasks and the blocker when they work on this project.')}><input className="input" id="project-blocker" value={form.blocker} onChange={set('blocker')} /></Field>
        <Field label={say('Other names')} hint={say('Its former names and short forms, separated by commas. A conversation that uses one of them is known to be about this project, too.')}><input className="input" id="project-aliases" value={form.aliases} onChange={set('aliases')} /></Field>
        <Field label={say('Notes')}><textarea className="textarea" id="project-body" rows={4} value={form.body} onChange={set('body')} /></Field>
        <div className="form-actions"><Button variant="primary" type="submit" icon={Save} busy={busy} disabled={!dirty || !form.title.trim()}>{say('Save')}</Button></div>
      </form>
      {project.filled_by && <p className="muted">{say('The steward keeps this card current from your conversations; it does not touch what you wrote')}</p>}
      {folders.length > 0 && <p className="mono muted" title={say('The conversations of this project were in these folders')}>{folders.join(' · ')}</p>}
    </div>
  );
}

function RecordText({ record }) {
  if (titleIsText(record.title, record.body)) return <span className="item-main"><span className="item-title clamp-2">{plain(record.body)}</span></span>;
  return <span className="item-main"><span className="item-title">{plain(record.title)}</span><span className="item-sub clamp-2">{plain(record.body)}</span></span>;
}

function ProjectRecords({ notes, project }) {
  if (!notes.length) return <Empty center icon={FileText} title={say('No records for this project')} action={<Button icon={Plus} onClick={() => openComposer('record', { project: project.title })}>{say('Add a record')}</Button>} />;
  const groups = [['Geçerli', notes.filter((n) => n.status === 'Geçerli')], ['İncelemede', notes.filter((n) => n.status === 'İncelemede')], ['Taslak', notes.filter((n) => n.status === 'Taslak')]];
  return (
    <div style={{ display: 'grid', gap: 20 }}>
      {groups.filter(([, items]) => items.length).map(([label, items]) => (
        <section key={label} className="section">
          <div className="section-head"><h2>{statusLabel(label)}</h2><span className="count">{items.length}</span></div>
          <div className="panel list">
            {items.map((n) => (
              <button key={n.id} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }} {...opens('record', n.id)}>
                <RecordText record={n} />
                <span className="item-meta"><Badge tone="outline">{kindLabel(n.kind)}</Badge><When value={n.updatedAt} /></span>
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

function ProjectConversations({ project, total }) {
  const toast = useToast();
  const { search } = useLocation();
  const { yours } = conversationFilters(search);
  const [limit, setLimit] = useState(40);
  const query = projectConversations(project.id, search, limit);
  const { data, loading, error, reload } = useQuery(at.conversations(query));
  const [moving, setMoving] = useState(null);
  const close = useCallback(() => setMoving(null), []);
  if (!total) return <Empty center icon={MessageSquare} title={say('No conversations in this project')}>{say('A conversation is connected to the project it is about without your doing. You can also open one and choose its project yourself.')}</Empty>;
  const one = moving?.conversation;
  const all = async () => [one, ...(one.repeats ? (await api(at.alike(query, one.hash))).items : [])].map((c) => c.hash);
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div className="chips">
        <Chip pressed={!yours} count={total} onClick={() => setParams({ benim: null })}>{say('All')}</Chip>
        <Yours pressed={yours} count={data?.yours} onChange={(on) => setParams({ benim: on ? 1 : null })} />
      </div>
      <ErrorNotice error={error} onRetry={reload} />
      {loading ? <Skeleton rows={8} /> : data?.items.length ? <ConversationList items={data.items} query={query} project={project.title} action={(c) => (
        <IconButton icon={FolderInput} label={say('Change its project')} onClick={(e) => setMoving({ conversation: c, anchor: e.currentTarget })} />
      )} /> : data && <Empty center icon={MessageSquare} title={say('No conversation in this project was written by you')}>{say('All conversations here were started by scripts and agents.')}</Empty>}
      {data?.total > data?.items.length && <div><Button onClick={() => setLimit((l) => l * 2 + 20)}>{say('Older ones')}</Button></div>}
      <ChooseProject anchor={moving?.anchor} open={Boolean(moving)} onClose={close} align="end" current={project.title} none fresh
        note={one?.repeats ? say('Which project do these {repeats} conversation[s] of the same kind belong to?', { repeats: num(one.repeats + 1) }) : say('Which project does this conversation belong to?')}
        onPick={(choice) => { close(); moveConversations(all, choice, toast); }} />
    </div>
  );
}

function ProjectHistory({ events }) {
  if (!events.length) return <Empty center icon={History} title={say('No history yet')}>{say('Changes to the project and its tasks appear here in order.')}</Empty>;
  return (
    <ol className="timeline panel panel-pad">
      {events.map((e) => (
        <li key={e.id}><span><b>{e.details.title}</b> {e.details.entity_type === 'task' ? say('the task') : e.details.entity_type === 'project' ? say('the project') : say('the record')} {EVENT_TEXT[e.type] || e.type}</span><When value={e.at} /></li>
      ))}
    </ol>
  );
}
