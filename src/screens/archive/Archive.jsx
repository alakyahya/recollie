import { say } from '../../lib/lang.js';
import React, { useEffect, useState } from 'react';
import { ArrowLeft, Search, MessageSquare, Users, Archive as ArchiveIcon, Plus, RotateCcw, FolderTree } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at, conversationFilters, ARCHIVED_RECORDS } from '../../lib/data.js';
import { patch } from '../../lib/api.js';
import { Link, navigate, useLocation, setParams } from '../../lib/router.js';
import { FILE_STATUS, AGENT_NOTES, NO_PROJECT, projectName } from '../../lib/labels.js';
import { num, relative, bytes } from '../../lib/format.js';
import { Tabs, Chip, Agent, Empty, Skeleton, ErrorNotice, Button, useDebounced, Badge, useToast, Facts } from '../../ui/index.jsx';
import { ConversationList, Yours } from '../../ui/conversations.jsx';
import { openComposer, openPanel, opens } from '../../shell/ui-state.js';

export function Archive({ tab }) {
  return (
    <div className="page">
      <header className="page-head">
        <div className="crumbs"><Link to="/takvim"><ArrowLeft size={14} />{' '}{say('History')}</Link></div>
        <h1>{say('Everything that was kept')}</h1>
        <p>{say('Every conversation you had with your agents, the files in your work folders, and people. The original sources are never changed.')}</p>
      </header>
      <Tabs value={tab} label={say('Parts of the archive')} onChange={(v) => navigate({ conversations: '/arsiv', files: '/arsiv/dosyalar', people: '/arsiv/kisiler', archived: '/arsiv/arsivlenenler' }[v])} items={[
        { value: 'conversations', label: say('Conversations') }, { value: 'files', label: say('Files') }, { value: 'people', label: say('People') }, { value: 'archived', label: say('Archived') },
      ]} />
      {tab === 'conversations' && <Conversations />}
      {tab === 'files' && <Files />}
      {tab === 'people' && <People />}
      {tab === 'archived' && <Archived />}
    </div>
  );
}

function Conversations() {
  const location = useLocation();
  const { agent, project, yours } = conversationFilters(location.search);
  const [text, setText] = useState(location.search.get('q') || '');
  const typed = useDebounced(text, 250);
  const [limit, setLimit] = useState(40);
  useEffect(() => { setLimit(40); }, [agent, project, yours, typed]);
  const query = { agent, project, yours, query: typed, limit };
  const { data, loading, error, reload } = useQuery(at.conversations(query));
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div className="toolbar">
        <div className="search-input" style={{ flex: '1 1 260px', maxWidth: 420 }}>
          <Search aria-hidden="true" />
          <input className="input" id="conv-search" placeholder={say('Search title, project or folder')} value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        {project && <Chip pressed onClick={() => setParams({ proje: null })}>{say('Project: {project} ✕', { project: projectName(project) })}</Chip>}
      </div>
      <div className="chips">
        <Chip pressed={!agent} onClick={() => setParams({ ajan: null })} count={data?.agents?.reduce((s, a) => s + a.count, 0)}>{say('All agents')}</Chip>
        {(data?.agents || []).map((a) => (
          <Chip key={a.agent} pressed={agent === a.agent} count={a.count} onClick={() => setParams({ ajan: agent === a.agent ? null : a.agent })} title={AGENT_NOTES[a.agent]}>
            <Agent name={a.agent} />
          </Chip>
        ))}
        <span className="chip-sep" aria-hidden="true" />
        <Yours pressed={yours} count={data?.yours} onChange={(on) => setParams({ benim: on ? 1 : null })} />
      </div>
      <p className="muted with-keyboard">{say('To search in the full text of the messages, use {part}.', { part: <kbd className="kbd">Ctrl K</kbd> })}</p>
      <ErrorNotice error={error} onRetry={reload} />
      {loading ? <Skeleton rows={8} /> : !data?.items?.length ? <Empty center icon={MessageSquare} title={say('No conversation found')} /> : (
        <ConversationList items={data.items} query={query} />
      )}
      {data && data.total > data.items.length && <div><Button onClick={() => setLimit((l) => l * 2 + 20)}>{say('{total} more conversation[s]', { total: num(data.total - data.items.length) })}</Button></div>}
    </div>
  );
}

function Files() {
  const [text, setText] = useState('');
  const [status, setStatus] = useState('');
  const query = useDebounced(text, 300);
  const [offset, setOffset] = useState(0);
  useEffect(() => { setOffset(0); }, [query, status]);
  const { data, loading, error, reload } = useQuery(at.files({ query, status, offset }));
  const counts = data?.counts || {};
  const state = data?.state || {};
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <Facts items={[
        [say('Files in the catalogue'), num(state.scoped_files || 0)],
        [say('Files with their text read'), num((counts.text_indexed || 0) + (counts.partial_text || 0))],
        [say('Technical folders left out'), num(state.excluded_technical || 0), say('node_modules, .venv, .git and the like')],
        [say('Last reading'), state.finished ? relative(state.finished) : state.running ? say('running') : '—', say('every 5 minutes')],
      ]} />
      <div className="toolbar">
        <div className="search-input" style={{ flex: '1 1 260px', maxWidth: 420 }}>
          <Search aria-hidden="true" />
          <input className="input" id="file-search" placeholder={say('Path or name of a file')} value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <select className="select" style={{ width: 220 }} aria-label={say('State')} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">{say('All states')}</option>
          {Object.entries(counts).filter(([k]) => FILE_STATUS[k]).map(([k, n]) => <option key={k} value={k}>{FILE_STATUS[k]} ({num(n)})</option>)}
        </select>
      </div>
      <ErrorNotice error={error} onRetry={reload} />
      {loading ? <Skeleton rows={8} /> : !data?.items?.length ? <Empty center icon={FolderTree} title={say('No file found')}>{say('This searches names and paths only. To search inside files, use {part}.', { part: <kbd className="kbd">Ctrl K</kbd> })}</Empty> : (
        <div className="panel list">
          {data.items.map((f) => {
            const readable = f.status === 'text_indexed' || f.status === 'partial_text';
            const name = f.path.split('\\').pop();
            const folder = f.path.slice(0, f.path.length - name.length).replace(f.root, '').replace(/^\\/, '');
            return (
              <button key={f.path} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }} disabled={!readable} {...opens('file', f.path)} title={f.detail}>
                <span className="item-main"><span className="item-title">{name}</span><span className="item-sub">{folder || f.root}</span></span>
                <span className="item-meta">{!readable && <Badge tone={f.status === 'error' ? 'risk' : ''}>{FILE_STATUS[f.status] || f.status}</Badge>}<span className="tnum">{bytes(f.size)}</span></span>
              </button>
            );
          })}
        </div>
      )}
      {data && data.total > 50 && (
        <div className="pager">
          <Button size="sm" disabled={offset === 0} onClick={() => setOffset((o) => Math.max(0, o - 50))}>{say('Previous')}</Button>
          <span className="count">{num(offset + 1)}–{num(Math.min(offset + 50, data.total))} / {num(data.total)}</span>
          <Button size="sm" disabled={offset + 50 >= data.total} onClick={() => setOffset((o) => o + 50)}>{say('Next')}</Button>
        </div>
      )}
      {data?.issues?.length > 0 && <p className="muted">{say('{n} folders or files could not be read; System › Sources says which.', { n: data.issues.length })}</p>}
    </div>
  );
}

function People() {
  const { data, loading } = useQuery(at.people);
  const items = data?.items || [];
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div className="toolbar"><span className="muted">{say('People are only those you added; none are made from conversations.')}</span>
        <Button variant="primary" icon={Plus} onClick={() => openComposer('person')} style={{ marginLeft: 'auto' }}>{say('Add a person')}</Button></div>
      {loading ? <Skeleton rows={4} /> : !items.length ? <Empty center icon={Users} title={say('No people yet')}>{say('Add the people you work with; agents will know them by name in your projects.')}</Empty> : (
        <div className="list">
          {items.map((p) => (
            <button key={p.id} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr)' }} {...opens('person', p.id)}>
              <span className="item-main"><span className="item-title">{p.title}</span><span className="item-sub">{p.relationship || say('No relationship given')}</span></span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Archived() {
  const toast = useToast();
  const { data: work, loading } = useQuery(at.archived);
  const { data: memory } = useQuery(ARCHIVED_RECORDS);
  const collection = { task: 'tasks', project: 'projects', person: 'people', journal: 'journal', view: 'views' };
  const label = { task: say('Task'), project: say('Project'), person: say('Person'), journal: say('Journal'), view: say('View') };
  async function restoreEntity(item) {
    try {
      await patch(`/api/v2/${collection[item.entity_type]}/${item.id}`, { archived: false, expectedRevision: item.revision });
      toast(item.dismissed ? say('“{title}” is a project now', { title: item.title }) : say('Undone'));
    } catch (e) { toast(e.message, { tone: 'error' }); }
  }
  async function restoreRecord(item) {
    try {
      await patch(`/api/notes/${encodeURIComponent(item.id)}`, { archived: false, expectedRevision: item.revision });
      toast(say('The record is back from the archive'));
    } catch (e) { toast(e.message, { tone: 'error' }); }
  }
  const all = [
    ...(work?.items || []).map((i) => ({ ...i, kindLabel: label[i.entity_type], restore: () => restoreEntity(i), open: () => (i.entity_type === 'task' ? openPanel('task', i.id) : i.entity_type === 'person' ? openPanel('person', i.id) : i.entity_type === 'project' ? navigate(`/projeler/${i.id}`) : null) })),
    ...(memory?.items || []).map((i) => ({ ...i, kindLabel: say('Memory record'), restore: () => restoreRecord(i), open: () => openPanel('record', i.id) })),
  ].sort((a, b) => (b.updatedAt || '').localeCompare(a.updatedAt || ''));
  const [away, put] = [true, false].map((which) => all.filter((item) => Boolean(item.dismissed) === which));
  const rows = (items) => (
    <div className="panel list">
      {items.map((item) => (
        <div key={item.id} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
          <button type="button" className="item-main" style={{ textAlign: 'left' }} onClick={item.open}>
            <span className="item-title">{item.title}</span>
            <span className="item-sub">{item.dismissed ? NO_PROJECT[item.dismissed] : `${item.kindLabel} · ${projectName(item.project)} · ${relative(item.updatedAt)}`}</span>
          </button>
          <Button size="sm" icon={RotateCcw} onClick={item.restore}>{item.dismissed ? say('Make it a project') : say('Undo')}</Button>
        </div>
      ))}
    </div>
  );
  if (loading) return <Skeleton rows={5} />;
  return (
    <div style={{ display: 'grid', gap: 40 }}>
      {put.length ? rows(put) : <Empty center icon={ArchiveIcon} title={say('The archive is empty')}>{say('Tasks, projects, people and records you archived are kept here; you can take them back at any time.')}</Empty>}
      {away.length > 0 && (
        <details className="put-away">
          <summary>{say('Not counted as projects ({n})', { n: num(away.length) })}</summary>
          <p className="muted">{say('Cards whose names only occur in folders, that were joined with another project or taken off the list. Bring one back if it really is a project.')}</p>
          {rows(away)}
        </details>
      )}
    </div>
  );
}
