import { say } from '../../lib/lang.js';
import React, { useState } from 'react';
import { ArrowLeft, Bot, HardDrive, Wrench, CheckCircle2 } from 'lucide-react';
import { useQuery, useLive } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { Link, navigate } from '../../lib/router.js';
import { AGENT_NOTES, projectName } from '../../lib/labels.js';
import { num, relative, bytes, fullDate } from '../../lib/format.js';
import { Tabs, Agent, Empty, Skeleton, ErrorNotice, Button, Badge, useToast, Notice, Facts } from '../../ui/index.jsx';
import { openPanel, opens } from '../../shell/ui-state.js';
import { Steward } from './Steward.jsx';

export function System({ tab }) {
  return (
    <div className="page">
      <header className="page-head">
        <div className="crumbs"><Link to="/ayarlar"><ArrowLeft size={14} />{' '}{say('Settings')}</Link></div>
        <h1>{say('Behind the scenes')}</h1>
        <p>{say('What each agent has read, how the memory is doing, how much room it takes and what is being read.')}</p>
      </header>
      <Tabs value={tab} label={say('Parts of the system')} onChange={(v) => navigate({ agents: '/sistem', steward: '/sistem/kahya', health: '/sistem/saglik', storage: '/sistem/depolama', sources: '/sistem/kaynaklar' }[v])} items={[
        { value: 'agents', label: say('Agents') }, { value: 'steward', label: say('Steward') }, { value: 'health', label: say('Memory health') }, { value: 'storage', label: say('Storage') },
        { value: 'sources', label: say('Sources') },
      ]} />
      {tab === 'agents' && <Agents />}
      {tab === 'steward' && <Steward />}
      {tab === 'health' && <Health />}
      {tab === 'storage' && <Storage />}
      {tab === 'sources' && <Sources />}
    </div>
  );
}

function Agents() {
  const { data, loading, error, reload } = useQuery(at.agents);
  const [showOthers, setShowOthers] = useState(false);
  if (loading) return <Skeleton rows={5} />;
  if (error) return <ErrorNotice error={error} onRetry={reload} />;
  const agents = data?.agents || [];
  // Subagents and scripts that only touched the memory once or twice stay behind a button.
  const known = (a) => a.source_conversations > 0 || a.open_sessions > 0 || AGENT_NOTES[a.agent];
  const others = agents.filter((a) => !known(a));
  const row = (a) => (
    <tr key={a.agent} onClick={() => a.source_conversations > 0 && navigate(`/arsiv?ajan=${encodeURIComponent(a.agent)}`)}>
      <td><Agent name={a.agent} solid /><span className="item-sub">{AGENT_NOTES[a.agent] || (a.aliases?.length ? a.aliases.join(', ') : say('Local client'))}</span></td>
      <td className="num">{num(a.source_conversations)}</td>
      <td className="num">{num(a.context_reads)}</td>
      <td className="num">{num(a.memory_writes)}</td>
      <td>{a.last_context_read ? relative(a.last_context_read) : <span className="muted">{say('Has not read yet')}</span>}{a.open_sessions > 0 && <Badge tone="ok" dot>{say('{open_sessions} open session[s]', { open_sessions: a.open_sessions })}</Badge>}</td>
      <td className="num">{a.source_conversations > 0 && <Link to={`/arsiv?ajan=${encodeURIComponent(a.agent)}`} className="link" onClick={(e) => e.stopPropagation()}>{say('Its conversations')}</Link>}</td>
    </tr>
  );
  return (
    <div style={{ display: 'grid', gap: 40 }}>
      <div className="table-wrap">
        <table className="table agent-table">
          <thead><tr><th>{say('Agent')}</th><th className="num">{say('Conversations')}</th><th className="num">{say('Context readings')}</th><th className="num">{say('Memory writes')}</th><th>{say('Last context reading')}</th><th /></tr></thead>
          <tbody>{agents.filter(known).map(row)}</tbody>
          {others.length > 0 && showOthers && <tbody>{others.map(row)}</tbody>}
        </table>
      </div>
      {others.length > 0 && <div><Button size="sm" variant="quiet" onClick={() => setShowOthers((v) => !v)}>{showOthers ? say('Hide the other clients') : say('{n} other client[s]', { n: others.length })}</Button></div>}
      <Notice icon={Bot}>{say('Agents connect to Recollie with the tools {code} and {code2}. That an agent read a context does not prove that the model followed it, only that it got there.', { code: <code>memory_context</code>, code2: <code>memory_session_open</code> })}</Notice>
      <section className="section">
        <div className="section-head"><h2>{say('Last context readings')}</h2></div>
        {data.recent_context?.length ? (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>{say('When')}</th><th>{say('Agent')}</th><th>{say('Project')}</th><th className="num">{say('Records given')}</th><th className="num">{say('Estimated tokens')}</th></tr></thead>
              <tbody>
                {data.recent_context.map((r, i) => (
                  <tr key={i} onClick={() => r.note_ids[0] && openPanel('record', r.note_ids[0])}>
                    <td className="muted" title={fullDate(r.at)}>{relative(r.at)}</td><td><Agent name={r.agent} /></td><td>{projectName(r.project)}</td>
                    <td className="num">{r.note_ids.length}</td><td className="num">{num(r.returned_tokens)} / {num(r.budget)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <Empty title={say('No context readings yet')} />}
      </section>
    </div>
  );
}

function Health() {
  const { data, error, reload } = useQuery(at.health);
  const { data: triage } = useQuery(at.triage(1));
  if (!data) return error ? <ErrorNotice error={error} onRetry={reload} /> : <Skeleton rows={5} />;
  const c = data.counts || {};
  const rows = [
    ['valid', say('Valid (given to agents)'), 'ok'], ['review', say('In review'), 'warn'], ['draft', say('Draft'), ''],
    ['superseded', say('Replaced by a newer one'), ''], ['expired', say('Expired'), 'warn'], ['scheduled', say('Starts later'), 'info'], ['excluded', say('Not taken into memory'), ''],
  ];
  const total = Object.values(c).reduce((s, n) => s + n, 0) || 1;
  return (
    <div className="grid-2">
      <section className="panel panel-pad section">
        <div className="section-head"><span className="label">{say('State of the records')}</span><span className="count">{say('{total} record[s]', { total: num(data.total) })}</span></div>
        <div style={{ display: 'grid', gap: 10 }}>
          {rows.filter(([k]) => c[k]).map(([key, label, tone]) => (
            <div key={key} className="bar-row">
              <span>{label}</span>
              <span className="meter"><i style={{ width: `${(c[key] / total) * 100}%`, background: { ok: 'var(--fill)', warn: 'var(--warn)', info: 'var(--info)' }[tone] || 'var(--ink-4)' }} /></span>
              <span className="tnum mono">{num(c[key])}</span>
            </div>
          ))}
        </div>
      </section>
      <section className="panel panel-pad section">
        <div className="section-head"><span className="label">{say('Automatic sorting')}</span></div>
        <p className="muted">{say('Candidates from past conversations are judged by rules; every decision is kept with its reason and can be undone.')}</p>
        <Facts items={[
          [say('Approved'), num(triage?.counts?.approve || 0)], [say('Not taken'), num(triage?.counts?.dismiss || 0)],
          [say('Joined'), num(triage?.counts?.merged || 0)], [say('Undone'), num(triage?.counts?.undone || 0)],
        ]} />
        <div><Button size="sm" onClick={() => navigate('/hafiza/bekleyen')}>{say('Go to the inbox')}</Button></div>
      </section>
      <section className="panel panel-pad section">
        <div className="section-head"><span className="label">{say('Worth a look')}</span></div>
        {data.issues?.length ? (
          <div className="list">
            {data.issues.slice(0, 12).map((i) => (
              <button key={i.id} type="button" className="item" style={{ gridTemplateColumns: 'minmax(0,1fr)' }} {...opens('record', i.id)}>
                <span className="item-main"><span className="item-title">{i.title}</span><span className="item-sub">{i.issue}</span></span>
              </button>
            ))}
            {data.issues.length > 12 && <p className="muted" style={{ paddingTop: 8 }}>{say('{n} more record[s]. Most were written by hand in Recollie and have no conversation as a source.', { n: data.issues.length - 12 })}</p>}
          </div>
        ) : <p className="ok-line"><CheckCircle2 size={15} />{' '}{say('No valid record without a source.')}</p>}
      </section>
      <section className="panel panel-pad section">
        <div className="section-head"><span className="label">{say('Contradictions')}</span></div>
        {data.contradictions?.length ? data.contradictions.map((r) => (
          <button key={r.id} type="button" className="item" {...opens('record', r.from_id)}>{r.explanation || `${r.from_id} ↔ ${r.to_id}`}</button>
        )) : <p className="ok-line"><CheckCircle2 size={15} />{' '}{say('No contradictions marked.')}</p>}
      </section>
    </div>
  );
}

function Storage() {
  const toast = useToast();
  const { data, error, reload } = useQuery(at.storage);
  const [busy, setBusy] = useState(false);
  if (!data) return error ? <ErrorNotice error={error} onRetry={reload} /> : <Skeleton rows={5} />;
  const items = [
    ...data.databases.map((d) => ({ label: d.label, sub: `${d.name} · ${d.purpose}${d.free_bytes > 50e6 ? ' ' + say('· {free_bytes} free', { free_bytes: bytes(d.free_bytes) }) : ''}`, bytes: d.bytes + d.wal_bytes })),
    ...data.folders.map((f) => ({ label: f.label, sub: f.path.split('\\').slice(-2).join('\\') + (f.files ? ' ' + say('· {files} file[s]', { files: num(f.files) }) : ''), bytes: f.bytes, measuring: f.measuring, legacy: f.temporary })),
    ...data.legacy.map((l) => ({ label: say('Old database (from before the move)'), sub: say('{name} · kept for a while as a check', { name: l.name }), bytes: l.bytes, legacy: true })),
  ].sort((a, b) => b.bytes - a.bytes);
  const max = Math.max(...items.map((i) => i.bytes), 1);
  async function maintain() {
    setBusy(true);
    try {
      const result = await post('/api/v3/maintenance');
      toast(say('Maintenance done{part}', { part: result.revisions_removed ? ' ' + say('· {revisions_removed} old version[s] removed', { revisions_removed: result.revisions_removed }) : '' }));
      reload();
    } catch (e) { toast(e.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <div style={{ display: 'grid', gap: 40 }}>
      <Facts items={[
        [say('Room taken'), bytes(data.total_bytes), say('databases, copies and the built interface')],
        [say('Conversations'), num(data.counts.conversations), say('in the database, compressed')],
        [say('With a copy'), num(data.counts.copies), say('outside the database, completed every hour')],
      ]} />
      <section className="section">
        <div className="section-head"><h2>{say('What takes room')}</h2><span className="spacer" /><Button size="sm" icon={Wrench} busy={busy} onClick={maintain}>{say('Do maintenance')}</Button></div>
        <div className="storage-bars">
          {items.map((item) => (
            <div key={item.label + item.sub} className="storage-row">
              <div className="item-main"><span className="item-title">{item.label}{item.legacy && <Badge tone="warn">{say('For a while')}</Badge>}</span><span className="item-sub">{item.sub}</span></div>
              <span className="meter"><i style={{ width: `${(item.bytes / max) * 100}%`, background: item.legacy ? 'var(--warn)' : undefined }} /></span>
              <span className="tnum mono">{item.measuring ? say('being measured') : bytes(item.bytes)}</span>
            </div>
          ))}
        </div>
      </section>
      <Notice icon={HardDrive}>{say('One copy is kept of each conversation, and another one beside the database. Maintenance runs by itself every hour, drops old reading events and shrinks the database logs.')}</Notice>
    </div>
  );
}

function Sources() {
  const { data, error, reload } = useQuery(at.sources);
  const st = useLive().status || {};
  if (!data) return error ? <ErrorNotice error={error} onRetry={reload} /> : <Skeleton rows={5} />;
  const errors = data.items.filter((s) => s.status === 'error');
  return (
    <div style={{ display: 'grid', gap: 40 }}>
      <Facts items={[
        [say('Source files'), num(st.sources_total || Object.values(data.counts).reduce((s, n) => s + n, 0)), say('files and databases with conversations')],
        [say('Not readable'), num(data?.counts?.error || 0), say('unknown form or broken file')],
        [say('Last news'), st.last_scan ? relative(st.last_scan) : st.running ? say('looking') : '—', st.watching ? say('a conversation is read within seconds of being written') : say('looked at every two minutes')],
      ]} />
      <section className="section">
        <div className="section-head"><h2>{say('Places that are read')}</h2></div>
        <div className="panel list">
          {(data?.roots || []).map((r) => (
            <div key={r.path} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
              <span className="item-main"><span className="item-title mono">{r.path}</span></span>
              <span className="item-meta">{r.exists ? say('{files_considered} file[s] looked at', { files_considered: num(r.files_considered) }) : <Badge tone="warn">{say('Not found')}</Badge>}</span>
            </div>
          ))}
        </div>
      </section>
      {errors.length > 0 && (
        <section className="section">
          <div className="section-head"><h2>{say('Sources that could not be read')}</h2><span className="count">{errors.length}</span></div>
          <div className="panel list">
            {errors.slice(0, 50).map((s) => (
              <div key={s.path} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr)' }}>
                <span className="item-main"><span className="item-title mono" style={{ fontSize: 12.5 }}>{s.path}</span><span className="item-sub" style={{ whiteSpace: 'normal' }}>{s.error}</span></span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
