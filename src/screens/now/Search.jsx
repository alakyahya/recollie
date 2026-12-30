import { lower, say } from '../../lib/lang.js';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { Link, navigate, setParams, useLocation } from '../../lib/router.js';
import { dayKey, plain, shortDate, titleIsText } from '../../lib/format.js';
import { projectName } from '../../lib/labels.js';
import { useDebounced, useToast } from '../../ui/index.jsx';
import { openComposer, openPanel } from '../../shell/ui-state.js';
import { effectiveTheme, setPrefs, usePrefs } from '../../shell/prefs.js';

const KIND = { record: say('From the memory'), project: say('Project'), task: say('Task'), person: say('Person'), journal: say('Note of a day'), conversation: say('Conversation'), file: say('File') };
const folderOf = (path) => path.split(/[\\/]/).slice(-4, -1).join(' › ');

/** Where a hit leads: an address, or a panel beside the page. */
function leads(item) {
  if (item.kind === 'project') return { to: `/projeler/${item.id}` };
  if (item.kind === 'journal') return { to: `/gun/${item.event_date || dayKey()}` };
  if (item.kind === 'conversation') return { to: `/arsiv/konusma/${item.conversation}?tur=${item.turn}` };
  return { panel: [item.kind, item.id] };
}
const about = (item) => (item.kind === 'file' ? folderOf(item.path) : [item.kind !== 'project' && item.project && projectName(item.project), item.agent, item.created && shortDate(item.created),
  item.matches > 1 && say('in {matches} message[s]', { matches: item.matches })].filter(Boolean).join(', '));

function useCommands() {
  const toast = useToast();
  const { theme } = usePrefs();
  return useMemo(() => {
    const dark = effectiveTheme(theme) === 'dark';
    return [
      { label: say('New record'), run: () => openComposer('record') }, { label: say('New task'), run: () => openComposer('task') }, { label: say('New project'), run: () => openComposer('project') },
      { label: say('New person'), run: () => openComposer('person') }, { label: say('Note for today'), run: () => openComposer('journal') },
      { label: say('Today, message by message'), run: () => navigate(`/gun/${dayKey()}`) }, { label: say('All tasks'), run: () => navigate('/projeler/isler') },
      { label: say('All conversations'), run: () => navigate('/arsiv') }, { label: say('Files'), run: () => navigate('/arsiv/dosyalar') }, { label: say('People'), run: () => navigate('/arsiv/kisiler') },
      { label: say('Archived things'), run: () => navigate('/arsiv/arsivlenenler') }, { label: say('Atlas of relations'), run: () => navigate('/hafiza/atlas') },
      { label: say('Steward'), run: () => navigate('/sistem/kahya') }, { label: say('Storage'), run: () => navigate('/sistem/depolama') }, { label: say('Memory health'), run: () => navigate('/sistem/saglik') },
      { label: dark ? say('Switch to light') : say('Switch to dark'), run: () => setPrefs({ theme: dark ? 'light' : 'dark' }) },
      { label: say('Sort the questions again'), run: async () => {
        const r = await post('/api/v3/triage/run');
        toast(r.pending ? say('{pending} new candidate[s] sorted', { pending: r.pending }) : say('No new candidates to sort'));
      } },
    ];
  }, [theme, toast]);
}

/** One field for everything: what is known, what was said, what stands in the files, and where things are in Recollie. */
export function SearchPage() {
  const toast = useToast();
  const { search } = useLocation();
  const [text, setText] = useState(search.get('q') || '');
  const [active, setActive] = useState(0);
  const field = useRef(null), list = useRef(null);
  const q = useDebounced(text.trim(), 120);
  const { data, refreshing } = useQuery(q.length > 1 ? at.search(q) : null);
  const commands = useCommands();
  useEffect(() => { field.current?.focus({ preventScroll: true }); }, []);
  useEffect(() => { setActive(0); setParams({ q }); }, [q]);
  useEffect(() => { list.current?.querySelector('[data-active="true"]')?.scrollIntoView({ block: 'nearest' }); }, [active]);
  const hits = q.length > 1 ? data?.items || [] : [];
  const places = commands.filter((c) => !text.trim() || lower(c.label).includes(lower(text.trim())));
  const [best, ...rest] = hits;
  const go = (item) => { const { to, panel } = leads(item); if (to) navigate(to); else openPanel(...panel); };
  const run = async (command) => { try { await command.run(); } catch (error) { toast(error.message, { tone: 'error' }); } };
  function onKey(event) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (step) { event.preventDefault(); setActive((a) => Math.max(0, Math.min(hits.length - 1, a + step))); }
    if (event.key === 'Enter') { event.preventDefault(); if (hits[active]) go(hits[active]); else if (places[0] && text.trim()) run(places[0]); }
  }
  return (
    <div className="page search-page">
      <header>
        <h1><label htmlFor="search">{say('What are you looking for?')}</label></h1>
        <input ref={field} id="search" type="search" className="input" autoComplete="off" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={onKey}
          placeholder={say('A word, a decision, a file')} aria-busy={refreshing} />
      </header>
      <div ref={list} className="search-hits" aria-live="polite">
        {best && (
          <Hit item={best} active={active === 0} className="dark-card on-dark best">
            <small className="mark">{KIND[best.kind]}{about(best) && `, ${about(best)}`}</small>
            <h2>{plain(best.title)}</h2>
            {best.preview && !titleIsText(best.title, best.preview) && <p className="quote">{plain(best.preview)}</p>}
          </Hit>
        )}
        {rest.map((item, i) => (
          <Hit key={`${item.kind}:${item.id || item.conversation}:${item.turn ?? ''}`} item={item} active={active === i + 1} className="search-row">
            <small>{KIND[item.kind]}</small>
            <span><strong>{plain(item.title)}</strong>{item.preview && !titleIsText(item.title, item.preview) && <span className="clamp-2">{plain(item.preview)}</span>}<small>{about(item)}</small></span>
          </Hit>
        ))}
        {q.length > 1 && data && !refreshing && !hits.length && <p className="search-none"><strong>{say('“{q}” is nowhere to be found.', { q })}</strong><br />{say('Try a shorter word. The endings of words do not matter.')}</p>}
      </div>
      {places.length > 0 && (
        <section className="section">
          <div className="section-head"><h2>{say('Go to or make')}</h2></div>
          <div className="chips">{places.map((c) => <button key={c.label} type="button" className="chip" onClick={() => run(c)}>{c.label}</button>)}</div>
        </section>
      )}
    </div>
  );
}

function Hit({ item, active, className, children }) {
  const { to, panel } = leads(item);
  const rest = { className, 'data-active': active };
  return to ? <Link to={to} {...rest}>{children}</Link> : <button type="button" onClick={() => openPanel(...panel)} {...rest}>{children}</button>;
}
