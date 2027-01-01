import { say } from '../lib/lang.js';

// What the menu shows, in its order. On a phone the first ones stand at the bottom and the rest behind "More".
export const AREAS = [
  { key: 'now', path: '/', label: say('Now'), first: true, match: (p) => p === '/' },
  { key: 'tasks', path: '/projeler/isler', label: say('All tasks'), match: (p) => p.startsWith('/projeler/isler') },
  { key: 'memory', path: '/hafiza', label: say('Memory'), first: true, match: (p) => p.startsWith('/hafiza') && p !== '/hafiza/atlas' },
  { key: 'atlas', path: '/atlas', label: say('Atlas'), match: (p) => p === '/atlas' || p === '/hafiza/atlas' },
  { key: 'history', path: '/takvim', label: say('History'), first: true, match: (p) => p.startsWith('/takvim') || p.startsWith('/hafta') || p.startsWith('/gun') },
  { key: 'conversations', path: '/arsiv', label: say('All conversations'), match: (p) => p === '/arsiv' || p.startsWith('/arsiv/konusma') },
  { key: 'archive', path: '/arsiv/dosyalar', label: say('Files and archive'), match: (p) => p.startsWith('/arsiv/') },
];
const OTHERS = [
  { key: 'projects', label: say('Projects'), match: (p) => p.startsWith('/projeler') },
  { key: 'search', label: say('Search'), match: (p) => p.startsWith('/ara') },
  { key: 'settings', label: say('Settings'), match: (p) => p.startsWith('/ayarlar') || p.startsWith('/sistem') },
  { key: 'welcome', label: say('Welcome'), match: (p) => p.startsWith('/merhaba') },
];

export const areaFor = (path) => [...AREAS, ...OTHERS].find((a) => a.match(path));

export const panelParam = (type, id) => `${type}:${id}`;
export function parsePanel(value) {
  if (!value) return null;
  const index = value.indexOf(':');
  if (index < 0) return null;
  return { type: value.slice(0, index), id: value.slice(index + 1) };
}
