import { say } from '../../lib/lang.js';
import React, { useMemo, useState } from 'react';
import { Plus, Pencil, List, LayoutGrid, Search, FolderKanban } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { Link, useLocation } from '../../lib/router.js';
import { PROJECT_STATE } from '../../lib/labels.js';
import { relative, num } from '../../lib/format.js';
import { Button, IconButton, Section, Segmented, Badge, Empty, Skeleton, ErrorNotice, useToast } from '../../ui/index.jsx';
import { openComposer } from '../../shell/ui-state.js';
import { setPrefs, usePrefs } from '../../shell/prefs.js';
import { answersTo } from './ChooseProject.jsx';
import { Cover } from './Cover.jsx';
import { CoverEditor } from './CoverEditor.jsx';

const STATE_TONE = { active: 'ok', planned: 'info', paused: 'warn', completed: 'stamp', unknown: '' };

/** The user's own state wins; otherwise activity is read from the conversations. */
export function activity(project) {
  if (project.state && project.state !== 'unknown') return { label: PROJECT_STATE[project.state], tone: STATE_TONE[project.state] };
  if (!project.last) return { label: say('Nothing happened yet'), tone: '' };
  const days = (Date.now() - new Date(project.last).getTime()) / 864e5;
  if (days < 7) return { label: say('Active this week'), tone: 'ok', derived: true };
  if (days < 30) return { label: say('Quiet for {days} week[s]', { days: Math.round(days / 7) }), tone: '', derived: true };
  return { label: say('Quiet for {days} month[s]', { days: Math.round(days / 30) }), tone: 'outline', derived: true };
}

/** Where the list comes from, and whether everything has been read. */
function Reading() {
  const toast = useToast();
  const { data } = useQuery(at.projectReading);
  async function read() {
    try {
      await post(at.projectReading);
      toast(say('The waiting conversations are being read'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  const waiting = data && data.waiting > 0 && !data.running;
  return (
    <>
      <p>
        {data?.alone ? say('Nobody is chosen for this work, so for now every work folder counts as a project. Once somebody is, projects are found from your conversations.')
          : say('Found from your conversations: the assistant you chose looks at what you work on and connects every conversation to its project. Names of folders are no projects.')}
        {data?.running && <>{' '}{say('Reading now{left}.', { left: data.left > 0 && <>{say(', {left} conversation[s] left', { left: num(data.left) })}</> })}</>}
        {waiting && data.available && <>{' '}{say('{waiting} conversation[s] wait to be read. {link}', { waiting: num(data.waiting), link: <button type="button" className="link" onClick={read}>{say('Read them now')}</button> })}</>}
        {waiting && !data.available && !data.alone && <>{' '}{say('The assistant you chose cannot be reached just now; {waiting} waiting conversation[s] are read once it can.', { waiting: num(data.waiting) })}</>}
      </p>
      {data?.error && <p className="muted">{say('The last reading did not finish and will be tried again: {error}', { error: data.error })}</p>}
    </>
  );
}

const AGES = [[say('This week'), 7], [say('This month'), 30], [say('Last three months'), 90]];
const ageLabel = (last) => {
  if (!last) return say('Quiet');
  const days = (Date.now() - new Date(last).getTime()) / 864e5;
  return AGES.find(([, limit]) => days < limit)?.[0] || say('Older');
};

const factsOf = (p) => [p.open && say('{open} open task[s]', { open: num(p.open) }), p.records && say('{records} record[s]', { records: num(p.records) }), p.conversations && say('{conversations} conversation[s]', { conversations: num(p.conversations) })].filter(Boolean);

function LedgerRow({ project: p }) {
  const facts = factsOf(p);
  const state = p.state && p.state !== 'unknown' && p.state !== 'active' ? activity(p) : null;
  return (
    <Link to={`/projeler/${p.id}`} className="ledger-row">
      <span className="ledger-name">
        <h3>{p.title}</h3>
        {typeof p.match === 'string' && <span className="muted">{p.match}</span>}
      </span>
      <span className="ledger-text">
        {p.next_step ? <><b>{say('Next:')}</b> {p.next_step}</> : p.purpose || <span className="muted">{say('No purpose or next step written yet.')}</span>}
      </span>
      <span className="ledger-facts">
        {state && <Badge tone={state.tone}>{state.label}</Badge>}
        {p.blocked > 0 && <Badge tone="risk">{say('{blocked} blocked task[s]', { blocked: p.blocked })}</Badge>}
        <span>{facts.join(', ')}</span>
        <span>{p.last ? relative(p.last) : ''}</span>
      </span>
    </Link>
  );
}

function Card({ project: p, cover, onEdit }) {
  const state = p.state && p.state !== 'unknown' && p.state !== 'active' ? activity(p) : null;
  return (
    <article className="project-card">
      <Cover project={p} cover={cover} />
      <IconButton icon={Pencil} label={say('Change the cover')} className="cover-edit" onClick={onEdit} />
      {cover?.drawing && <span className="cover-busy"><span className="spinner" aria-hidden="true" />{say('It is being drawn')}</span>}
      <span className="project-card-text">
        <span className="project-card-head"><h3><Link to={`/projeler/${p.id}`}>{p.title}</Link></h3><small>{p.last ? relative(p.last) : ''}</small></span>
        <span className="clamp-3">{p.next_step ? <><b>{say('Next:')}</b> {p.next_step}</> : p.purpose || <span className="muted">{say('No purpose or next step written yet.')}</span>}</span>
        <span className="project-card-facts">
          {state && <Badge tone={state.tone}>{state.label}</Badge>}
          {p.blocked > 0 && <Badge tone="risk">{say('{blocked} blocked task[s]', { blocked: p.blocked })}</Badge>}
          <small>{factsOf(p).join(', ')}</small>
        </span>
      </span>
    </article>
  );
}

export function Projects() {
  const location = useLocation();
  const { pinnedProjects, projectsAs } = usePrefs();
  const view = (location.search.get('gorunum') || projectsAs) === 'cards' ? 'cards' : 'ledger';
  const [query, setQuery] = useState('');
  const { data, loading, error, reload } = useQuery(at.workspace);
  const { data: stats } = useQuery(at.projectStats);
  const { data: covers } = useQuery(view === 'cards' ? at.covers : null);
  const [editing, setEditing] = useState(null);

  const projects = useMemo(() => {
    const tasks = data?.tasks || [];
    return (data?.projects || []).map((p) => {
      const own = tasks.filter((t) => t.project_id === p.id && !t.archived);
      const s = stats?.projects?.[p.title] || {};
      return {
        ...p,
        open: own.filter((t) => t.status !== 'done').length,
        blocked: own.filter((t) => t.status === 'blocked').length,
        done: own.filter((t) => t.status === 'done').length,
        records: s.records || 0,
        conversations: s.conversations || 0,
        match: answersTo(p, query),
        last: s.last_activity || p.updatedAt,
      };
    }).filter((p) => p.match)
      .sort((a, b) => (b.last || '').localeCompare(a.last || ''));
  }, [data, stats, query]);
  const groups = useMemo(() => {
    const map = new Map();
    for (const p of projects) {
      const label = pinnedProjects.includes(p.id) ? say('Pinned projects') : ageLabel(p.last);
      map.set(label, [...(map.get(label) || []), p]);
    }
    return [...map].sort(([a], [b]) => (b === say('Pinned projects')) - (a === say('Pinned projects')));
  }, [projects, pinnedProjects]);

  return (
    <div className="page">
      <header className="page-head">
        <div className="row">
          <h1>{say('Projects')}</h1>
          <div className="actions">
            <Link to="/projeler/isler" className="btn">{say('All tasks')}</Link>
            <Button variant="primary" icon={Plus} onClick={() => openComposer('project')}>{say('New project')}</Button>
          </div>
        </div>
        <Reading />
      </header>
      <div className="toolbar">
        <div className="search-input" style={{ flex: 1, maxWidth: 420 }}>
          <Search aria-hidden="true" />
          <input className="input" id="project-search" placeholder={say('Search projects')} value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
        <Segmented label={say('View')} value={view} onChange={(v) => setPrefs({ projectsAs: v })}
          items={[{ value: 'ledger', label: say('List'), icon: List }, { value: 'cards', label: say('Cards'), icon: LayoutGrid }]} />
      </div>
      <ErrorNotice error={error} onRetry={reload} />
      {loading ? <Skeleton rows={6} /> : !projects.length ? (
        <Empty center icon={FolderKanban} title={query ? say('No matching project') : say('No projects yet')} action={<Button variant="primary" icon={Plus} onClick={() => openComposer('project')}>{say('Create a project')}</Button>}>{say('The projects you work on with your agents appear here by themselves.')}</Empty>
      ) : view === 'ledger' ? (
        <div className="ledger">
          {groups.map(([label, items]) => (
            <Section key={label} title={label} actions={<span className="count">{say('{n} project[s]', { n: items.length })}</span>}>
              <div className="list">{items.map((p) => <LedgerRow key={p.id} project={p} />)}</div>
            </Section>
          ))}
        </div>
      ) : (
        <div className="project-cards">{groups.flatMap(([, items]) => items).map((p) => <Card key={p.id} project={p} cover={covers?.covers[p.id]} onEdit={() => setEditing(p)} />)}</div>
      )}
      {editing && <CoverEditor project={editing} onClose={() => setEditing(null)} />}
    </div>
  );
}
