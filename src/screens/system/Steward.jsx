import React, { useState } from 'react';
import { Play, Undo2, Bot, KeyRound, Brush } from 'lucide-react';
import { LOCALE, say } from '../../lib/lang.js';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { relative, until, num, fullDate } from '../../lib/format.js';
import { Button, ConfirmButton, Badge, Empty, Skeleton, Segmented, Field, useToast } from '../../ui/index.jsx';
import { openPanel } from '../../shell/ui-state.js';
import { Link, navigate } from '../../lib/router.js';

const JOB = { inbox: say('Inbox'), projects: say('Project card'), duplicates: say('Repeated'), list: say('Project list'), contradictions: say('Contradictions'), ties: say('Connections of the atlas'), tasks: say('Tasks'), covers: say('Project covers'), week: say('The week') };
const ACTION = {
  approve: { label: say('Approved'), tone: 'ok' },
  dismiss: { label: say('Did not take in'), tone: '' },
  merge: { label: say('Joined'), tone: 'info' },
  replace: { label: say('Replaced'), tone: 'info' },
  fill_project: { label: say('Filled in the card'), tone: 'stamp' },
  rename_project: { label: say('Renamed'), tone: 'stamp' },
  merge_project: { label: say('Joined'), tone: 'info' },
  task_new: { label: say('Wrote it down'), tone: 'ok' },
  task_move: { label: say('Moved it on'), tone: 'info' },
  cover: { label: say('Put a cover on it'), tone: 'stamp' },
  drop_project: { label: say('Taken off the list'), tone: '' },
};
const aboutProject = (action) => action.job === 'projects' || action.job === 'list';

const OFTEN = { 1: say('Every hour'), 3: say('Every 3 hours'), 6: say('Every 6 hours'), 12: say('Every 12 hours'), 24: say('Once a day'), 72: say('Every 3 days'), 168: say('Once a week') };

/** How often the background work is done; from once a day on also at what time. */
export function HowOften({ state }) {
  const toast = useToast();
  const change = async (chosen) => { try { await post('/api/steward/settings', chosen); } catch (error) { toast(error.message, { tone: 'error' }); } };
  return (
    <span className="how-often">
      <select className="select" aria-label={say('How often')} value={state.auto ? state.hours : 'hand'} onChange={(e) => change(e.target.value === 'hand' ? { auto: false } : { auto: true, hours: Number(e.target.value) })}>
        {state.every.map((hours) => <option key={hours} value={hours}>{OFTEN[hours]}</option>)}
        <option value="hand">{say('Only by hand')}</option>
      </select>
      {state.auto && state.hours >= 24 && (
        <select className="select" aria-label={say('At what time')} value={state.at ?? ''} onChange={(e) => change({ at: e.target.value === '' ? null : Number(e.target.value) })}>
          <option value="">{say('At any time')}</option>
          {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour}>{`${String(hour).padStart(2, '0')}:00`}</option>)}
        </select>
      )}
    </span>
  );
}

/** Starts all of it now: the new conversations find their projects, then the memory is put in order. */
export async function workNow() {
  await post(at.projectReading);
  await post('/api/steward/run');
}

/** Kâhya: the background agent that decides, merges and fills in, with an undo for every action. */
export function Steward() {
  const toast = useToast();
  const { data, loading } = useQuery(at.steward);
  const [filter, setFilter] = useState('all');
  if (loading || !data) return <Skeleton rows={6} />;
  const state = data.state;
  const actions = data.actions.filter((a) => filter === 'all' || a.job === filter || (filter === 'projects' && aboutProject(a)));
  async function run() {
    try {
      await workNow();
      toast(say('The steward has started'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  async function undo(action) {
    try {
      await post(`/api/steward/actions/${action.id}/undo`);
      toast(say('Undone'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  return (
    <div style={{ display: 'grid', gap: 40 }}>
      <section className="steward-hero panel panel-pad">
        <div style={{ display: 'grid', gap: 8, minWidth: 0 }}>
          <h2>{say('Steward')}{' '}{state.running ? <Badge tone="stamp" dot>{JOB[state.job] || say('at work')}</Badge> : state.auto ? <Badge tone="ok" dot>{say('Switched on')}</Badge> : <Badge>{say('By hand')}</Badge>}</h2>
          <p style={{ maxWidth: '70ch' }}>{say('Reads new conversations, connects them to their projects and keeps the list of projects and their cards current. It also decides about unclear records in the inbox and joins those that repeat a decision, and when a newer decision clearly replaces an older one, the newer one holds. It does not touch what you wrote; everything it does is listed below with its reason and can be undone with one click.')}</p>
          <span className="muted">
            {say('{part}{part2}. Model: {model}. You choose who does this work in {link}.', { part: state.last_run ? say('Last run {last_run}', { last_run: relative(state.last_run) }) : say('Has not run yet'), part2: state.auto && state.next_run ? say(', next {next_run}', { next_run: until(state.next_run) }) : '', model: state.model === 'none' ? say('Nobody') : state.model, link: <Link to="/ayarlar" className="link">{say('the settings')}</Link> })}</span>
          {state.last_error && <span className="day-art-error">{state.last_error}</span>}
        </div>
        <div className="steward-actions">
          <Button variant="primary" icon={Play} busy={state.running} onClick={run}>{say('Run now')}</Button>
          <HowOften state={state} />
        </div>
      </section>
      <section className="section">
        <div className="section-head">
          <h2>{say('Steward\'s log')}</h2><span className="spacer" />
          <Segmented label={say('Kind of work')} value={filter} onChange={setFilter} items={[{ value: 'all', label: say('All') }, { value: 'inbox', label: say('Decisions') }, { value: 'duplicates', label: say('Repeats') }, { value: 'contradictions', label: say('Contradictions') }, { value: 'projects', label: say('Projects') }]} />
        </div>
        {actions.length ? (
          <div className="panel list">
            {actions.map((a) => {
              const info = ACTION[a.action] || { label: a.action, tone: '' };
              return (
                <div key={a.id} className="item steward-row" data-undone={Boolean(a.undone_at)}>
                  <button type="button" className="item-main" style={{ textAlign: 'left' }} onClick={() => (aboutProject(a) ? navigate(`/projeler/${a.target_id}`) : openPanel('record', a.target_id))}>
                    <span className="item-title">{a.target_title || a.target_id}{a.job === 'list' && a.after?.title ? ` → ${a.after.title}` : ''}</span>
                    <span className="item-sub">{a.reason}{a.job === 'projects' && a.after?.purpose ? ` “${a.after.purpose}”` : ''}</span>
                  </button>
                  <span className="item-meta">
                    <Badge tone={info.tone}>{info.label}</Badge>
                    <span title={fullDate(a.at)}>{relative(a.at)}</span>
                    {a.undone_at ? <span className="muted">{say('taken back')}</span> : <Button size="sm" variant="quiet" icon={Undo2} onClick={() => undo(a)}>{say('Undo')}</Button>}
                  </span>
                </div>
              );
            })}
          </div>
        ) : <Empty icon={Bot} title={say('Nothing done yet')}>{say('On its first run the steward looks at the inbox and the project cards.')}</Empty>}
      </section>
    </div>
  );
}

/** The daily drawings: what is being drawn, and the one-time redraw of everything an earlier model made. */
export function DrawingJobs({ art }) {
  const toast = useToast();
  const { active, remaining, done, under_way: underWay, spent_usd: spent, estimate_usd: estimate } = art.redraw;
  if (art.model === 'none') return null;  // nobody was chosen to draw
  const dollars = (n) => `${n.toLocaleString(LOCALE, { minimumFractionDigits: n < 10 ? 2 : 0, maximumFractionDigits: n < 10 ? 2 : 0 })} $`;
  async function redraw(start) {
    try {
      await post('/api/day-art/redraw', { start });
      toast(start ? say('{remaining} drawing[s] are made again in the background', { remaining: num(remaining) }) : say('Redrawing was stopped'));
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  return (
    <div className="panel panel-pad section">
      <div className="section-head"><span className="label">{say('Daily drawings')}</span><span className="spacer" />
        {active && remaining > 0
          ? <Button size="sm" onClick={() => redraw(false)}>{say('Stop')}</Button>
          : remaining > 0 && <ConfirmButton size="sm" icon={Brush} confirmLabel={estimate ? say('{remaining} drawing[s], about {estimate}. Start?', { remaining: num(remaining), estimate: dollars(estimate) }) : say('{remaining} drawing[s]. Start?', { remaining: num(remaining) })} onConfirm={() => redraw(true)}>{say('Redraw the older ones')}</ConfirmButton>}
      </div>
      <p>{say('{part} Drawn by {model}. {part2}', { part: art.running ? say('{current} is being drawn.', { current: art.current }) : art.queue?.length ? say('{n} day[s] are waiting.', { n: art.queue.length }) : say('No drawing is waiting.'), model: art.model, part2: remaining > 0 ? say('{done} drawing[s] are by this model, {remaining} by an earlier one.', { done: num(done), remaining: num(remaining) }) : say('All drawings are by this model.') })}</p>
      {active && underWay > 0 && <p className="muted">{say('{underWay} drawing[s] are in Anthropic\'s batch queue at half the price. A group usually comes back within an hour. {spent} so far, about {estimate} for the rest.', { underWay: num(underWay), spent: dollars(spent), estimate: dollars(estimate) })}</p>}
      {active && remaining > 0 && <span className="meter"><i style={{ width: `${(done / (done + remaining)) * 100}%` }} /></span>}
    </div>
  );
}

/** Claude can also be asked with an API key; that is an extra, nobody needs one. */
export function ClaudeKey({ status }) {
  const toast = useToast();
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  async function save(value) {
    setBusy(true);
    try {
      await post('/api/v3/claude/key', { key: value });
      setKey('');
      toast(value ? say('The API key is saved and is used first') : say('The API key was removed'));
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  const resting = status.api_key_resting_seconds > 0;
  return (
    <div className="grid-2">
      <div className="panel panel-pad section">
        <div className="section-head"><span className="label">{say('How Claude is asked')}</span></div>
        <ol className="route-list">
          <li data-on={status.api_key === 'configured' && !resting}>
            <KeyRound size={15} />
            <div><strong>{say('API key')}</strong><span className="muted">{status.api_key === 'missing' ? say('None') : resting ? say('{api_key_reason} · tried again in {api_key_resting_seconds} min', { api_key_reason: status.api_key_reason, api_key_resting_seconds: Math.ceil(status.api_key_resting_seconds / 60) }) : say('Ready, used first')}</span></div>
          </li>
          <li data-on={status.session === 'available'}>
            <Bot size={15} />
            <div><strong>{say('Claude session')}</strong><span className="muted">{status.session === 'available' ? say('Claude Code was found; it is used without a key or when the key has run out') : say('Claude Code was not found')}</span></div>
          </li>
        </ol>
        <p className="muted">{say('Last question: {part} · {calls} question[s] since the start{part2}', { part: status.last_route === 'api' ? say('API key') : status.last_route === 'session' ? say('Claude session') : '—', calls: num(status.calls), part2: status.last_error ? ' ' + say('· last error: {last_error}', { last_error: status.last_error }) : '' })}</p>
      </div>
      <form className="panel panel-pad section" onSubmit={(e) => { e.preventDefault(); if (key.trim()) save(key.trim()); }}>
        <div className="section-head"><span className="label">{say('API key')}</span></div>
        <Field label={say('Anthropic API key')} hint={say('Kept only on this computer, in data/anthropic-api-key.txt, and never shown again. When it runs out, the Claude session is used.')}>
          <input className="input" id="anthropic-key" type="password" autoComplete="off" value={key} onChange={(e) => setKey(e.target.value)} placeholder={status.api_key === 'configured' ? say('•••••• saved') : 'sk-ant-…'} />
        </Field>
        <div className="form-actions" style={{ justifyContent: 'space-between' }}>
          {status.api_key === 'configured' ? <Button size="sm" variant="quiet" onClick={() => save('')} busy={busy}>{say('Remove the key')}</Button> : <span />}
          <Button type="submit" variant="primary" disabled={!key.trim()} busy={busy}>{say('Save')}</Button>
        </div>
      </form>
    </div>
  );
}
