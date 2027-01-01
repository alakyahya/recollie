import { lower, say } from '../../lib/lang.js';
import React, { useMemo, useState } from 'react';
import { useQuery } from '../../lib/store.js';
import { at, KNOWN } from '../../lib/data.js';
import { Link } from '../../lib/router.js';
import { num, plain, relative } from '../../lib/format.js';
import { kindLabel, projectName } from '../../lib/labels.js';
import { Button, ErrorNotice, Skeleton, useToast } from '../../ui/index.jsx';
import { openPanel } from '../../shell/ui-state.js';
import { holdsIn, leaveOut, teach } from './actions.js';

const FIRST = 6;

/** What the agents know: every record in force, who was given it and when. */
export function Known() {
  const { data, loading, error, reload } = useQuery(KNOWN);
  const { data: read } = useQuery(at.readers);
  const { data: settings } = useQuery(at.settings);
  const { data: overview } = useQuery(at.overview);
  const [eyes, setEyes] = useState('');
  const [text, setText] = useState('');
  const [chosen, setChosen] = useState(null);
  const readers = read?.readers || {};
  const agents = useMemo(() => {
    const connected = (settings?.agents || []).filter((a) => a.read && a.installed && a.id !== 'ollama').map((a) => a.name);
    return [...new Set([...connected, ...(read?.agents || [])])];
  }, [settings, read]);
  const items = data?.items || [];
  const groups = useMemo(() => {
    const wanted = lower(text.trim()), map = new Map();
    for (const r of items) {
      if (wanted && !lower(`${r.title} ${r.excerpt} ${r.project}`).includes(wanted)) continue;
      map.set(r.project, [...(map.get(r.project) || []), r]);
    }
    return [...map].sort(([a], [b]) => (b === 'Genel') - (a === 'Genel'));  // the rest keeps the order of what changed last
  }, [items, text]);
  const current = items.find((r) => r.id === chosen) || groups[0]?.[1][0];
  const review = overview?.counts?.review;
  const given = eyes && items.filter((r) => readers[r.id]?.[eyes]).length;
  function pick(id) {
    if (matchMedia('(max-width: 1040px)').matches) openPanel('record', id);
    else setChosen(id);
  }
  return (
    <div className="page known">
      <header className="page-head"><h1>{say('What your agents know')}</h1></header>
      <Teach />
      {review > 0 && <Link to="/hafiza/bekleyen" className="ask-line"><strong>{say('{n} question[s] wait for your answer', { n: num(review) })}</strong><span>{say('Recollie was not sure about them.')}</span></Link>}
      <div className="known-tools">
        <span className="label" id="eyes">{say('Through whose eyes?')}</span>
        <div className="chips" role="group" aria-labelledby="eyes">
          {['', ...agents].map((name) => <button key={name} type="button" className="chip" aria-pressed={eyes === name} onClick={() => setEyes(name)}>{name || say('All')}</button>)}
        </div>
        <input className="input" type="search" placeholder={say('Find in the memory')} aria-label={say('Find in the memory')} value={text} onChange={(e) => setText(e.target.value)} />
      </div>
      {eyes && data && <p className="known-line" aria-live="polite">{say('{agent} was given {n} of {total} so far. The rest follows as soon as it matters for what it works on.', { agent: eyes, n: num(given), total: num(items.length) })}</p>}
      <ErrorNotice error={error} onRetry={reload} />
      {loading ? <Skeleton rows={8} /> : (
        <div className="known-grid">
          <div className="known-groups">
            {groups.map(([name, records]) => <Group key={name} name={name} records={records} readers={readers} eyes={eyes} current={current?.id} onPick={pick} all={Boolean(text.trim())} />)}
            {!groups.length && <p className="row-empty">{text ? say('Nothing in the memory has “{text}” in it.', { text }) : say('Your agents know nothing yet. Teach them the first thing above.')}</p>}
            <p className="known-more"><Link to="/hafiza/kayitlar" className="link">{say('All records, also drafts and old ones')}</Link><Link to="/hafiza/hatirlatma" className="link">{say('What came by itself, and whether it helped')}</Link><Link to="/atlas" className="link">{say('How they hang together')}</Link></p>
          </div>
          {current && <Detail key={current.id} record={current} read={readers[current.id] || {}} agents={agents} />}
        </div>
      )}
    </div>
  );
}

function Teach() {
  const toast = useToast();
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  async function save(event) {
    event.preventDefault();
    if (!draft.trim()) return;
    setBusy(true);
    try {
      await teach(draft.trim());
      setDraft('');
      toast(say('Your agents know this from now on'));
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <form className="teach" onSubmit={save}>
      <input className="input" id="teach" aria-label={say('Teach your agents something')} placeholder={say('Teach all of them something: “Write comments in English”')} value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={400} />
      <Button type="submit" variant="primary" size="lg" busy={busy}>{say('Teach')}</Button>
    </form>
  );
}

function Group({ name, records, readers, eyes, current, onPick, all }) {
  const [open, setOpen] = useState(false);
  const shown = open || all ? records : records.slice(0, FIRST);
  const state = (id) => {
    const who = readers[id] || {};
    if (eyes) return who[eyes] ? [say('given {when}', { when: relative(who[eyes]) }), true] : [say('not given yet'), false];
    const n = Object.keys(who).length;
    return n ? [say('{n} agent[s] read it', { n }), true] : [say('not read yet'), false];
  };
  return (
    <section>
      <h2>{name === 'Genel' ? say('In every project') : name}{records.length > FIRST && <small>{num(records.length)}</small>}</h2>
      {shown.map((r) => {
        const [words, was] = state(r.id);
        return <button key={r.id} type="button" className="known-row" aria-pressed={current === r.id} onClick={() => onPick(r.id)}><strong>{plain(r.title)}</strong><small data-read={was}>{words}</small></button>;
      })}
      {shown.length < records.length && <button type="button" className="text-button" onClick={() => setOpen(true)}>{say('Show {n} more', { n: num(records.length - shown.length) })}</button>}
    </section>
  );
}

function Detail({ record, read, agents }) {
  const toast = useToast();
  const { data } = useQuery(at.record(record.id), { keepPrevious: false });
  const { data: projects } = useQuery(at.projects);
  const source = data?.sources?.find((s) => s.quote) || data?.sources?.[0];
  const text = plain(source?.quote || data?.body || '');
  const names = [...new Set([record.project, ...(projects?.items || []).map((p) => p.title)])].filter((name) => name !== 'Genel');
  return (
    <section className="dark-card known-detail on-dark" aria-label={say('The chosen record')}>
      <h2>{plain(record.title)}</h2>
      <div>
        <small className="mark">{[kindLabel(record.kind), source?.agent || record.agent, relative(record.createdAt)].filter(Boolean).join(', ')}</small>
        {text && text !== plain(record.title) && <p className="quote">{text.slice(0, 420)}{text.length > 420 ? '…' : ''}</p>}
        {source?.conversation && <Link to={`/arsiv/konusma/${source.conversation}?tur=${source.turn ?? 0}`} className="card-link">{say('Show it in the conversation')}</Link>}
      </div>
      <dl className="who-read">
        {agents.map((name) => <div key={name}><dt>{name}</dt><dd data-read={Boolean(read[name])}>{read[name] ? say('given {when}', { when: relative(read[name]) }) : say('is given it when it matters')}</dd></div>)}
      </dl>
      <label className="field"><span>{say('Where does it hold?')}</span>
        <select className="select" value={record.project} disabled={!data} onChange={(e) => holdsIn(data, e.target.value, toast)}>
          <option value="Genel">{say('In every project')}</option>
          {names.map((name) => <option key={name} value={name}>{projectName(name)}</option>)}
        </select>
      </label>
      <div className="go-on">
        <button type="button" className="btn btn-lg btn-amber" onClick={() => openPanel('record', record.id)}>{say('Correct it')}</button>
        <button type="button" className="btn btn-lg btn-ghost" disabled={!data} onClick={() => leaveOut(data, toast)}>{say('Forget it')}</button>
      </div>
    </section>
  );
}
