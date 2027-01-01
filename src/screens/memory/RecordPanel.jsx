import { say } from '../../lib/lang.js';
import React, { useMemo, useState } from 'react';
import { Check, Pencil, Pin, PinOff, Archive, Undo2, Link2, History, Quote, ExternalLink, Trash2, ListFilter, Plus, RotateCcw } from 'lucide-react';
import { patch, post, del } from '../../lib/api.js';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { Link } from '../../lib/router.js';
import { kindLabel, KIND_OPTIONS, RELATION_TYPES, LIFECYCLE, VALIDITY, statusLabel, kindValue, projectName, projectValue } from '../../lib/labels.js';
import { fullDate, num, relative, shortId, unescaped } from '../../lib/format.js';
import {
  Button, StatusBadge, KindBadge, Agent, Badge, Prose, Skeleton, ErrorNotice, Tabs, Field, Notice, Empty, When, useToast, useDebounced, ConfirmButton,
} from '../../ui/index.jsx';
import { openPanel, opens } from '../../shell/ui-state.js';
import { Given } from './Told.jsx';
import { Ties } from './Atlas.jsx';

export function RecordPanel({ id }) {
  const { data: record, error, loading, reload } = useQuery(at.record(id));
  const [tab, setTab] = useState('content');
  const [editing, setEditing] = useState(false);
  if (loading) return <Skeleton rows={5} />;
  if (error) return <ErrorNotice error={error} onRetry={reload} />;
  if (!record) return null;
  return (
    <div style={{ display: 'grid', gap: 18 }}>
      <RecordHeader record={record} />
      {editing ? <RecordEditor record={record} onDone={() => setEditing(false)} /> : (
        <>
          <RecordActions record={record} onEdit={() => setEditing(true)} />
          <Tabs value={tab} onChange={setTab} label={say('Parts of the record')} items={[
            { value: 'content', label: say('Content') },
            { value: 'evidence', label: say('Evidence'), count: record.sources_total },
            { value: 'links', label: say('Relations'), count: record.linked?.length || 0 },
            { value: 'versions', label: say('Versions'), count: record.revisions_total },
          ]} />
          {tab === 'content' && <RecordContent record={record} />}
          {tab === 'evidence' && <Evidence record={record} />}
          {tab === 'links' && <Links record={record} />}
          {tab === 'versions' && <Versions record={record} />}
        </>
      )}
    </div>
  );
}

function RecordHeader({ record }) {
  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
        <KindBadge kind={record.kind} />
        <StatusBadge status={record.status} />
        {record.lifecycle !== 'current' && <Badge tone="outline">{LIFECYCLE[record.lifecycle]}</Badge>}
        {record.validity && record.validity !== 'current' && <Badge tone="warn">{VALIDITY[record.validity]}</Badge>}
        {record.reviewed_by === 'auto_triage' && <Badge>{say('Approved automatically')}</Badge>}
        {record.pinned && <Badge tone="stamp"><Pin size={11} />{' '}{say('Pinned')}</Badge>}
      </div>
      <h2 style={{ fontSize: 'var(--t-xl)', fontWeight: 700, letterSpacing: '-.02em' }}>{unescaped(record.title)}</h2>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center', fontSize: 'var(--t-xs)' }} className="muted">
        <span>{projectName(record.project)}</span>
        <span className="rid" title={record.id}>{shortId(record.id)} · rev. {record.revision}</span>
        <When value={record.updatedAt} prefix={say('Updated') + ' '} />
      </div>
    </div>
  );
}

function useRecordMutation(record) {
  const toast = useToast();
  return async (patchBody, message) => {
    try {
      await patch(`/api/notes/${encodeURIComponent(record.id)}`, { ...patchBody, expectedRevision: record.revision });
      if (message) toast(message);
    } catch (error) {
      toast(error.message, { tone: 'error' });
    }
  };
}

function RecordActions({ record, onEdit }) {
  const mutate = useRecordMutation(record);
  const toast = useToast();
  const triage = record.triage;
  async function undoTriage() {
    try {
      await post(`/api/v3/records/${encodeURIComponent(record.id)}/triage-undo`, { expectedRevision: record.revision });
      toast(say('Back in the inbox'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  return (
    <div style={{ display: 'grid', gap: 12 }}>
      {triage && !triage.undone_at && (
        <Notice tone="info" icon={ListFilter}>
          <strong>{triage.verdict === 'approve' ? say('Recollie approved this itself.') : triage.verdict === 'dismiss' ? say('Recollie did not take this into memory.') : triage.verdict === 'merged' ? say('It repeated another record and was joined with it.') : say('Recollie left this one to you.')}</strong>{' '}
          {triage.reason}{' '}
          {triage.verdict !== 'review' && <button type="button" className="btn btn-sm btn-quiet" onClick={undoTriage} style={{ marginLeft: 4 }}><Undo2 size={13} />{' '}{say('Undo')}</button>}
        </Notice>
      )}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        {record.status !== 'Geçerli' && <Button variant="primary" size="sm" icon={Check} onClick={() => mutate({ status: 'Geçerli' }, say('Approved; your agents get this record as context from now on'))}>{say('Approve')}</Button>}
        {record.status === 'Geçerli' && <Button size="sm" icon={Undo2} onClick={() => mutate({ status: 'İncelemede' }, say('Back in review'))}>{say('Take the approval back')}</Button>}
        <Button size="sm" icon={Pencil} onClick={onEdit}>{say('Edit')}</Button>
        <Button size="sm" icon={record.pinned ? PinOff : Pin} onClick={() => mutate({ pinned: !record.pinned }, record.pinned ? say('No longer pinned') : say('Pinned'))}>{record.pinned ? say('Unpin') : say('Pin')}</Button>
        {record.lifecycle === 'archived'
          ? <Button size="sm" icon={RotateCcw} onClick={() => mutate({ archived: false }, say('Taken out of the archive'))}>{say('Take out of the archive')}</Button>
          : <ConfirmButton size="sm" icon={Archive} confirmLabel={say('Archive it?')} onConfirm={() => mutate({ archived: true }, say('Moved to the archive'))}>{say('Archive it')}</ConfirmButton>}
      </div>
    </div>
  );
}

/** What the atlas found to belong to this record. */
function useTies(id) {
  const { data: net } = useQuery(at.atlas);
  return useMemo(() => {
    const nodes = new Map((net?.nodes || []).map((n) => [n.id, { id: n.id, label: n.title, project: n.project, record: n }]));
    const end = (key) => nodes.get(key) || { id: key, label: key.replace(/^project /, ''), project: '' };
    return (net?.links || []).filter((l) => (l.a === id || l.b === id) && ['same', 'related', 'concerns', 'guess'].includes(l.type)).map((l) => ({ ...l, a: end(l.a), b: end(l.b) }));
  }, [net, id]);
}

function RecordContent({ record }) {
  const ties = useTies(record.id);
  return (
    <div style={{ display: 'grid', gap: 18 }}>
      <Prose text={unescaped(record.body)} />
      <dl className="meta-grid">
        <dt>{say('Source')}</dt><dd>{record.source || '—'}</dd>
        {record.why && <><dt>{say('Why it matters')}</dt><dd>{record.why}</dd></>}
        {record.tags?.length > 0 && <><dt>{say('Tags')}</dt><dd>{record.tags.join(', ')}</dd></>}
        <dt>{say('Created')}</dt><dd>{fullDate(record.createdAt || record.date) || '—'}</dd>
        {(record.valid_from || record.valid_until) && <><dt>{say('Valid')}</dt><dd>{record.valid_from ? fullDate(record.valid_from) : say('No start')} → {record.valid_until ? fullDate(record.valid_until) : say('no end')}</dd></>}
        {record.superseded_by && <><dt>{say('Replaced by')}</dt><dd><button type="button" className="link" {...opens('record', record.superseded_by)}>{shortId(record.superseded_by)}</button></dd></>}
      </dl>
      {ties.length > 0 && <section><h3 className="ties-head">{say('What it is connected with')}</h3><Ties threads={ties} id={record.id} onChoose={(p) => openPanel('record', p.id)} /></section>}
      <Given id={record.id} />
      {record.history?.length > 0 && (
        <div style={{ display: 'grid', gap: 8 }}>
          <span className="label">{say('History')}</span>
          <ol className="timeline">
            {record.history.slice(0, 8).map((h, i) => <li key={i}><span>{h.text}</span><When value={h.time} /></li>)}
          </ol>
        </div>
      )}
    </div>
  );
}

function Evidence({ record }) {
  if (!record.sources?.length) return <Empty icon={Quote} title={say('No source')}>{say('This record was written by hand in Recollie; no conversation is quoted for it.')}</Empty>;
  return (
    <div style={{ display: 'grid', gap: 14 }}>
      {record.sources.map((s, i) => (
        <figure key={i} data-agent={agentFor(s.agent)} style={{ display: 'grid', gap: 4 }}>
          {s.quote ? <blockquote className="quote">{s.quote}</blockquote> : <div className="quote" style={{ fontFamily: 'var(--font-ui)', fontSize: 13 }}>{s.label || s.path || say('Source')}</div>}
          <figcaption className="quote-meta">
            <Agent name={s.agent} />
            {s.conversation_title && <span>{s.conversation_title.slice(0, 80)}</span>}
            {s.conversation && <Link to={`/arsiv/konusma/${s.conversation}?tur=${s.turn ?? 0}`} className="link"><ExternalLink size={11} />{' '}{say('Open in the conversation')}</Link>}
          </figcaption>
        </figure>
      ))}
      {record.sources_total > record.sources.length && <p className="muted" style={{ fontSize: 12 }}>{say('{sources_total} more source[s].', { sources_total: num(record.sources_total - record.sources.length) })}</p>}
    </div>
  );
}

const agentFor = (name) => ({ Claude: 'claude', Codex: 'codex', Hermes: 'hermes', Antigravity: 'antigravity', Ollama: 'ollama', Gemini: 'gemini' }[name] || 'other');

function Links({ record }) {
  const toast = useToast();
  const [adding, setAdding] = useState(false);
  const [query, setQuery] = useState('');
  const [type, setType] = useState('related_to');
  const q = useDebounced(query, 250);
  const { data: hits } = useQuery(q.length > 1 ? at.records({ q, limit: 8 }) : null);
  async function link(target) {
    try {
      await post('/api/v2/relationships', { fromId: record.id, toId: target.id, type });
      setAdding(false);
      setQuery('');
      toast(say('Relation added'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  async function unlink(rel) {
    try {
      await del(`/api/v2/relationships/${rel.id}`);
      toast(say('Relation removed'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  const found = useTies(record.id);
  const linked = Object.fromEntries((record.linked || []).map((l) => [l.id, l]));
  return (
    <div style={{ display: 'grid', gap: 12 }}>
      {found.length > 0 && <section><h3 className="ties-head">{say('Found by itself')}</h3><Ties threads={found} id={record.id} onChoose={(p) => openPanel('record', p.id)} /></section>}
      {record.relationships?.length ? (
        <div className="list panel">
          {record.relationships.map((rel) => {
            const other = rel.from_id === record.id ? rel.to_id : rel.from_id;
            const outgoing = rel.from_id === record.id;
            return (
              <div key={rel.id} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
                <button type="button" className="item-main" style={{ textAlign: 'left' }} {...opens('record', other)}>
                  <span className="item-sub">{outgoing ? RELATION_TYPES[rel.type] : say('{relation} (from the other one)', { relation: RELATION_TYPES[rel.type] })}</span>
                  <span className="item-title">{linked[other]?.title || other}</span>
                </button>
                <button type="button" className="icon-btn" aria-label={say('Remove the relation')} title={say('Remove the relation')} onClick={() => unlink(rel)}><Trash2 /></button>
              </div>
            );
          })}
        </div>
      ) : found.length ? null : <Empty icon={Link2} title={say('No relations')}>{say('You can connect records that support, contradict or replace this one.')}</Empty>}
      {adding ? (
        <div className="panel panel-pad" style={{ display: 'grid', gap: 10 }}>
          <div className="form-grid">
            <Field label={say('Relationship')}>
              <select className="select" id="rel-type" value={type} onChange={(e) => setType(e.target.value)}>
                {Object.entries(RELATION_TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </Field>
            <Field label={say('Search records')}><input className="input" id="rel-query" autoFocus value={query} onChange={(e) => setQuery(e.target.value)} placeholder={say('Title or content')} /></Field>
          </div>
          <div className="list">
            {(hits?.items || []).filter((r) => r.id !== record.id).map((r) => (
              <button key={r.id} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }} onClick={() => link(r)}>
                <span className="item-main"><span className="item-title">{r.title}</span><span className="item-sub">{projectName(r.project)} · {kindLabel(r.kind)}</span></span>
                <Plus size={15} />
              </button>
            ))}
          </div>
          <div><Button size="sm" variant="quiet" onClick={() => setAdding(false)}>{say('Cancel')}</Button></div>
        </div>
      ) : <div><Button size="sm" icon={Plus} onClick={() => setAdding(true)}>{say('Add a relation')}</Button></div>}
    </div>
  );
}

function Versions({ record }) {
  const toast = useToast();
  const { data, loading, error } = useQuery(at.revisions(record.id));
  const [open, setOpen] = useState(null);
  const { data: diff } = useQuery(open ? at.revision(record.id, open) : null, { keepPrevious: false });
  async function restore(revision) {
    try {
      await post(`/api/v2/memory/${encodeURIComponent(record.id)}/restore`, { revision, expectedRevision: record.revision });
      toast(say('Version {revision} is back, as a new version', { revision }));
      setOpen(null);
    } catch (e) { toast(e.message, { tone: 'error' }); }
  }
  if (loading) return <Skeleton rows={3} />;
  if (error) return <ErrorNotice error={error} />;
  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div className="list panel">
        {(data?.revisions || []).map((r) => (
          <button key={r.revision} type="button" className="item" aria-selected={open === r.revision} style={{ gridTemplateColumns: '48px minmax(0,1fr) auto' }} onClick={() => setOpen(open === r.revision ? null : r.revision)}>
            <span className="rid">rev. {r.revision}</span>
            <span className="item-main"><span className="item-title">{r.title}</span><span className="item-sub">{r.actor} · {statusLabel(r.status)}</span></span>
            <span className="item-meta">{relative(r.at)}</span>
          </button>
        ))}
      </div>
      {open && diff && (
        <div className="panel panel-pad" style={{ display: 'grid', gap: 10 }}>
          <div className="section-head"><span className="label">{say('Difference rev. {open} → rev. {compareTo}', { open, compareTo: diff.compareTo })}</span>
            {open !== record.revision && <Button size="sm" icon={History} onClick={() => restore(open)}>{say('Go back to this version')}</Button>}
          </div>
          {diff.diff.length === 0 && <p className="muted">{say('No difference.')}</p>}
          {diff.bodyDiff && <pre className="diff">{diff.bodyDiff.split('\n').slice(2).map((line, i) => <span key={i} className={line.startsWith('+') ? 'add' : line.startsWith('-') ? 'del' : ''}>{line}{'\n'}</span>)}</pre>}
          {diff.diff.filter((d) => d.field !== 'body' && !['updatedAt', 'date', 'revision'].includes(d.field)).map((d) => (
            <div key={d.field} className="mono" style={{ overflowWrap: 'anywhere' }}><strong>{d.field}</strong>: {short(d.before)} → {short(d.after)}</div>
          ))}
        </div>
      )}
    </div>
  );
}

const short = (value) => {
  const text = typeof value === 'string' ? value : JSON.stringify(value);
  return text === undefined ? '—' : text.length > 120 ? `${text.slice(0, 120)}…` : text;
};

function RecordEditor({ record, onDone }) {
  const toast = useToast();
  const [form, setForm] = useState({ title: record.title, body: record.body, kind: kindValue(record.kind), project: projectName(record.project), tags: (record.tags || []).join(', ') });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  async function save(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await patch(`/api/notes/${encodeURIComponent(record.id)}`, {
        title: form.title, body: form.body, kind: form.kind, project: projectValue(form.project),
        tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean), expectedRevision: record.revision,
      });
      toast(say('Saved'));
      onDone();
    } catch (err) { setError(err); } finally { setBusy(false); }
  }
  return (
    <form onSubmit={save} style={{ display: 'grid', gap: 14 }}>
      <Field label={say('Title')}><input className="input" id="edit-title" value={form.title} onChange={set('title')} required maxLength={180} /></Field>
      <Field label={say('Content')}><textarea className="textarea" id="edit-body" value={form.body} onChange={set('body')} rows={10} /></Field>
      <div className="form-grid">
        <Field label={say('Kind')}><select className="select" id="edit-kind" value={form.kind} onChange={set('kind')}>{[...new Set([...KIND_OPTIONS, form.kind])].map((k) => <option key={k} value={k}>{kindLabel(k)}</option>)}</select></Field>
        <Field label={say('Project')}><input className="input" id="edit-project" value={form.project} onChange={set('project')} /></Field>
      </div>
      <Field label={say('Tags')}><input className="input" id="edit-tags" value={form.tags} onChange={set('tags')} /></Field>
      <ErrorNotice error={error} />
      <div className="form-actions"><Button variant="quiet" onClick={onDone}>{say('Cancel')}</Button><Button variant="primary" type="submit" busy={busy}>{say('Save')}</Button></div>
    </form>
  );
}
