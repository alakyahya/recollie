import { say } from './lang.js';

// One vocabulary for the whole interface. What is stored keeps the words of the first version ("Karar", "Geçerli"); only its name here is
// in the language of the person. Other tools have written their own words for the same kinds.
const STORED = { decision: 'Karar', preference: 'Tercih', rule: 'Kural', plan: 'Plan', result: 'Sonuç', blocker: 'Engel', note: 'Not' };
export const kindValue = (kind) => STORED[kind] || kind || 'Not';
const KINDS = {
  Karar: say('Decision'), Tercih: say('Preference'), Kural: say('Rule'), Plan: say('Plan'), Sonuç: say('Result'), Engel: say('Blocker'), Not: say('Note'),
  verified_result: say('Verified result'), project: say('Project'),
};
export const kindLabel = (kind) => KINDS[kindValue(kind)] || kind;
export const KIND_OPTIONS = ['Karar', 'Tercih', 'Kural', 'Plan', 'Sonuç', 'Engel', 'Not'];

export const STATUSES = {
  Geçerli: { label: say('Valid'), tone: 'ok' },
  İncelemede: { label: say('In review'), tone: 'warn' },
  Taslak: { label: say('Draft'), tone: 'muted' },
};
export const statusLabel = (status) => STATUSES[status]?.label || status || STATUSES.Taslak.label;
/** Records of no project in particular are stored under "Genel". */
export const projectName = (project) => (project === 'Genel' ? say('General') : project);
export const projectValue = (name) => (!name || name === say('General') ? 'Genel' : name);

export const LIFECYCLE = {
  current: say('Current'), archived: say('In the archive'), superseded: say('Replaced by a newer one'), excluded: say('Left out'), all: 'Tümü',
};

export const VALIDITY = { current: say('Within its time'), scheduled: say('Starts later'), expired: say('Expired'), invalid_date: say('Wrong date') };

export const TASK_STATUS = {
  todo: { label: say('To do'), tone: 'muted' },
  doing: { label: say('In progress'), tone: 'info' },
  blocked: { label: say('Blocked'), tone: 'risk' },
  done: { label: say('Done'), tone: 'ok' },
};
export const TASK_ORDER = ['todo', 'doing', 'blocked', 'done'];
export const PRIORITY = { high: say('High'), normal: say('Normal'), low: say('Low') };

export const PROJECT_STATE = {
  unknown: say('Not said'), planned: say('Planned'), active: say('Active'), paused: say('Paused'), completed: say('Completed'),
};

/** Why a conversation is filed where it is. */
export function whyThere(rule, project) {
  if (!rule) return say('Not known yet; the next reading looks at it.');
  if (rule === 'user') return project ? say('You chose this project.') : say('You said that it has no project.');
  if (rule === 'claude') return project ? say('The conversation was read and connected to this project.') : say('The conversation was read; it belongs to no project.');
  if (!project) return say('The conversations around it have no project either.');
  return {
    agent: say('The agent in the conversation named the project.'), folder: say('Known from the name of the work folder.'), parent: say('The project of the conversation that started this one.'),
    place: say('Known from the other conversations in the same folder.'), named: say('Known from the folders named in the conversation.'), order: say('Known from earlier conversations of the same task.'),
  }[rule];
}
/** Why a card counts as no project. */
export const NO_PROJECT = {
  unspoken: say('It was only the name of a folder'), merged: say('Joined with another project'), dropped: say('The steward took it off the list'), user: say('You said that it is no project'),
};

export const RELATION_TYPES = {
  references: say('Refers to'), supports: say('Supports'), contradicts: say('Contradicts'), supersedes: say('Replaces'),
  belongs_to: say('Is part of'), mentions: say('Mentions'), related_to: say('Related to'), depends_on: say('Depends on'), produced: say('Produced'),
};

const MOOD_NAMES = {
  Sakin: say('Calm'), Odaklı: say('Focused'), Enerjik: say('Energetic'), Yorgun: say('Tired'), Kaygılı: say('Worried'), Mutlu: say('Happy'), Dağınık: say('Scattered'),
};
export const MOODS = Object.keys(MOOD_NAMES);
export const moodName = (mood) => MOOD_NAMES[mood] || mood;

// Agents keep one color everywhere: badges, quote rules, charts.
const AGENTS = {
  Claude: 'claude', Codex: 'codex', Hermes: 'hermes', Antigravity: 'antigravity', Ollama: 'ollama', Gemini: 'gemini', Cursor: 'cursor', Copilot: 'copilot', OpenCode: 'opencode',
  Recollie: 'self', GabiOS: 'self', Kullanıcı: 'self', user: 'self',
};
export const agentKey = (name = '') => AGENTS[name] || 'other';
// Records the owner wrote carry their name as author; they read as the owner's own, like "Kullanıcı".
export function setOwnerName(name) { if (name && !(name in AGENTS)) AGENTS[name] = 'self'; }
export const AGENT_NOTES = {
  Claude: say('Claude Code sessions'),
  Codex: say('Codex app and command line'),
  Antigravity: say('Antigravity and Gemini CLI'),
  Hermes: say('Hermes agent gateway'),
  Cursor: say('Chats in Cursor'),
  Copilot: say('Copilot in VS Code and on the command line'),
  OpenCode: say('OpenCode sessions'),
  Ollama: say('Local Ollama models'),
  Gemini: say('Gemini transcripts'),
  'Komut satırı': say('Context readings through memory_cli.py'),
};

export const FILE_STATUS = {
  text_indexed: say('Text was read'), partial_text: say('Text was read in part'), asset_metadata: say('Only name and size'),
  binary_metadata: say('Binary file'), generated_metadata: say('Generated file'), protected_metadata: say('Protected file'),
  conversation_source: say('Conversation source'), database_metadata: say('Database'), empty_file: say('Empty file'), error: say('Could not be read'),
};

export const ROLE = { user: say('You'), assistant: say('Agent') };
