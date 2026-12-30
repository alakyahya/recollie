import { say } from '../lib/lang.js';
import React, { useState } from 'react';
import { useQuery } from '../lib/store.js';
import { at } from '../lib/data.js';
import { api, post } from '../lib/api.js';
import { useToast } from './index.jsx';

/** Go on with a project in any agent. The agent opens in a window of its own and already knows where things stand. */
export function GoOn({ project, last, dark }) {
  const toast = useToast();
  const { data } = useQuery(at.goOn);
  const [busy, setBusy] = useState('');
  const agents = [...(data?.agents || [])].sort((a, b) => (b.name === last) - (a.name === last));
  async function open(agent) {
    setBusy(agent.id);
    try {
      await post(`/api/v3/projects/${encodeURIComponent(project)}/continue`, { agent: agent.id });
      toast(say('{name} opens in a window of its own', { name: agent.name }));
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(''); }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText((await api(at.handoff(project))).text);
      toast(say('Copied. Paste it into any agent.'));
    } catch { toast(say('Could not be copied'), { tone: 'error' }); }
  }
  const second = `btn btn-lg ${dark ? 'btn-ghost' : ''}`;
  return (
    <div className="go-on">
      {agents.map((a, i) => (
        <button key={a.id} type="button" className={i ? second : `btn btn-lg ${dark ? 'btn-amber' : 'btn-primary'}`} disabled={Boolean(busy)} onClick={() => open(a)}>
          {i ? say('With {name}', { name: a.name }) : say('Go on with {name}', { name: a.name })}
        </button>
      ))}
      {data && <button type="button" className={agents.length ? second : `btn btn-lg ${dark ? 'btn-amber' : 'btn-primary'}`} onClick={copy}>{agents.length ? say('Copy for another') : say('Copy it for your agent')}</button>}
    </div>
  );
}
