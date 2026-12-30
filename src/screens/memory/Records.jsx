import { say } from '../../lib/lang.js';
import React, { useEffect, useState } from 'react';
import { Search, List, Table2, Pin, FileText } from 'lucide-react';
import { useQuery } from '../../lib/store.js';
import { at, recordFilters } from '../../lib/data.js';
import { useLocation, setParams } from '../../lib/router.js';
import { kindLabel, LIFECYCLE, statusLabel, projectName } from '../../lib/labels.js';
import { num, plain, relative, shortId, titleIsText } from '../../lib/format.js';
import { Chip, Segmented, StatusBadge, Agent, Empty, Skeleton, ErrorNotice, Button, useDebounced } from '../../ui/index.jsx';
import { opens } from '../../shell/ui-state.js';

const STATUS_CHIPS = [['', say('All')], ...['Geçerli', 'İncelemede', 'Taslak'].map((status) => [status, statusLabel(status)])];

export function Records() {
  const location = useLocation();
  const p = location.search;
  const filters = recordFilters(p);
  const view = p.get('gorunum') || 'list';
  const [text, setText] = useState(filters.q);
  const q = useDebounced(text, 250);
  useEffect(() => { if (q !== filters.q) setParams({ q }); }, [q]); // eslint-disable-line
  const [limit, setLimit] = useState(60);
  const { data, loading, error, reload, refreshing } = useQuery(at.records({ ...filters, limit }));
  const facets = data?.facets || {};
  const panel = p.get('panel');
  const kinds = Object.entries(facets.kind || {}).reduce((acc, [k, n]) => { const label = kindLabel(k); acc[label] = acc[label] || { n: 0, raw: k }; acc[label].n += n; return acc; }, {});
  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div className="toolbar">
        <div className="search-input" style={{ flex: '1 1 260px', maxWidth: 420 }}>
          <Search aria-hidden="true" />
          <input className="input" id="records-search" placeholder={say('Search in records')} value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <select className="select" style={{ width: 190 }} aria-label={say('Project')} value={filters.project} onChange={(e) => setParams({ proje: e.target.value })}>
          <option value="">{say('All projects')}</option>
          {Object.entries(facets.project || {}).sort((a, b) => b[1] - a[1]).map(([name, n]) => <option key={name} value={name}>{projectName(name)} ({n})</option>)}
        </select>
        <select className="select" style={{ width: 170 }} aria-label={say('Life cycle')} value={filters.lifecycle} onChange={(e) => setParams({ yasam: e.target.value === 'current' ? null : e.target.value })}>
          {Object.entries(LIFECYCLE).map(([k, v]) => <option key={k} value={k}>{v}{facets.lifecycle?.[k] !== undefined ? ` (${facets.lifecycle[k]})` : ''}</option>)}
        </select>
        <Segmented label={say('View')} value={view} onChange={(v) => setParams({ gorunum: v === 'list' ? null : v })} items={[{ value: 'list', label: say('List'), icon: List }, { value: 'table', label: say('Table'), icon: Table2 }]} />
      </div>
      <div className="chips">
        {STATUS_CHIPS.map(([value, label]) => <Chip key={label} pressed={filters.status === value} count={value ? facets.status?.[value] || 0 : undefined} onClick={() => setParams({ durum: value })}>{label}</Chip>)}
        <span className="chip-sep" aria-hidden="true" />
        {Object.entries(kinds).map(([label, { n, raw }]) => <Chip key={label} pressed={filters.kind === raw} count={n} onClick={() => setParams({ tur: filters.kind === raw ? '' : raw })}>{label}</Chip>)}
        <Chip pressed={filters.pinned} onClick={() => setParams({ sabit: filters.pinned ? null : '1' })}><Pin size={12} />{' '}{say('Pinned')}</Chip>
      </div>
      <ErrorNotice error={error} onRetry={reload} />
      <div className="result-line"><span className="count">{loading ? say('Loading…') : say('{total} record[s]', { total: num(data?.total || 0) })}</span>{refreshing && !loading && <span className="spinner" />}
        <select className="select" style={{ width: 180, marginLeft: 'auto' }} aria-label={say('Order')} value={filters.sort} onChange={(e) => setParams({ sirala: e.target.value === 'updated' ? null : e.target.value })}>
          <option value="updated">{say('Last updated')}</option><option value="created">{say('Last added')}</option><option value="title">{say('By title')}</option>
        </select>
      </div>
      {loading ? <Skeleton rows={8} /> : !data?.items?.length ? (
        <Empty center icon={FileText} title={say('No records with these filters')}>{say('Try fewer filters or another word.')}</Empty>
      ) : view === 'table' ? (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>{say('Title')}</th><th>{say('Kind')}</th><th>{say('Status')}</th><th>{say('Project')}</th><th>{say('Source')}</th><th className="num">{say('Evidence')}</th><th>{say('Updated')}</th></tr></thead>
            <tbody>
              {data.items.map((r) => (
                <tr key={r.id} {...opens('record', r.id)} aria-selected={panel === `record:${r.id}`}>
                  <td style={{ maxWidth: 380 }}><div className="item-title">{r.pinned && <Pin size={11} />} {r.title}</div></td>
                  <td>{kindLabel(r.kind)}</td><td><StatusBadge status={r.status} /></td><td>{projectName(r.project)}</td>
                  <td><Agent name={r.agent} /></td><td className="num">{r.sources_total}</td><td className="muted">{relative(r.updatedAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="panel list record-list">
          {data.items.map((r) => (
            <button key={r.id} type="button" className="item record-row" aria-selected={panel === `record:${r.id}`} {...opens('record', r.id)}>
              <span className="item-main">
                <span className="record-row-top">
                  <span className="item-title clamp-2">{r.pinned && <Pin size={12} className="pin-icon" />}{plain(titleIsText(r.title, r.excerpt) ? r.excerpt : r.title)}</span>
                </span>
                {!titleIsText(r.title, r.excerpt) && <span className="item-sub clamp-2">{plain(r.excerpt)}</span>}
                <span className="record-row-meta">
                  {r.status !== 'Geçerli' && <StatusBadge status={r.status} />}
                  <span>{kindLabel(r.kind)}</span>
                  {r.reviewed_by === 'auto_triage' && <span>{say('approved automatically')}</span>}
                  <span>{projectName(r.project)}</span>
                  {r.agent && <Agent name={r.agent} />}
                  {r.sources_total > 0 && <span>{say('{sources_total} source[s]', { sources_total: r.sources_total })}</span>}
                  <span className="rid">{shortId(r.id)}</span>
                </span>
              </span>
              <span className="item-meta">{relative(r.updatedAt)}</span>
            </button>
          ))}
        </div>
      )}
      {data && data.total > data.items.length && <div><Button onClick={() => setLimit((l) => Math.min(1000, l * 2 + 30))} disabled={limit >= 1000}>{limit >= 1000 ? say('Narrow the search to see more') : say('Load {total} more record[s]', { total: num(data.total - data.items.length) })}</Button></div>}
    </div>
  );
}
