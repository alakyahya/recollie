import { say } from '../lib/lang.js';
import React, { useEffect, useRef } from 'react';
import { X, Maximize2, Waypoints } from 'lucide-react';
import { IconButton } from '../ui/index.jsx';
import { navigate, useLocation } from '../lib/router.js';
import { closePanel } from './ui-state.js';
import { RecordPanel } from '../screens/memory/RecordPanel.jsx';
import { TaskPanel } from '../screens/projects/TaskPanel.jsx';
import { PersonPanel } from '../screens/archive/PersonPanel.jsx';
import { FilePanel } from '../screens/archive/FilePanel.jsx';
import { DayPanel } from '../screens/today/DayPanel.jsx';

const TITLES = { record: say('Memory record'), task: say('Task'), person: say('Person'), file: say('File'), day: say('Day') };

export function Inspector({ panel }) {
  const ref = useRef(null);
  const { path } = useLocation();
  useEffect(() => {
    const onKey = (event) => {
      if (event.key === 'Escape' && !document.querySelector('dialog[open]') && !event.defaultPrevented) closePanel();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  useEffect(() => { ref.current?.scrollTo({ top: 0 }); }, [panel.type, panel.id]);
  const body = {
    record: <RecordPanel id={panel.id} />,
    task: <TaskPanel id={panel.id} />,
    person: <PersonPanel id={panel.id} />,
    file: <FilePanel file={panel.id} />,
    day: <DayPanel day={panel.id} />,
  }[panel.type];
  return (
    <>
      <div className="inspector-scrim" onClick={closePanel} aria-hidden="true" />
      <aside className="inspector" aria-label={TITLES[panel.type] || say('Details')}>
        <div className="inspector-head">
          <span className="label">{TITLES[panel.type] || say('Details')}</span>
          {panel.type === 'record' && path !== '/atlas' && <IconButton icon={Waypoints} label={say('Show it in the atlas')} onClick={() => navigate(`/atlas?panel=record:${panel.id}`)} />}
          {panel.type === 'record' && <IconButton icon={Maximize2} label={say('Open in the list of records')} onClick={() => navigate(`/hafiza/kayitlar?panel=record:${panel.id}`)} />}
          <IconButton icon={X} label={say('Close the panel (Esc)')} onClick={closePanel} />
        </div>
        <div className="inspector-body" ref={ref} key={`${panel.type}:${panel.id}`}>
          {body || <p className="muted">{say('This kind of detail is not known.')}</p>}
        </div>
      </aside>
    </>
  );
}
