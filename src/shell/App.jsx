import { LOCALE, say } from '../lib/lang.js';
import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useLocation, Link, navigate } from '../lib/router.js';
import { match } from '../lib/match.js';
import { at } from '../lib/data.js';
import { useLive, useQuery } from '../lib/store.js';
import { brief, num } from '../lib/format.js';
import { ToastProvider, Kbd, Button, ErrorBoundary } from '../ui/index.jsx';
import { Brand } from './Brand.jsx';
import { Pack } from './Pack.jsx';
import { Archive as Box, CalendarDays, Ellipsis, FolderOpen, House, Library, ListChecks, MessagesSquare, Plus, Search as Glass, Settings as Gear, Waypoints } from 'lucide-react';
import { coloursOf, pictureOf } from '../screens/projects/Cover.jsx';
import { useMotion } from './prefs.js';
import { AREAS, areaFor, parsePanel } from './nav.js';
import { useProjects } from './projects.js';
import { setOwnerName } from '../lib/labels.js';
import { openComposer, useUi } from './ui-state.js';
import { Inspector } from './Inspector.jsx';
import { Composer } from './Composer.jsx';
import { Now } from '../screens/now/Now.jsx';
import { Welcome } from '../screens/now/Welcome.jsx';
import { SearchPage } from '../screens/now/Search.jsx';
import { Today } from '../screens/today/Today.jsx';
import { Week } from '../screens/today/Week.jsx';
import { History } from '../screens/today/History.jsx';
import { Projects } from '../screens/projects/Projects.jsx';
import { ProjectDetail } from '../screens/projects/ProjectDetail.jsx';
import { TaskBoardPage } from '../screens/projects/TaskBoard.jsx';
import { Known } from '../screens/memory/Known.jsx';
import { Memory } from '../screens/memory/Memory.jsx';
import { Atlas } from '../screens/memory/Atlas.jsx';
import { Archive } from '../screens/archive/Archive.jsx';
import { ConversationPage } from '../screens/archive/Conversation.jsx';
import { System } from '../screens/system/System.jsx';
import { Settings } from '../screens/system/Settings.jsx';

const ROUTES = [
  ['/', () => <Now />],
  ['/merhaba', () => <Welcome />],
  ['/ara', () => <SearchPage />],
  ['/hafiza', () => <Known />],
  ['/hafiza/bekleyen', () => <Memory tab="inbox" />],
  ['/hafiza/kayitlar', () => <Memory tab="records" />],
  ['/hafiza/hatirlatma', () => <Memory tab="told" />],
  ['/atlas', () => <Atlas />],
  ['/hafiza/atlas', () => <Atlas />],
  ['/takvim', () => <History />],
  ['/hafta', () => <Week />],
  ['/gun/:day', ({ day }) => <Today day={day} />],
  ['/arsiv', () => <Archive tab="conversations" />],
  ['/arsiv/konusma/:hash', ({ hash }) => <ConversationPage hash={hash} />],
  ['/arsiv/dosyalar', () => <Archive tab="files" />],
  ['/arsiv/arsivlenenler', () => <Archive tab="archived" />],
  ['/projeler', () => <Projects />],
  ['/projeler/isler', () => <TaskBoardPage />],
  ['/projeler/:id', ({ id }) => <ProjectDetail key={id} id={id} />],
  ['/ayarlar', () => <Settings />],
  ['/sistem', () => <System tab="agents" />],
  ['/sistem/kahya', () => <System tab="steward" />],
  ['/sistem/saglik', () => <System tab="health" />],
  ['/sistem/depolama', () => <System tab="storage" />],
  ['/sistem/kaynaklar', () => <System tab="sources" />],
  ['/sistem/ayarlar', () => <Settings />],
];

function resolve(path) {
  for (const [pattern, render] of ROUTES) {
    const params = match(pattern, path);
    if (params) return render(params);
  }
  return <NotFound />;
}

function NotFound() {
  return (
    <div className="page narrow">
      <div className="page-head"><h1>{say('There is no such page')}</h1><p>{say('The address may have changed. Go to the start page and continue from there.')}</p></div>
      <div><Button variant="primary" onClick={() => navigate('/')}>{say('To the start page')}</Button></div>
    </div>
  );
}

/** Only what somebody has to know: that the service is gone, or that it is reading. */
function LiveState() {
  const { lost, status } = useLive();
  if (lost) return <p className="live" role="status"><strong>{say('No connection to the service')}</strong><br />{say('Trying again')}</p>;
  if (status?.running && status.sources_total > 20) return <p className="live" title={status.phase}>{say('Reading {done} of {total}', { done: num(status.sources_done), total: num(status.sources_total) })}</p>;
  return null;
}

const BESIDE = 9; // and never more than there is room for: the menu does not scroll
const ROW = { pictured: 50, plain: 42 }; // with the space below it (shell.css)
const SIGNS = { now: House, tasks: ListChecks, memory: Library, atlas: Waypoints, history: CalendarDays, conversations: MessagesSquare, archive: Box, projects: FolderOpen };

/** A project in the menu, with a mark in its colours. A picture of its own lies behind the name. */
function SideProject({ project, cover, open }) {
  const moving = useMotion();
  const [ground, , , letters] = coloursOf(project.title);
  return (
    <Link to={`/projeler/${project.id}`} className={`side-project ${cover?.url ? 'pictured' : ''}`} aria-current={open ? 'page' : undefined}>
      {cover?.url ? <img src={pictureOf(cover, moving)} alt="" /> : <i style={{ background: ground, color: letters }} aria-hidden="true">{[...project.title][0].toLocaleUpperCase(LOCALE)}</i>}
      <span>{project.title}</span><small>{project.last && brief(project.last)}</small>
    </Link>
  );
}

function Side({ path }) {
  const projects = useProjects();
  const { data: overview } = useQuery(at.overview);
  const { data: settings } = useQuery(at.settings);
  const { data: covers } = useQuery(at.covers);
  const area = areaFor(path)?.key;
  const open = projects.findIndex((p) => path === `/projeler/${p.id}`);
  const list = useRef(null);
  const [room, setRoom] = useState(0);
  useLayoutEffect(() => {
    const look = new ResizeObserver(([entry]) => setRoom(entry.contentRect.height));
    look.observe(list.current);
    return () => look.disconnect();
  }, []);
  // The open project always stands there; the others in the order of their last activity, as many as fit.
  const wanted = open >= 0 ? [projects[open], ...projects.filter((_, i) => i !== open)] : projects;
  let left = room;
  const fitting = new Set();
  for (const p of wanted.slice(0, BESIDE)) {
    left -= covers?.covers[p.id]?.url ? ROW.pictured : ROW.plain;
    if (left < -4) break;
    fitting.add(p.id);
  }
  const shown = projects.filter((p) => fitting.has(p.id));
  const agents = (settings?.agents || []).filter((a) => a.read && a.installed);
  const review = overview?.counts?.review;
  return (
    <header className="side">
      <Brand />
      <Link to="/ara" className="side-search" aria-current={area === 'search' ? 'page' : undefined}><Glass className="only-narrow" aria-hidden="true" /><span>{say('Search everything')}</span><Kbd>Ctrl K</Kbd></Link>
      <nav className="side-nav" aria-label={say('Main navigation')}>
        {AREAS.map((a) => {
          const Sign = SIGNS[a.key];
          return <Link key={a.key} to={a.path} aria-current={area === a.key ? 'page' : undefined}>
            <Sign aria-hidden="true" /><span>{a.label}</span>{a.key === 'memory' && review > 0 && <small title={say('records waiting for your review')}>{num(review)}</small>}
          </Link>;
        })}
      </nav>
      <nav className="side-nav side-projects" aria-labelledby="side-projects">
        <div className="side-head">
          <Link to="/projeler" className="side-title" id="side-projects" aria-current={path === '/projeler' ? 'page' : undefined}><span>{say('Projects')}</span></Link>
          <button type="button" className="side-add" aria-label={say('Add a project')} title={say('Add a project')} onClick={() => openComposer('project')}><Plus aria-hidden="true" /></button>
        </div>
        <div className="side-list" ref={list}>{shown.map((p) => <SideProject key={p.id} project={p} cover={covers?.covers[p.id]} open={path === `/projeler/${p.id}`} />)}</div>
        {projects.length > shown.length && <Link to="/projeler" className="side-all">{say('All {n} projects', { n: num(projects.length) })}</Link>}
      </nav>
      <div className="side-foot">
        <LiveState />
        {agents.length > 0 && <Pack agents={agents} />}
        <nav className="side-nav"><Link to="/ayarlar" aria-current={area === 'settings' ? 'page' : undefined}><Gear aria-hidden="true" /><span>{say('Settings')}</span>{settings?.new_version && <small className="new-version">{say('New version')}</small>}</Link></nav>
      </div>
    </header>
  );
}

/** On a phone the areas stand at the bottom, where the thumb is. The projects are found on their page. */
function Bar({ path }) {
  const { data: overview } = useQuery(at.overview);
  const area = areaFor(path)?.key;
  const [more, setMore] = useState(false);
  useEffect(() => { setMore(false); }, [path]);
  const rest = AREAS.filter((a) => !a.first);
  return (
    <>
    {more && <div className="bar-veil" onClick={() => setMore(false)} aria-hidden="true" />}
    {more && (
      <nav className="bar-more" id="bar-more" aria-label={say('More')}>
        {rest.map((a) => { const Sign = SIGNS[a.key]; return <Link key={a.key} to={a.path} aria-current={area === a.key ? 'page' : undefined}><Sign aria-hidden="true" /><span>{a.label}</span></Link>; })}
      </nav>
    )}
    <nav className="bar" aria-label={say('Main navigation')}>
      {[...AREAS.filter((a) => a.first), { key: 'projects', path: '/projeler', label: say('Projects') }].map((a) => {
        const Sign = SIGNS[a.key];
        const waiting = a.key === 'memory' && overview?.counts?.review;
        return <Link key={a.key} to={a.path} aria-current={area === a.key ? 'page' : undefined}>
          <i><Sign aria-hidden="true" />{waiting > 0 && <small title={say('records waiting for your review')}>{num(waiting)}</small>}</i><span>{a.label}</span>
        </Link>;
      })}
      <button type="button" aria-expanded={more} aria-controls="bar-more" data-on={rest.some((a) => a.key === area) || undefined} onClick={() => setMore(!more)}><i><Ellipsis aria-hidden="true" /></i><span>{say('More')}</span></button>
    </nav>
    </>
  );
}

function Shell() {
  const location = useLocation();
  const ui = useUi();
  const { data: overview } = useQuery(at.overview);
  setOwnerName(overview?.owner_name);
  const panel = parsePanel(location.search.get('panel'));
  const first = location.path === '/merhaba';

  useEffect(() => {
    const onKey = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        if (document.getElementById('search')) document.getElementById('search').select();
        else navigate('/ara');
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  useEffect(() => {
    document.title = `${areaFor(location.path)?.label || say('There is no such page')} · Recollie`;
  }, [location.path]);
  // A new install is greeted once.
  useEffect(() => { if (overview?.welcome && location.path === '/') navigate('/merhaba', { replace: true }); }, [overview?.welcome, location.path]);

  return (
    <div className={`app ${panel ? 'with-inspector' : ''} ${first ? 'first' : ''}`}>
      {globalThis.EXAMPLE && <p className="example">{say('An example with invented data. Look around, nothing can break.')} <a href="https://github.com/alakyahya/recollie">{say('Get Recollie')}</a> · {globalThis.LANGUAGE?.code === 'tr' ? <a href="../?lang=en">English</a> : <a href="tr/">Türkçe</a>}</p>}
      <a className="sr-only" href="#main">{say('Skip to the content')}</a>
      {!first && <Side path={location.path} />}
      <main className="main" id="main"><ErrorBoundary resetKey={location.path}>{resolve(location.path)}</ErrorBoundary></main>
      {!first && <Bar path={location.path} />}
      {panel && <ErrorBoundary resetKey={location.search.get('panel')}><Inspector panel={panel} /></ErrorBoundary>}
      {ui.composer && <Composer {...ui.composer} />}
    </div>
  );
}

export function App() {
  return <ToastProvider><Shell /></ToastProvider>;
}
