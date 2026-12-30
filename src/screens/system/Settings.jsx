import React, { useState } from 'react';
import { Copy, LogIn } from 'lucide-react';
import { LOCALE, say } from '../../lib/lang.js';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post } from '../../lib/api.js';
import { Link } from '../../lib/router.js';
import { num, relative } from '../../lib/format.js';
import { Button, Badge, Dialog, Field, Skeleton, ErrorNotice, useToast } from '../../ui/index.jsx';
import { DOGS } from '../../shell/brand.js';
import { Dog } from '../../shell/Brand.jsx';
import { usePrefs, setPrefs } from '../../shell/prefs.js';
import { ClaudeKey, DrawingJobs } from './Steward.jsx';
import { MakeBackup, OpenBackup, comeBack } from './Backup.jsx';

export const JOBS = [
  ['projects', say('Finding your projects'), say('Which conversation belongs to which project, and what comes next there')],
  ['steward', say('Keeping the memory in order'), say('Joins what is there twice, and asks you about what has grown old')],
  ['drawing', say('Drawing your days'), say('A picture for every day in the history. Without it only the numbers are shown')],
];
const NOBODY = 'none';

function useCopy() {
  const toast = useToast();
  return async (text) => {
    try { await navigator.clipboard.writeText(text); toast(say('Copied')); } catch { toast(say('Could not be copied'), { tone: 'error' }); }
  };
}

function Part({ title, about, id, children }) {
  return (
    <section className="part" id={id}>
      <div><h2>{title}</h2>{about && <p>{about}</p>}</div>
      <div>{children}</div>
    </section>
  );
}

/** Saves an answer. Some are read when the service starts, so it starts again and the page waits for it. */
function useAnswer() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  return [busy, async (change, said) => {
    setBusy(true);
    try {
      const answer = await post(at.settings, change, { timeout: 180000 });
      if (answer.trouble) toast(answer.trouble, { tone: 'error', timeout: 15000 });
      if (answer.restarting) { toast(say('Saved. Recollie starts again with it…'), { timeout: 30000 }); await comeBack(); } else if (said && !answer.trouble) toast(typeof said === 'function' ? said(answer) : said);
      return answer;
    } catch (e) { toast(e.message, { tone: 'error' }); return null; } finally { setBusy(false); }
  }];
}

function Agents({ data }) {
  const [busy, answer] = useAnswer();
  const { data: seen } = useQuery(at.agents);
  const [wanted, setWanted] = useState(null);
  const chosen = data.agents.filter((a) => a.read).map((a) => a.id);
  const now = wanted || chosen;
  const changed = wanted && JSON.stringify([...wanted].sort()) !== JSON.stringify([...chosen].sort());
  const here = data.agents.filter((a) => a.installed), missing = data.agents.filter((a) => !a.installed);
  const state = (a) => {
    if (!now.includes(a.id)) return say('Off');
    const last = seen?.agents?.find((s) => s.agent === a.name)?.last_context_read;
    if (!a.connects) return say('Its conversations are read');
    if (!a.connected) return say('Its conversations are read, but it does not have the memory');
    return last ? say('Connected, was given the memory {when}', { when: relative(last) }) : say('Connected, has not asked the memory yet');
  };
  return (
    <Part id="agents" title={say('Your agents')} about={say('Recollie reads your conversations with them and gives them the memory. One that is off does neither.')}>
      <div className="rows">
        {here.map((a) => (
          <label key={a.id} className="switch"><span><strong>{a.name}</strong><small data-on={now.includes(a.id) && (a.connected || !a.connects)}>{state(a)}</small></span>
            <input type="checkbox" checked={now.includes(a.id)} disabled={busy} onChange={() => setWanted(now.includes(a.id) ? now.filter((id) => id !== a.id) : [...now, a.id])} /></label>
        ))}
        {!here.length && <p className="row-empty">{say('None of the agents that Recollie knows is on this computer.')}</p>}
      </div>
      {changed && <div className="go-on"><Button variant="primary" busy={busy} onClick={async () => { const done = await answer({ agents: now }); if (done) setWanted(null); }}>{say('Save')}</Button><Button onClick={() => setWanted(null)} disabled={busy}>{say('Leave it as it was')}</Button><span className="muted">{say('Recollie starts again for this; that takes a few seconds.')}</span></div>}
      {!changed && here.some((a) => a.read && a.connects && !a.connected) && <div className="go-on"><Button busy={busy} onClick={() => answer({ agents: chosen }, say('The memory is connected. Restart the agent so that it sees it.'))}>{say('Give them the memory')}</Button></div>}
      {data.others.length > 0 && <>
        <h3 className="sub">{say('They can have the memory, too')}</h3>
        <div className="rows">
          {data.others.map((a) => (
            <label key={a.id} className="switch"><span><strong>{a.name}</strong><small data-on={a.connected}>{a.connected ? say('Has the memory') : say('Does not have the memory')}</small></span>
              <input type="checkbox" checked={a.connected} disabled={busy} onChange={() => answer({ others: data.others.filter((o) => (o.id === a.id ? !a.connected : o.connected)).map((o) => o.id) }, say('Saved. Restart {name} so that it notices.', { name: a.name }))} /></label>
          ))}
        </div>
        <p className="muted">{say('Recollie cannot read what you talk about with these.')}</p>
      </>}
      {missing.length > 0 && <p className="muted">{say('Not on this computer: {names}. When one of them is installed, it shows up here.', { names: missing.map((a) => a.name).join(', ') })}</p>}
    </Part>
  );
}

export function WhoSelect({ providers, value, onChange, label }) {
  return (
    <select className="select" aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}>
      {Object.entries(providers).map(([key, p]) => <option key={key} value={key} disabled={!p.installed && key !== value}>{!p.installed ? say('{name} (not installed)', { name: p.label }) : key === 'ollama' ? say('{name}, on this computer', { name: p.label }) : p.label}</option>)}
      <option value={NOBODY}>{say('Nobody')}</option>
    </select>
  );
}

/** Who does the background work, one choice for each kind of it. */
function Assistants() {
  const toast = useToast();
  const copy = useCopy();
  const { data, error, reload } = useQuery(at.ai);
  const { data: art } = useQuery(at.drawing);
  const [busy, setBusy] = useState(false);
  if (!data) return <Part title={say('Background work')}>{error ? <ErrorNotice error={error} onRetry={reload} /> : <Skeleton rows={3} />}</Part>;
  const { jobs, providers } = data;
  async function change(action, said) {
    setBusy(true);
    try { await action(); if (said) toast(said); await reload(); } catch (e) { toast(e.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  const choose = (chosen) => change(() => post(at.ai, chosen), say('Saved; the next work goes there'));
  const cloud = JOBS.some(([job]) => providers[jobs[job].provider]?.models.find((m) => m.id === jobs[job].model)?.cloud);
  return (
    <Part id="ai" title={say('Background work')} about={say('Excerpts of your conversations go only to the one you choose here. When it cannot be reached, the work waits; nobody else steps in.')}>
      <div className="rows" aria-busy={busy}>
        {JOBS.map(([job, name, about]) => {
          const who = providers[jobs[job].provider];
          return (
            <div key={job} className="setting">
              <span><strong>{name}</strong><small>{about}</small>{who && !who.ready && <small className="wrong">{say('{name} cannot be reached just now. Look under “Choose a model”.', { name: who.label })}</small>}</span>
              <WhoSelect providers={providers} value={jobs[job].provider} onChange={(next) => choose({ [job]: { provider: next, model: '' } })} label={say('Who does it: {work}', { work: name })} />
            </div>
          );
        })}
      </div>
      {jobs.projects.provider === NOBODY && <p className="muted">{say('Without somebody to find the projects, every work folder counts as one.')}</p>}
      <details className="more">
        <summary>{say('Choose a model, sign in, or use an API key')}</summary>
        <div className="stack">
          <div className="rows">
            {JOBS.map(([job, name]) => {
              const { provider, model } = jobs[job];
              const who = providers[provider], known = who?.models || [];
              return who && (
                <div key={job} className="setting"><strong>{name}</strong>
                  <select className="select" aria-label={say('Model: {work}', { work: name })} value={model} onChange={(e) => choose({ [job]: { provider, model: e.target.value } })}>
                    <option value="">{say('Usual model')}</option>
                    {model && !known.some((m) => m.id === model) && <option value={model}>{model}</option>}
                    {known.map((m) => <option key={m.id} value={m.id}>{m.cloud ? say('{name} (in the cloud)', { name: m.name }) : m.name}</option>)}
                  </select>
                </div>
              );
            })}
          </div>
          {cloud && <p className="wrong">{say('A model marked "in the cloud" runs on the maker\'s computers although Ollama is a local program.')}</p>}
      <div className="list ai-providers">
            {Object.entries(providers).map(([key, p]) => (
              <div key={key} className="item" style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
                <span className="item-main">
                  <span className="item-title">{p.label} {!p.installed ? <Badge>{say('Not installed')}</Badge> : p.signed_out ? <Badge tone="warn" dot>{say('Signed out')}</Badge> : p.ready ? <Badge tone="ok" dot>{say('Ready')}</Badge> : <Badge tone="warn" dot>{key === 'ollama' ? say('Not running') : say('Not signed in')}</Badge>}</span>
                  {p.installed
                    ? <span className="item-sub">{p.last_error || (p.calls ? say('{n} question[s] since the start', { n: num(p.calls) }) : say('Not asked yet since the start'))}</span>
                    : <code className="code-line" style={{ marginTop: 6 }}>{p.install}</code>}
                </span>
                <span className="item-meta">
                  {!p.installed && <Button size="sm" icon={Copy} onClick={() => copy(p.install)}>{say('Copy install command')}</Button>}
                  {p.installed && p.can_sign_in && <Button size="sm" variant={p.signed_out || !p.ready ? undefined : 'quiet'} icon={LogIn} onClick={() => change(() => post(`${at.ai}/${key}/sign-in`), say('The sign-in of {name} is open in its own window', { name: p.label }))}>{say('Sign in')}</Button>}
                </span>
              </div>
            ))}
          </div>
          {art && <DrawingJobs art={art} />}
          <ClaudeKey status={data.claude} />
        </div>
      </details>
    </Part>
  );
}

function Privacy({ data }) {
  const toast = useToast();
  const [busy, answer] = useAnswer();
  const { data: forgotten } = useQuery(at.forgotten);
  const [adding, setAdding] = useState(false);
  const hides = data.secrets !== 'keep';
  const attempt = async (work) => { try { return await work(); } catch (error) { toast(error.message, { tone: 'error' }); return null; } };
  const read = (folder) => attempt(async () => { await post('/api/v3/unread', { folder, remove: true }); toast(say('It is read again from now on')); });
  const undo = (one) => attempt(async () => { await post('/api/v3/forgotten/undo', { agent: one.agent, session_id: one.session_id }); toast(say('It may be read again, as far as the agent still has it')); });
  return (
    <Part id="privacy" title={say('Privacy')} about={say('Everything stays on this computer. What you name here is never read.')}>
      <div className="rows">
        {data.unread.map((folder) => <div key={folder} className="setting"><strong className="path">{folder}</strong><button type="button" className="text-button" onClick={() => read(folder)}>{say('Read it again')}</button></div>)}
        {!data.unread.length && <p className="row-empty">{say('Nothing is left out: all conversations with your agents are read.')}</p>}
      </div>
      <div><Button onClick={() => setAdding(true)}>{say('Leave out a project or a folder')}</Button></div>
      {adding && <LeaveOut onClose={() => setAdding(false)} known={data.unread} />}
      <label className="switch plain"><input type="checkbox" checked={hides} disabled={busy} onChange={() => answer({ secrets: hides ? 'keep' : 'hide' }, ({ hidden }) => (hidden ? say('They are hidden from now on. {n} conversation[s] and {records} had some.', { n: num(hidden[0]), records: say('{n} record[s]', { n: num(hidden[1]) }) })
        : say('From now on they are kept. What was hidden before stays hidden.')))} />
        <span><strong>{say('Never take passwords and keys into the memory')}</strong><small>{hides ? say('They are cut out before a conversation is saved.') : say('They are saved, and every agent that asks the memory can read them. They are never sent to whoever does the background work.')}</small></span></label>
      {forgotten?.items.length > 0 && (
        <details className="more"><summary>{say('{n} conversation[s] you took out', { n: num(forgotten.items.length) })}</summary>
          <div className="rows">{forgotten.items.map((one) => <div key={`${one.agent}:${one.session_id}`} className="setting"><span><strong>{one.title}</strong><small>{one.agent}, {relative(one.at)}</small></span><button type="button" className="text-button" onClick={() => undo(one)}>{say('Allow it again')}</button></div>)}</div>
        </details>
      )}
    </Part>
  );
}

/** A project is left out by the folders its conversations were held in. */
function LeaveOut({ onClose, known }) {
  const toast = useToast();
  const { data: projects } = useQuery(at.projects);
  const [project, setProject] = useState('');
  const { data: card } = useQuery(project ? at.project(project) : null);
  const [folder, setFolder] = useState('');
  const [forget, setForget] = useState(false);
  const [busy, setBusy] = useState(false);
  const folders = folder.trim() ? [folder.trim()] : project ? (card?.folders || []).filter((one) => !known.includes(one)) : [];
  async function save(event) {
    event.preventDefault();
    setBusy(true);
    try {
      for (const one of folders) await post('/api/v3/unread', { folder: one, forget }, { timeout: 120000 });
      toast(say('It is not read any more'));
      onClose();
    } catch (error) { toast(error.message, { tone: 'error' }); setBusy(false); }
  }
  return (
    <Dialog open onClose={onClose} title={say('What should stay out?')} footer={<><Button onClick={onClose}>{say('Cancel')}</Button><Button type="submit" form="leave-out" variant="primary" busy={busy} disabled={!folders.length}>{say('Leave it out')}</Button></>}>
      <form id="leave-out" className="dialog-body" onSubmit={save}>
        <Field label={say('A project')}><select className="select" value={project} onChange={(e) => { setProject(e.target.value); setFolder(''); }}><option value="">{say('Choose')}</option>{(projects?.items || []).map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</select></Field>
        <Field label={say('Or a folder')} hint={say('Conversations that are held in it or below it are not read.')}><input className="input" value={folder} onChange={(e) => { setFolder(e.target.value); setProject(''); }} spellCheck="false" /></Field>
        {project && card && (folders.length ? <p>{say('Conversations in these folders are not read any more:')}<br /><span className="mono">{folders.join(', ')}</span></p>
          : <p>{say('This project has no folder of its own, so it cannot be left out as a whole. Open one of its conversations to take that out.')}</p>)}
        <label className="check"><input type="checkbox" checked={forget} onChange={(e) => setForget(e.target.checked)} />{say('Also take out for good what was read there before')}</label>
      </form>
    </Dialog>
  );
}

const DOG_NAMES = { classic: say('Colourful'), minimal: say('Plain and dark'), line: say('White lines'), outline: say('Colourful with an edge') };
function Appearance({ data }) {
  const prefs = usePrefs();
  const [busy, answer] = useAnswer();
  const { data: overview } = useQuery(at.overview);
  return (
    <Part id="appearance" title={say('Appearance')} about={say('Theme, logo, density and name are kept in this browser.')}>
      <div className="pair">
        <Field label={say('Language')}>
          <select className="select" value={data.language} disabled={busy} onChange={(e) => answer({ language: e.target.value })}>{Object.entries(data.languages).map(([code, name]) => <option key={code} value={code}>{name}</option>)}</select>
        </Field>
        <Field label={say('Theme')}>
          <select className="select" value={prefs.theme} onChange={(e) => setPrefs({ theme: e.target.value })}><option value="system">{say('Like my computer')}</option><option value="light">{say('Light')}</option><option value="dark">{say('Dark')}</option></select>
        </Field>
      </div>
      <fieldset className="dogs">
        <legend>{say('The dog of the logo')}</legend>
        {DOGS.map((form) => (
          <label key={form} data-dog={form}><input type="radio" name="dog" checked={prefs.dog === form} onChange={() => setPrefs({ dog: form })} /><Dog form={form} /><span>{DOG_NAMES[form]}</span></label>
        ))}
      </fieldset>
      <p className="muted">{say('The icon of the browser tab changes with it.')}</p>
      <div className="pair">
        <Field label={say('What should Recollie call you?')}><input className="input" value={prefs.displayName ?? overview?.owner_name ?? ''} onChange={(e) => setPrefs({ displayName: e.target.value })} /></Field>
        <Field label={say('Density')}>
          <select className="select" value={prefs.density} onChange={(e) => setPrefs({ density: e.target.value })}><option value="comfortable">{say('Roomy')}</option><option value="compact">{say('Dense')}</option></select>
        </Field>
      </div>
      <p className="muted">{say('A language that is missing here can be made by your agent; docs/LANGUAGES.md says how.')}</p>
    </Part>
  );
}

function Yours({ data }) {
  const copy = useCopy();
  const [busy, answer] = useAnswer();
  const [folder, setFolder] = useState('');
  const { data: overview } = useQuery(at.overview);
  const counts = overview?.counts;
  const command = overview?.cli_command || '';
  const folders = data.folders.map((f) => f.path);
  return (
    <Part id="data" title={say('Your data')} about={counts && say('{n} conversation[s] and {records}. A backup can be opened on another computer.', { n: num(counts.conversations), records: say('{n} record[s]', { n: num(counts.accepted ?? counts.records ?? 0) }) })}>
      <div className="go-on"><MakeBackup /><OpenBackup /><a className="btn" href="/api/v3/export" download>{say('Records as Markdown')}</a></div>
      <details className="more">
        <summary>{say('Find files in a work folder, too')}</summary>
        <div className="stack">
          <p className="muted">{say('Conversations are found without a folder. Name one only if you also want to find the files in it.')}</p>
          <div className="rows">{folders.map((one) => <div key={one} className="setting"><strong className="path">{one}</strong><button type="button" className="text-button" disabled={busy} onClick={() => answer({ folders: folders.filter((f) => f !== one) })}>{say('Take it out')}</button></div>)}</div>
          <form className="add-task" onSubmit={(e) => { e.preventDefault(); if (folder.trim()) answer({ folders: [...folders, folder.trim().replace(/^"|"$/g, '')] }); }}><input className="input" aria-label={say('Folder to add')} spellCheck="false" value={folder} onChange={(e) => setFolder(e.target.value)} /><Button type="submit" busy={busy}>{say('Add')}</Button></form>
        </div>
      </details>
      <details className="more">
        <summary>{say('Is something wrong?')}</summary>
        <div className="stack">
          <p>{say('Here you see what happens in the background:')}</p>
          <p className="known-more"><Link className="link" to="/sistem">{say('What the agents asked')}</Link><Link className="link" to="/sistem/saglik">{say('Health of the memory')}</Link><Link className="link" to="/sistem/kahya">{say('What the steward did')}</Link><Link className="link" to="/sistem/kaynaklar">{say('Which files are read')}</Link><Link className="link" to="/sistem/depolama">{say('How much space it takes')}</Link></p>
          <p>{say('An agent without the memory tools can ask with this command:')}</p>
          <code className="code-line">{command}</code>
          <div><Button size="sm" icon={Copy} onClick={() => copy(command)}>{say('Copy the command')}</Button></div>
        </div>
      </details>
    </Part>
  );
}

export function Settings() {
  const { data, error, reload } = useQuery(at.settings);
  return (
    <div className="page" lang={LOCALE}>
      <header className="page-head"><h1>{say('Settings')}</h1></header>
      <div className="settings">
      {!data ? (error ? <ErrorNotice error={error} onRetry={reload} /> : <Skeleton rows={8} />) : <div><Agents data={data} /><Assistants /><Privacy data={data} /><Appearance data={data} /><Yours data={data} /></div>}
      </div>
    </div>
  );
}
