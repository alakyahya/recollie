import { say } from '../lib/lang.js';
import React, { useState } from 'react';
import { Link } from '../lib/router.js';
import { at } from '../lib/data.js';
import { num, shortDate, time } from '../lib/format.js';
import { useQuery } from '../lib/store.js';
import { Agent, Chip } from './index.jsx';

/** Leaves only the conversations the person wrote in themselves: scripts and agents open far more than they do. */
export const Yours = ({ pressed, count, onChange }) => (
  <Chip pressed={pressed} count={count} onClick={() => onChange(!pressed)} title={say('Hides the conversations that scripts and agents started themselves')}>{say('Your conversations')}</Chip>
);

/** Conversations by day, the newest first, as `query` found them. `project` is given when all of them belong to one; `action` adds
    a button to each. */
export function ConversationList({ items, query, project, action }) {
  let last = null;
  return (
    <div className="panel list conv-list">
      {items.map((c) => {
        const day = shortDate(c.last_at) || say('No date');
        const header = day !== last && <h2 className="list-day">{day}</h2>;
        last = day;
        return <React.Fragment key={c.hash}>{header}<Row item={c} query={query} project={project} action={action} /></React.Fragment>;
      })}
    </div>
  );
}

/** One conversation, or the orders of one kind that a script gave on a day, with the others behind a button. */
function Row({ item: c, query, project, action }) {
  const [open, setOpen] = useState(false);
  const { data } = useQuery(open ? at.alike(query, c.hash) : null);
  return (
    <div className="conv-row">
      <div className={action && 'with-action'}>
        <Link to={`/arsiv/konusma/${c.hash}`} className="item">
          <span className="time-col tnum">{time(c.last_at)}</span>
          <span className="item-main">
            <span className="item-title">{c.title}</span>
            <span className="item-sub">{[c.project !== project && c.project, say('{turn_count} message[s]', { turn_count: num(c.turn_count || 0) }), !c.complete && say('incomplete source')].filter(Boolean).join(', ')}</span>
          </span>
          <span className="item-meta"><Agent name={c.agent} /></span>
        </Link>
        {action?.(c)}
      </div>
      {c.repeats > 0 && <button type="button" className="conv-again" aria-expanded={open} onClick={() => setOpen((o) => !o)}>{open ? say('Close') : say('{repeats} more of the same kind', { repeats: num(c.repeats) })}</button>}
      {open && data && <div className="conv-repeats">{data.items.map((r) => <Link key={r.hash} to={`/arsiv/konusma/${r.hash}`}><span className="tnum">{time(r.last_at)}</span><span>{r.title}</span></Link>)}</div>}
    </div>
  );
}
