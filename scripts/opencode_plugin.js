// Recollie: with every message of the person it asks the memory on this computer whether something in it fits, and puts that beside the message.
// connect.py writes this file, fills in the two lines below and takes the file away again. Whatever goes wrong, it says nothing.
import { readFile } from 'node:fs/promises';

const PAGE = '@PAGE@';
const TOKEN = '@TOKEN@';

async function ask(event, prompt, cwd, session) {
  const token = (await readFile(TOKEN, 'utf8')).trim();
  const answer = await fetch(PAGE + '/api/recall', {
    method: 'POST', signal: AbortSignal.timeout(2500), headers: { 'Content-Type': 'application/json', 'X-Recollie-Token': token },
    body: JSON.stringify({ event, prompt: prompt.slice(0, 20000), cwd, session, agent: 'OpenCode' }),
  });
  return answer.ok ? (await answer.json()).text || '' : '';
}

export const Recollie = async ({ directory }) => {
  const begun = new Set();
  return {
    'chat.message': async (input, output) => {
      try {
        const own = output.parts.filter((part) => part.type === 'text' && !part.synthetic && !part.ignored), last = own.at(-1), session = input.sessionID;
        if (!last) return;
        const said = [];
        if (!begun.has(session)) { said.push(await ask('SessionStart', '', directory, session)); begun.add(session); }
        said.push(await ask('UserPromptSubmit', own.map((part) => part.text).join('\n'), directory, session));
        const text = said.filter(Boolean).join('\n');
        // Synthetic: the agent reads it, and it does not stand in the conversation as the words of the person.
        if (text) output.parts.push({ id: last.id + 'r', sessionID: last.sessionID, messageID: last.messageID, type: 'text', text, synthetic: true });
      } catch { /* a message never waits for the memory */ }
    },
  };
};
