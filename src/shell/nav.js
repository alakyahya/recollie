import { say } from '../lib/lang.js';

// Three areas and the projects. Everything else is a part of one of them or stands in the settings.
export const AREAS = [
  { key: 'now', path: '/', label: say('Now'), match: (p) => p === '/' },
  { key: 'memory', path: '/hafiza', label: say('Memory'), match: (p) => p.startsWith('/hafiza') },
  { key: 'history', path: '/takvim', label: say('History'), match: (p) => p.startsWith('/takvim') || p.startsWith('/gun') || p.startsWith('/arsiv') },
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
