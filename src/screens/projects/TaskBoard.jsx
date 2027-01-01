import { say } from '../../lib/lang.js';
import React, { useMemo, useState } from 'react';
import { Plus, CalendarDays, AlertOctagon, RefreshCw } from 'lucide-react';
import { useQuery, reload, setQueryData } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { patch, post } from '../../lib/api.js';
import { useLocation, setParams } from '../../lib/router.js';
import { TASK_STATUS, TASK_ORDER, PRIORITY } from '../../lib/labels.js';
import { dayKey, relative, shortDate, until } from '../../lib/format.js';
import { Button, useToast, Skeleton } from '../../ui/index.jsx';
import { opens, openComposer } from '../../shell/ui-state.js';
import { coloursOf } from './Cover.jsx';

const DONE = 8; // finished tasks shown before the person asks for more

/** Who keeps the board, and when it was last brought up to date. */
export function Kept() {
  const toast = useToast();
  const { data } = useQuery(at.steward);
  if (!data) return null;
  const { state, available } = data;
  const busy = state.running && (!state.job || state.job === 'tasks');
  const run = async () => { try { await post('/api/steward/run', { job: 'tasks' }); } catch (error) { toast(error.message, { tone: 'error' }); } };
  return (
    <div className="board-kept">
      <p>{!available ? say('The board fills itself as soon as an AI is chosen for the background work in the settings.')
        : busy ? say('Your newest conversations are being read.')
          : <>{say('This board keeps itself: after your conversations the steward writes down what is going on, what comes next and what is finished.')}{state.last_run && ` ${say('Last time {when}.', { when: relative(state.last_run) })}`}{state.next_run && ` ${say('Next time {when}.', { when: until(state.next_run) })}`}</>}</p>
      {available && <Button icon={RefreshCw} busy={busy} disabled={state.running} onClick={run}>{say('Bring it up to date')}</Button>}
    </div>
  );
}

/** Kanban of tasks. Drag between columns or use the card's status menu (keyboard). */
export function TaskBoard({ tasks, projectId, showProject = true }) {
  const toast = useToast();
  const [dragging, setDragging] = useState(null);
  const [over, setOver] = useState(null);
  const [allDone, setAllDone] = useState(false);
  const columns = useMemo(() => {
    const result = Object.fromEntries(TASK_ORDER.map((s) => [s, []]));
    for (const task of tasks) if (!task.archived) (result[task.status] || result.todo).push(task);
    for (const list of Object.values(result)) list.sort((a, b) => ({ high: 0, normal: 1, low: 2 }[a.priority] - { high: 0, normal: 1, low: 2 }[b.priority]) || (a.due_date || '9999').localeCompare(b.due_date || '9999'));
    result.done.sort((a, b) => (b.at || '').localeCompare(a.at || ''));
    return result;
  }, [tasks]);

  async function move(task, status) {
    if (task.status === status) return;
    // Optimistic: the card moves immediately; a conflict reloads the board.
    setQueryData(at.workspace, (data) => ({ ...data, tasks: data.tasks.map((t) => (t.id === task.id ? { ...t, status } : t)) }));
    try {
      await patch(`/api/v2/tasks/${task.id}`, { properties: { status }, expectedRevision: task.revision });
    } catch (error) {
      toast(error.message, { tone: 'error' });
      reload(at.workspace);
    }
  }
  async function quickAdd(status, title) {
    try {
      await post('/api/v2/tasks', { title, properties: { status, project_id: projectId || '' } });
    } catch (error) { toast(error.message, { tone: 'error' }); }
  }
  const today = dayKey();
  return (
    <div className="board">
      {TASK_ORDER.map((status) => (
        <section key={status} className="board-col" data-over={over === status}
          onDragOver={(e) => { e.preventDefault(); setOver(status); }}
          onDragLeave={() => setOver((o) => (o === status ? null : o))}
          onDrop={(e) => { e.preventDefault(); setOver(null); if (dragging) move(dragging, status); setDragging(null); }}
          aria-label={TASK_STATUS[status].label}>
          <header className="board-head">
            <span className={`dot tone-${TASK_STATUS[status].tone}`} aria-hidden="true" />
            <h3>{TASK_STATUS[status].label}</h3>
            <span className="count">{columns[status].length}</span>
          </header>
          <div className="board-cards">
            {(status === 'done' && !allDone ? columns.done.slice(0, DONE) : columns[status]).map((task) => (
              <article key={task.id} className="card" draggable onDragStart={() => setDragging(task)} onDragEnd={() => setDragging(null)} data-dragging={dragging?.id === task.id}>
                <button type="button" className="card-title" {...opens('task', task.id)}>{task.title}</button>
                <div className="card-meta">
                  {showProject && task.project && task.project !== 'Kişisel' && <span className="card-project"><i style={{ background: coloursOf(task.project)[0] }} aria-hidden="true" />{task.project}</span>}
                  <span>{relative(task.at)}</span>
                  {task.due_date && <span className={task.due_date < today && status !== 'done' ? 'late' : ''}><CalendarDays size={11} /> {shortDate(task.due_date)}</span>}
                  {task.priority === 'high' && <span className="hi">{PRIORITY.high}</span>}
                  {status === 'blocked' && task.blocker && <span className="late"><AlertOctagon size={13} style={{ flex: 'none' }} /> {task.blocker}</span>}
                </div>
                <select className="card-move" aria-label={say('Change the state of {title}', { title: task.title })} value={status} onChange={(e) => move(task, e.target.value)}>
                  {TASK_ORDER.map((s) => <option key={s} value={s}>{TASK_STATUS[s].label}</option>)}
                </select>
              </article>
            ))}
            {status === 'done' && !allDone && columns.done.length > DONE && <button type="button" className="board-add" onClick={() => setAllDone(true)}>{say('{n} more', { n: columns.done.length - DONE })}</button>}
            <QuickAdd onAdd={(title) => quickAdd(status, title)} />
          </div>
        </section>
      ))}
    </div>
  );
}

function QuickAdd({ onAdd }) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState('');
  if (!open) return <button type="button" className="board-add" onClick={() => setOpen(true)}><Plus size={14} />{' '}{say('Add a task')}</button>;
  return (
    <form className="board-form" onSubmit={(e) => { e.preventDefault(); if (title.trim()) onAdd(title.trim()); setTitle(''); }}>
      <input className="input" autoFocus value={title} onChange={(e) => setTitle(e.target.value)} onBlur={() => !title && setOpen(false)}
        onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false); }} placeholder={say('Name of the task, Enter adds it')} aria-label={say('New task')} />
    </form>
  );
}

export function TaskBoardPage() {
  const location = useLocation();
  const project = location.search.get('proje') || '';
  const { data, loading } = useQuery(at.workspace);
  const tasks = (data?.tasks || []).filter((t) => !project || t.project_id === project);
  const projects = data?.projects || [];
  return (
    <div className="page full">
      <header className="page-head">
        <div className="row">
          <h1>{say('All tasks')}</h1>
          <div className="actions">
            <select className="select" style={{ width: 200 }} aria-label={say('Filter by project')} value={project} onChange={(e) => setParams({ proje: e.target.value })}>
              <option value="">{say('All projects')}</option>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </select>
            <Button variant="primary" icon={Plus} onClick={() => openComposer('task', { project_id: project })}>{say('New task')}</Button>
          </div>
        </div>
      </header>
      <Kept />
      {loading ? <Skeleton rows={5} /> : <TaskBoard tasks={tasks} projectId={project} />}
    </div>
  );
}
