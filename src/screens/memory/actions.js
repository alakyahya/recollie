// What is decided about a record from more than one screen. Each decision can be taken back from the message that confirms it.
import { say } from '../../lib/lang.js';
import { api, patch, post } from '../../lib/api.js';
import { at } from '../../lib/data.js';
import { reload } from '../../lib/store.js';

const change = async (record, values) => patch(`/api/notes/${encodeURIComponent(record.id)}`, { ...values, expectedRevision: record.revision });
const fresh = (id) => api(at.record(id));

/** Runs a change and offers the way back; `back` are the values from before. */
async function decide(record, values, back, said, toast, list) {
  try {
    const saved = await change(record, values);
    toast(said, { timeout: 8000, action: { label: say('Undo'), run: async () => {
      try { await change(await fresh(saved.id), back); } catch (error) { toast(error.message, { tone: 'error' }); }
    } } });
    return true;
  } catch (error) {
    toast(error.message, { tone: 'error' });
    if (list) reload(list);
    return false;
  }
}

/** From now on the agents know it; `project` says where it holds when that was not clear. */
export const approve = (record, project, toast) => decide(record, { status: 'Geçerli', project, triage_locked: true }, { status: record.status, project: record.project, triage_locked: false },
  say('Your agents know this from now on'), toast);
/** The agents are not told it any more. Its conversation stays where it is. */
export const leaveOut = (record, toast) => decide(record, { excluded_curation: true, exclude_reason: say('The person did not take this into lasting memory.'), triage_locked: true },
  { excluded_curation: false, exclude_reason: '', status: record.status }, say('Your agents are not told this any more'), toast);
export const holdsIn = (record, project, toast) => decide(record, { project }, { project: record.project }, say('Saved'), toast);

export const teach = (text, project = 'Genel') => post('/api/notes', { title: text, body: text, kind: 'Kural', status: 'Geçerli', project });
