import { say } from '../../lib/lang.js';
import React, { useMemo, useState } from 'react';
import { useQuery } from '../../lib/store.js';
import { at, INBOX } from '../../lib/data.js';
import { patch, post } from '../../lib/api.js';
import { navigate } from '../../lib/router.js';
import { num, plain, relative } from '../../lib/format.js';
import { projectName } from '../../lib/labels.js';
import { Button, useToast } from '../../ui/index.jsx';
import { GoOn } from '../../ui/goon.jsx';
import { Brand, Dog } from '../../shell/Brand.jsx';
import { useProjects } from '../../shell/projects.js';
import { setPrefs, usePrefs } from '../../shell/prefs.js';
import { approve, leaveOut } from '../memory/actions.js';
import { OpenBackup } from '../system/Backup.jsx';
import { JOBS, WhoSelect } from '../system/Settings.jsx';

const STEPS = 3;

/** What a new install shows once: what was found, whether it is right, and how to try it. */
export function Welcome() {
  const [step, setStep] = useState(1);
  const { dog, theme } = usePrefs();
  const projects = useProjects();
  const { data: overview } = useQuery(at.overview);
  const { data: settings } = useQuery(at.settings);
  const agents = (settings?.agents || []).filter((a) => a.read && a.installed).map((a) => a.name);
  const read = overview?.counts?.conversations || 0;
  const leave = () => { post(at.settings, { welcomed: true }).catch(() => {}); navigate('/', { replace: true }); };
  return (
    <div className="welcome">
      <header className="welcome-side">
        <div className="wordmark"><Brand /></div>
        <p className="welcome-lead">{read ? say('I have read {n} conversation[s]. Let us get to know each other.', { n: num(read) }) : say('I am looking for your conversations.')}</p>
        {agents.length > 0 && <p>{say('{names} use the same memory from now on. All of it stays on this computer.', { names: agents.join(', ') })}</p>}
        {step > 1 && <ul>{projects.slice(0, 6).map((p) => <li key={p.id}>{p.title}</li>)}</ul>}
        <Dog form={dog} className="welcome-dog" />
      </header>
      <div className="welcome-main">
        <div className="welcome-looks"><div className="steps"><span aria-hidden="true"><i style={{ width: `${(step / STEPS) * 100}%` }} /></span>{say('Step {n} of {all}', { n: step, all: STEPS })}</div>
          <div className="segmented" role="group" aria-label={say('Theme')}>
            {[['light', say('Light')], ['dark', say('Dark')], ['system', say('Like my computer')]].map(([key, name]) => <button key={key} type="button" aria-pressed={theme === key} onClick={() => setPrefs({ theme: key })}>{name}</button>)}
          </div></div>
        {step === 1 && <Found projects={projects} />}
        {step === 2 && <Understood />}
        {step === 3 && <Ready project={projects[0]} />}
        <div className="welcome-foot">
          {step > 1 && <Button size="lg" onClick={() => setStep(step - 1)}>{say('Back')}</Button>}
          {step < STEPS ? <Button size="lg" variant="primary" onClick={() => setStep(step + 1)}>{say('Continue')}</Button> : <Button size="lg" variant="primary" onClick={leave}>{say('Open Recollie')}</Button>}
          {step < STEPS && <button type="button" className="text-button" onClick={leave}>{say('Skip for now')}</button>}
        </div>
      </div>
    </div>
  );
}

function Who({ job }) {
  const toast = useToast();
  const { data, reload } = useQuery(at.ai);
  if (!data) return null;
  const jobs = job ? [job] : JOBS.map(([key]) => key);
  const choose = async (provider) => {
    try { await post(at.ai, Object.fromEntries(jobs.map((key) => [key, { provider, model: '' }]))); await reload(); } catch (error) { toast(error.message, { tone: 'error' }); }
  };
  return (
    <div className="setting welcome-who">
      <span><strong>{say('Who should keep your projects up to date?')}</strong><small>{say('Excerpts of your conversations go only to the one you choose. You can change it later.')}</small></span>
      <WhoSelect providers={data.providers} value={data.jobs.projects.provider} onChange={choose} label={say('Who should keep your projects up to date?')} />
    </div>
  );
}

function Found({ projects }) {
  const { data: reading } = useQuery(at.projectReading);
  return (
    <section>
      <h1>{projects.length ? say('Is this what you work on?') : say('What do you work on?')}</h1>
      <p>{projects.length ? say('I found it in your conversations. You can change a name, and take out what is no project.')
        : reading?.alone ? say('Choose who reads your conversations and finds your projects in them. Without anybody the memory works, too.')
        : say('Your conversations are being read. The first projects show up here within a few minutes; you can go on meanwhile.')}</p>
      {!projects.length && <Who />}
      <div className="rows">{projects.slice(0, 8).map((p) => <Project key={p.id} project={p} />)}</div>
      <p className="muted">{say('Did you use Recollie on another computer?')} <OpenBackup className="link">{say('Open your backup')}</OpenBackup></p>
    </section>
  );
}

function Project({ project }) {
  const toast = useToast();
  const [name, setName] = useState(project.title);
  const attempt = async (work) => { try { await work(); } catch (error) { toast(error.message, { tone: 'error' }); setName(project.title); } };
  const rename = () => name.trim() && name.trim() !== project.title && attempt(() => patch(at.project(project.id), { title: name.trim(), expectedRevision: project.revision }));
  const dismiss = () => attempt(async () => {
    const { action } = await post(`${at.projectStats}/${project.id}/dismiss`);
    toast(say('“{title}” is no longer counted as a project', { title: project.title }), { timeout: 9000, action: { label: say('Undo'), run: () => attempt(() => post(`/api/steward/actions/${action}/undo`)) } });
  });
  return (
    <div className="welcome-project">
      <input className="input" aria-label={say('Name of the project')} value={name} maxLength={120} onChange={(e) => setName(e.target.value)} onBlur={rename} onKeyDown={(e) => { if (e.key === 'Enter') e.target.blur(); }} />
      <span>{[project.purpose, project.conversations > 0 && say('{conversations} conversation[s]', { conversations: num(project.conversations) })].filter(Boolean).join(' · ')}</span>
      <button type="button" className="text-button" onClick={dismiss}>{say('Take out')}</button>
    </div>
  );
}

function Understood() {
  const toast = useToast();
  const { data } = useQuery(INBOX);
  const items = useMemo(() => [...(data?.items || [])].sort((a, b) => (b.triage?.score ?? 0) - (a.triage?.score ?? 0)).slice(0, 5), [data]);
  return (
    <section>
      <h1>{say('Did I understand this right?')}</h1>
      <p>{say('All your agents will know what you call right. What you leave open, I ask again later.')}</p>
      <div className="rows">
        {items.map((r) => (
          <div key={r.id} className="setting">
            <span><strong>{plain(r.title)}</strong><small>{[projectName(r.project), r.agent, relative(r.createdAt)].filter(Boolean).join(', ')}</small></span>
            <span className="go-on"><Button onClick={() => approve(r, r.project, toast)}>{say('Right')}</Button><Button variant="quiet" onClick={() => leaveOut(r, toast)}>{say('No')}</Button></span>
          </div>
        ))}
        {data && !items.length && <p className="row-empty">{say('Nothing is open. Once I am not sure about something, I ask on the start page.')}</p>}
      </div>
    </section>
  );
}

function Ready({ project }) {
  return (
    <section>
      <h1>{say('Ready. Open an agent and try it.')}</h1>
      <div className="dark-card on-dark">
        <small className="mark">{say('Ask it this')}</small>
        <p className="quote">{project ? say('“Where did we stop in {project}, and what were my rules?”', { project: project.title }) : say('“What do you know about me?”')}</p>
        {project && <GoOn project={project.id} last={project.top_agent} dark />}
        <p>{say('Agents that are open already see the memory once you restart them.')}</p>
      </div>
      <Who />
    </section>
  );
}
