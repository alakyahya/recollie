import { say } from '../lib/lang.js';
import React, { useState } from 'react';
import { post } from '../lib/api.js';
import { useQuery } from '../lib/store.js';
import { at } from '../lib/data.js';
import { dayKey } from '../lib/format.js';
import { KIND_OPTIONS, PRIORITY, TASK_STATUS, PROJECT_STATE, MOODS, kindLabel, moodName, projectName, projectValue } from '../lib/labels.js';
import { Dialog, Field, Button, ErrorNotice, Chip, useToast } from '../ui/index.jsx';
import { closeComposer, openPanel } from './ui-state.js';
import { navigate } from '../lib/router.js';

const TITLES = { record: say('New memory record'), task: say('New task'), project: say('New project'), person: say('New person'), journal: say('Journal note') };

export function Composer({ type, preset }) {
  const toast = useToast();
  const { data: projects } = useQuery(at.projects);
  const { data: overview } = useQuery(at.overview);
  const [form, setForm] = useState({
    title: '', body: '', kind: 'Not', status: 'Taslak', project: projectName('Genel'), tags: '',
    project_id: '', priority: 'normal', task_status: 'todo', due_date: '',
    purpose: '', state: 'active', next_step: '', relationship: '', contact: '',
    day: dayKey(), mood: '', ...preset,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const set = (key) => (event) => setForm((f) => ({ ...f, [key]: event.target ? event.target.value : event }));
  const projectNames = [...new Set([projectName('Genel'), ...(overview?.projects || []).map(projectName), ...((projects?.items || []).map((p) => p.title))])];

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      let created;
      if (type === 'record') {
        created = await post('/api/notes', {
          title: form.title.trim(), body: form.body.trim() || form.title.trim(), kind: form.kind, status: form.status,
          project: projectValue(form.project), tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
        });
        openPanel('record', created.id);
      } else if (type === 'task') {
        created = await post('/api/v2/tasks', { title: form.title.trim(), body: form.body, properties: {
          project_id: form.project_id, status: form.task_status, priority: form.priority, due_date: form.due_date } });
        openPanel('task', created.id);
      } else if (type === 'project') {
        created = await post('/api/v2/projects', { title: form.title.trim(), body: form.body, properties: {
          purpose: form.purpose, state: form.state, next_step: form.next_step } });
        navigate(`/projeler/${created.id}`);
      } else if (type === 'person') {
        created = await post('/api/v2/people', { title: form.title.trim(), body: form.body, properties: {
          relationship: form.relationship, contact: form.contact } });
        openPanel('person', created.id);
      } else if (type === 'journal') {
        created = await post('/api/v2/journal', { title: form.title.trim() || say('Journal · {day}', { day: form.day }), body: form.body, properties: {
          day: form.day, mood: form.mood } });
      }
      toast(type === 'journal' ? say('Added to the journal') : say('Saved'));
      closeComposer();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  const titleLabel = { record: say('Title'), task: say('What is to be done?'), project: say('Name of the project'), person: say('Name'), journal: say('Title (optional)') }[type];
  return (
    <Dialog open onClose={closeComposer} title={TITLES[type]}>
      <form onSubmit={submit} style={{ display: 'contents' }}>
        <div className="dialog-body">
          <Field label={titleLabel}>
            <input className="input" id="composer-title" autoFocus value={form.title} onChange={set('title')} required={type !== 'journal'} maxLength={180} />
          </Field>
          {type === 'record' && (
            <>
              <Field label={say('Content')} hint={say('Agents read this text as context. Write one short decision or preference.')}>
                <textarea className="textarea" id="composer-body" value={form.body} onChange={set('body')} rows={6} />
              </Field>
              <div className="form-grid">
                <Field label={say('Kind')}>
                  <select className="select" id="composer-kind" value={form.kind} onChange={set('kind')}>{KIND_OPTIONS.map((k) => <option key={k} value={k}>{kindLabel(k)}</option>)}</select>
                </Field>
                <Field label={say('Project')}>
                  <input className="input" id="composer-project" list="composer-projects" value={form.project} onChange={set('project')} />
                  <datalist id="composer-projects">{projectNames.map((p) => <option key={p} value={p} />)}</datalist>
                </Field>
                <Field label={say('Status')}>
                  <select className="select" id="composer-status" value={form.status} onChange={set('status')}>
                    <option value="Taslak">{say('Draft')}</option><option value="Geçerli">{say('Valid (agents use it)')}</option><option value="İncelemede">{say('In review')}</option>
                  </select>
                </Field>
              </div>
              <Field label={say('Tags')} hint={say('Separate with commas')}><input className="input" id="composer-tags" value={form.tags} onChange={set('tags')} /></Field>
            </>
          )}
          {type === 'task' && (
            <>
              <div className="form-grid">
                <Field label={say('Project')}>
                  <select className="select" id="composer-task-project" value={form.project_id} onChange={set('project_id')}>
                    <option value="">{say('No project')}</option>
                    {(projects?.items || []).map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
                  </select>
                </Field>
                <Field label={say('Status')}>
                  <select className="select" id="composer-task-status" value={form.task_status} onChange={set('task_status')}>
                    {Object.entries(TASK_STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
                  </select>
                </Field>
                <Field label={say('Priority')}>
                  <select className="select" id="composer-priority" value={form.priority} onChange={set('priority')}>
                    {Object.entries(PRIORITY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </Field>
                <Field label={say('Date')}><input type="date" className="input" id="composer-due" value={form.due_date} onChange={set('due_date')} /></Field>
              </div>
              <Field label="Not"><textarea className="textarea" id="composer-task-body" value={form.body} onChange={set('body')} rows={3} /></Field>
            </>
          )}
          {type === 'project' && (
            <>
              <Field label={say('Purpose')}><textarea className="textarea" id="composer-purpose" value={form.purpose} onChange={set('purpose')} rows={3} /></Field>
              <div className="form-grid">
                <Field label={say('Status')}>
                  <select className="select" id="composer-state" value={form.state} onChange={set('state')}>
                    {Object.entries(PROJECT_STATE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </Field>
                <Field label={say('Next step')}><input className="input" id="composer-next" value={form.next_step} onChange={set('next_step')} /></Field>
              </div>
            </>
          )}
          {type === 'person' && (
            <>
              <div className="form-grid">
                <Field label={say('Relationship')}><input className="input" id="composer-relationship" value={form.relationship} onChange={set('relationship')} placeholder={say('Colleague, customer…')} /></Field>
                <Field label={say('Contact')}><input className="input" id="composer-contact" value={form.contact} onChange={set('contact')} /></Field>
              </div>
              <Field label="Not"><textarea className="textarea" id="composer-person-body" value={form.body} onChange={set('body')} rows={3} /></Field>
            </>
          )}
          {type === 'journal' && (
            <>
              <Field label={say('Day')}><input type="date" className="input" id="composer-day" value={form.day} onChange={set('day')} required /></Field>
              <Field label={say('How was today?')}><textarea className="textarea" id="composer-journal-body" value={form.body} onChange={set('body')} rows={6} /></Field>
              <div className="field"><span>{say('Mood')}</span>
                <div className="chips">{MOODS.map((m) => <Chip key={m} pressed={form.mood === m} onClick={() => setForm((f) => ({ ...f, mood: f.mood === m ? '' : m }))}>{moodName(m)}</Chip>)}</div>
              </div>
            </>
          )}
          <ErrorNotice error={error} />
        </div>
        <div className="dialog-foot">
          <Button variant="quiet" onClick={closeComposer}>{say('Cancel')}</Button>
          <Button variant="primary" type="submit" busy={busy}>{say('Save')}</Button>
        </div>
      </form>
    </Dialog>
  );
}
