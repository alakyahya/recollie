// Per-device interface preferences (theme, density, the dog of the logo). Data never lives here.
import { useSyncExternalStore } from 'react';

import { DOGS, tabIcon } from './brand.js';

const KEY = 'recollie.prefs';
const USUAL = { theme: 'system', density: 'comfortable', pinnedProjects: [], dog: 'classic' };
const listeners = new Set();
let prefs = read();

function read() {
  try {
    const kept = { ...USUAL, ...JSON.parse(localStorage.getItem(KEY) || '{}') };
    return DOGS.includes(kept.dog) ? kept : { ...kept, dog: USUAL.dog };
  } catch {
    return USUAL;
  }
}

export function applyPrefs(value = prefs) {
  const root = document.documentElement;
  if (value.theme === 'system') root.removeAttribute('data-theme');
  else root.setAttribute('data-theme', value.theme);
  root.setAttribute('data-density', value.density);
  const icon = tabIcon(value.dog);
  document.querySelector('link[rel="icon"]')?.setAttribute('href', icon);
  try { localStorage.setItem('recollie.icon', icon); } catch { /* the next visit starts with the usual icon */ }
}

export function setPrefs(patch) {
  prefs = { ...prefs, ...(typeof patch === 'function' ? patch(prefs) : patch) };
  try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* private mode: keep in memory */ }
  applyPrefs();
  for (const listener of listeners) listener();
}

export function usePrefs() {
  return useSyncExternalStore((listener) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  }, () => prefs);
}

/** Drawings move unless the person paused them here or asked the system for less motion. */
export function useMotion() {
  const prefs = usePrefs();
  return prefs.motion ?? !matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function effectiveTheme(value = prefs.theme) {
  if (value !== 'system') return value;
  return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}
