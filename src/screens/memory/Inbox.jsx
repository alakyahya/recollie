import { say } from '../../lib/lang.js';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Check, X, ArrowDown, Pencil, RefreshCw, Undo2, ExternalLink } from 'lucide-react';
import { useQuery, reload, setQueryData, warm } from '../../lib/store.js';
import { api, patch, post } from '../../lib/api.js';
import { at, INBOX } from '../../lib/data.js';
import { Link } from '../../lib/router.js';
import { kindLabel, KIND_OPTIONS, kindValue, projectName } from '../../lib/labels.js';
import { num, relative } from '../../lib/format.js';
import { Button, Agent, Empty, Skeleton, ErrorNotice, Kbd, useToast, Segmented, Facts } from '../../ui/index.jsx';
import { openPanel, opens } from '../../shell/ui-state.js';

export function Inbox() {
  const toast = useToast();
  const queue = useQuery(INBOX);
  const items = useMemo(() => [...(queue.data?.items || [])].sort((a, b) => (b.triage?.score ?? 0) - (a.triage?.score ?? 0)), [queue.data]);
  const [index, setIndex] = useState(0);
  const [kind, setKind] = useState(null);
  const listRef = useRef(null);
  const current = items[Math.min(index, items.length - 1)];
  const detail = useQuery(current ? at.record(current.id) : null, { keepPrevious: false });
  useEffect(() => { warm(items.slice(index + 1, index + 4).map((r) => at.record(r.id))); }, [items, index]); // the next ones are there at a key press

  useEffect(() => { setKind(null); }, [current?.id]);
  useEffect(() => {
    listRef.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' });
  }, [index]);

  async function decide(record, verdict) {
    const fresh = detail.data?.id === record.id ? detail.data : record;
    // Remove from the queue right away; the server write follows.
    setQueryData(INBOX, (data) => ({ ...data, items: data.items.filter((r) => r.id !== record.id), total: data.total - 1 }));
    try {
      if (verdict === 'approve') {
        await patch(`/api/notes/${encodeURIComponent(record.id)}`, { status: 'Geçerli', kind: kind || kindValue(fresh.kind), triage_locked: true, expectedRevision: fresh.revision });
        toast(say('Approved · your agents know this from now on'), { action: { label: say('Undo'), run: () => revert(record.id) } });
      } else {
        await patch(`/api/notes/${encodeURIComponent(record.id)}`, { excluded_curation: true, exclude_reason: say('The person did not take this into lasting memory.'), triage_locked: true, expectedRevision: fresh.revision });
        toast(say('Not taken into memory · its source stays in the archive'), { action: { label: say('Undo'), run: () => revert(record.id) } });
      }
    } catch (error) {
      toast(error.message, { tone: 'error' });
      reload(INBOX);
    }
  }
  async function revert(id) {
    const fresh = await api(at.record(id));
    await patch(`/api/notes/${encodeURIComponent(id)}`, { status: 'İncelemede', excluded_curation: false, exclude_reason: '', expectedRevision: fresh.revision });
  }

  useEffect(() => {
    const onKey = (event) => {
      if (event.target.closest('input, textarea, select, [contenteditable], dialog') || event.ctrlKey || event.metaKey || event.altKey) return;
      if (!current) return;
      const key = event.key.toLowerCase();
      if (key === 'j' || event.key === 'ArrowDown') { event.preventDefault(); setIndex((i) => Math.min(i + 1, items.length - 1)); }
      else if (key === 'k' || event.key === 'ArrowUp') { event.preventDefault(); setIndex((i) => Math.max(i - 1, 0)); }
      else if (key === 'a') { event.preventDefault(); decide(current, 'approve'); }
      else if (key === 'r') { event.preventDefault(); decide(current, 'reject'); }
      else if (key === 'e') { event.preventDefault(); openPanel('record', current.id); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  return (
    <div style={{ display: 'grid', gap: 40 }}>
      <TriageSummary remaining={queue.data?.total ?? items.length} />
      <ErrorNotice error={queue.error} onRetry={queue.reload} />
      {queue.loading ? <Skeleton rows={6} /> : !items.length ? (
        <Empty center title={say('The inbox is empty')}>{say('No record is waiting for you. Candidates from new conversations are sorted automatically first; only the unclear ones come here.')}</Empty>
      ) : (
        <div className="inbox">
          <div className="inbox-list panel" ref={listRef} role="listbox" aria-label={say('Records to review')}>
            {items.map((item, i) => (
              <button key={item.id} type="button" role="option" aria-selected={item.id === current?.id} className="inbox-item" onClick={() => setIndex(i)}>
                <span className="inbox-item-top">
                  <span>{kindLabel(item.kind)}</span>
                  <Agent name={item.agent} />
                  <span className="inbox-item-project">{projectName(item.project)}</span>
                </span>
                <span className="inbox-item-title">{item.title}</span>
                {item.triage?.score !== undefined && <span className="likelihood" title={say('How likely it is to last (sorting score)')}><i style={{ width: `${Math.min(100, item.triage.score)}%` }} /></span>}
              </button>
            ))}
          </div>
          <div className="inbox-detail panel panel-pad">
            {current && (
              <>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                  <span className="label">{index + 1} / {items.length}</span>
                  <span className="muted" style={{ fontSize: 12 }}>{projectName(current.project)}</span>
                  <span className="rid" style={{ marginLeft: 'auto' }}>{relative(current.createdAt)}</span>
                </div>
                <h2 className="inbox-title">{current.title}</h2>
                {current.triage?.reason && <p className="why">{current.triage.reason}</p>}
                {detail.data?.sources?.slice(0, 2).map((s, i) => (
                  <figure key={i} data-agent={({ Claude: 'claude', Codex: 'codex', Hermes: 'hermes', Antigravity: 'antigravity', Ollama: 'ollama', Gemini: 'gemini' })[s.agent] || 'other'}>
                    <blockquote className="quote">{s.quote || detail.data.body}</blockquote>
                    <figcaption className="quote-meta">
                      <Agent name={s.agent} /> {s.conversation_title && <span>{s.conversation_title.slice(0, 70)}</span>}
                      {s.conversation && <Link className="link" to={`/arsiv/konusma/${s.conversation}?tur=${s.turn ?? 0}`}><ExternalLink size={11} />{' '}{say('Read it in context')}</Link>}
                    </figcaption>
                  </figure>
                ))}
                {!detail.data?.sources?.length && detail.data && <blockquote className="quote">{detail.data.body}</blockquote>}
                {detail.data?.sources_total > 1 && <p className="muted" style={{ fontSize: 12 }}>{say('This was said in {sources_total} separate places.', { sources_total: num(detail.data.sources_total) })}</p>}
                <div className="field">
                  <span>{say('If you approve it, as which kind?')}</span>
                  <Segmented label={say('Kind')} value={kind || kindValue(current.kind)} onChange={setKind} items={KIND_OPTIONS.slice(0, 5).map((k) => ({ value: k, label: kindLabel(k) }))} />
                </div>
                <div className="inbox-actions">
                  <Button variant="primary" icon={Check} onClick={() => decide(current, 'approve')}>{say('Approve {part}', { part: <Kbd>A</Kbd> })}</Button>
                  <Button icon={X} onClick={() => decide(current, 'reject')}>{say('Leave it out {part}', { part: <Kbd>R</Kbd> })}</Button>
                  <Button variant="quiet" icon={Pencil} {...opens('record', current.id)}>{say('Edit {part}', { part: <Kbd>E</Kbd> })}</Button>
                  <Button variant="quiet" icon={ArrowDown} onClick={() => setIndex((i) => Math.min(i + 1, items.length - 1))}>{say('Later {part}', { part: <Kbd>J</Kbd> })}</Button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
      <AutoDecisions />
    </div>
  );
}

function TriageSummary({ remaining }) {
  const toast = useToast();
  const { data } = useQuery(at.triage(1));
  const c = data?.counts || {};
  const auto = (c.approve || 0) + (c.dismiss || 0) + (c.merged || 0);
  const [busy, setBusy] = useState(false);
  async function rerun() {
    setBusy(true);
    try {
      const r = await post('/api/v3/triage/run');
      toast(r.pending ? say('{pending} new candidate[s] sorted', { pending: r.pending }) : say('No new candidates to sort'));
    } catch (e) { toast(e.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <div className="triage-band">
      <div className="triage-copy">
        <div>
          <strong>{auto ? say('Recollie sorted {auto} candidate[s] itself.', { auto: num(auto) }) : say('New candidates are sorted automatically first.')}</strong>
          <p className="muted">{say('It drops one-time instructions, questions and agent logs from past conversations and approves your short, lasting rules. Only the unclear ones are left for you, and every decision can be undone.')}</p>
        </div>
      </div>
      <Facts items={[
        [say('Left to you'), num(remaining)], [say('Approved'), num(c.approve || 0)],
        [say('Not taken into memory'), num(c.dismiss || 0)], [say('Joined'), num(c.merged || 0)],
      ]} />
      <div><Button size="sm" icon={RefreshCw} busy={busy} onClick={rerun}>{say('Sort again')}</Button></div>
    </div>
  );
}

function AutoDecisions() {
  const toast = useToast();
  const [filter, setFilter] = useState('approve');
  const { data } = useQuery(at.triage(300));
  const items = (data?.items || []).filter((i) => i.triage.verdict === filter);
  const [show, setShow] = useState(12);
  async function undo(item) {
    try {
      await post(`/api/v3/records/${encodeURIComponent(item.id)}/triage-undo`, { expectedRevision: item.revision });
      toast(say('Back in the inbox'));
    } catch (e) { toast(e.message, { tone: 'error' }); }
  }
  if (!data?.items?.length) return null;
  return (
    <section className="section">
      <div className="section-head">
        <h2>{say('Automatic decisions')}</h2><span className="spacer" />
        <Segmented label={say('Kind of decision')} value={filter} onChange={(v) => { setFilter(v); setShow(12); }} items={[
          { value: 'approve', label: say('Approved {approve}', { approve: data.counts.approve || 0 }) },
          { value: 'dismiss', label: say('Left out {dismiss}', { dismiss: data.counts.dismiss || 0 }) },
          { value: 'merged', label: say('Joined {merged}', { merged: data.counts.merged || 0 }) },
        ]} />
      </div>
      <div className="panel list">
        {items.slice(0, show).map((item) => (
          <div key={item.id} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
            <button type="button" className="item-main" style={{ textAlign: 'left' }} {...opens('record', item.id)}>
              <span className="item-title">{item.title}</span>
              <span className="item-sub">{projectName(item.project)} · {item.triage.reason}</span>
            </button>
            {filter !== 'merged' && <Button size="sm" variant="quiet" icon={Undo2} onClick={() => undo(item)}>{say('Undo')}</Button>}
          </div>
        ))}
      </div>
      {items.length > show && <div><Button size="sm" onClick={() => setShow((s) => s + 30)}>{say('Show {n} more', { n: items.length - show })}</Button></div>}
    </section>
  );
}
