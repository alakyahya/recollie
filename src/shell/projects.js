import { useMemo } from 'react';
import { useQuery } from '../lib/store.js';
import { at } from '../lib/data.js';
import { usePrefs } from './prefs.js';

/** The projects in the order in which they were worked on; the pinned ones first. */
export function useProjects() {
  const { data } = useQuery(at.projects);
  const { data: stats } = useQuery(at.projectStats);
  const { pinnedProjects } = usePrefs();
  return useMemo(() => (data?.items || []).map((p) => ({ ...p, ...stats?.projects?.[p.title], last: stats?.projects?.[p.title]?.last_activity || '', pinned: pinnedProjects.includes(p.id) }))
    .sort((a, b) => b.pinned - a.pinned || b.last.localeCompare(a.last)), [data, stats, pinnedProjects]);
}
