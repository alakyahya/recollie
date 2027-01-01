import { say } from '../../lib/lang.js';
import React, { useMemo } from 'react';
import { useQuery } from '../../lib/store.js';
import { at, INBOX, NEWEST } from '../../lib/data.js';
import { Link } from '../../lib/router.js';
import { dayKey, num, plain, relative, titleIsText } from '../../lib/format.js';
import { projectName } from '../../lib/labels.js';
import { ErrorNotice, Skeleton, useToast } from '../../ui/index.jsx';
import { GoOn } from '../../ui/goon.jsx';
import { opens } from '../../shell/ui-state.js';
import { useProjects } from '../../shell/projects.js';
import { approve, holds, leaveOut } from '../memory/actions.js';
import { Helper } from '../../shell/Helper.jsx';

/** What was worked on last, what comes next there, what Recollie is unsure about and what it learned. */
export function Now() {
  const projects = useProjects();
  const { data: mine, loading, error, reload } = useQuery(at.mine);
  const { data: workspace } = useQuery(at.workspace);
  const { data: overview } = useQuery(at.overview);
  const lately = useMemo(() => [...projects].sort((a, b) => b.last.localeCompare(a.last)), [projects]);
  const talks = mine?.items || [];
  const talk = talks.find((c) => projects.some((p) => p.title === c.project));
  const current = projects.find((p) => p.title === talk?.project) || lately[0];
  const next = (p) => p.next_step || (workspace?.tasks || []).find((t) => t.project_id === p.id && t.status !== 'done' && !t.archived)?.title;
  if (loading) return <div className="page"><Skeleton rows={6} /></div>;
  if (!current) return <Beginning reading={overview?.counts?.conversations} error={error} reload={reload} />;
  const said = talks.find((c) => c.project === current.title);
  const others = lately.filter((p) => p.id !== current.id && p.last).slice(0, 5);
  return (
    <div className="page">
      <section className="main-card">
        <div className="main-card-head">
          <h1><Link to={`/projeler/${current.id}`}>{say('Go on with {project}', { project: current.title })}</Link></h1>
          {said && <span>{say('{when}, with {agent}', { when: relative(said.last_at), agent: said.agent })}</span>}
        </div>
        <div className="main-card-facts">
          {said && <div><h2>{say('What you talked about last')}</h2><p><Link to={`/arsiv/konusma/${said.hash}`}>{plain(said.title)}</Link></p></div>}
          <div className="next"><h2>{current.blocker ? say('In the way') : say('Next')}</h2><p>{current.blocker || next(current) || say('Nothing is written down yet. Ask the agent where you stopped.')}</p></div>
        </div>
        <GoOn project={current.id} last={said?.agent || current.top_agent} dark />
      </section>
      <AtYourSide />
      <div className="two">
        <Learned />
        {others.length > 0 && (
          <section className="section">
            <div className="section-head"><h2>{say('Your other projects')}</h2></div>
            <div className="rows">
              {others.map((p) => (
                <Link key={p.id} to={`/projeler/${p.id}`} className="row-link">
                  <strong className="big">{p.title}</strong>
                  <small>{[p.top_agent, relative(p.last)].filter(Boolean).join(', ')}</small>
                  {(next(p) || p.purpose) && <span className="clamp-2">{next(p) ? say('Next: {step}', { step: next(p) }) : p.purpose}</span>}
                </Link>
              ))}
            </div>
          </section>
        )}
        <section className="section talks-last">
          <div className="section-head"><h2>{say('Last conversations')}</h2><span className="spacer" /><Link to="/takvim" className="link">{say('All of them')}</Link></div>
          <div className="rows">
            {talks.filter((c) => c !== said).slice(0, 7).map((c) => (
              <Link key={c.hash} to={`/arsiv/konusma/${c.hash}`} className="row-link"><strong className="clamp-2">{plain(c.title)}</strong><small>{[c.project && projectName(c.project), c.agent, relative(c.last_at)].filter(Boolean).join(', ')}</small></Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

function Beginning({ reading, error, reload }) {
  return (
    <div className="page narrow">
      <Helper mood="sleeps" />
      <header className="page-head"><h1>{say('Nothing to go on with yet')}</h1>
        <p>{reading ? say('{n} conversation[s] were read, and no project is known yet. Add one, or choose in the settings who finds them.', { n: num(reading) })
          : say('Recollie looks for your conversations with your agents. The first ones show up here within a few minutes.')}</p></header>
      <ErrorNotice error={error} onRetry={reload} />
      <div className="go-on"><Link to="/ayarlar" className="btn btn-lg btn-primary">{say('Open the settings')}</Link></div>
    </div>
  );
}

/** The dog: with a question while one waits, otherwise with what it last brought. One thing at a time. */
function AtYourSide() {
  const { data: inbox } = useQuery(INBOX);
  const { data: against } = useQuery(at.contradictions);
  const { data: told } = useQuery(at.told);
  if (!inbox || !against || !told) return null;
  if (against.items.length) return <Against pair={against.items[0]} more={against.items.length - 1} />;
  if (inbox.items.length) return <Question data={inbox} />;
  return <Quiet told={told} />;
}

/** Two decisions that cannot both hold, and nobody but the person knows which one does. */
function Against({ pair, more }) {
  const toast = useToast();
  const side = (record, when) => (
    <div>
      <small>{when}, {relative(record.at)}</small>
      <button type="button" className="quote clamp-3" {...opens('record', record.id)}>{plain(record.title)}</button>
    </div>
  );
  return (
    <section className="ask-card with-dog">
      <Helper mood="asks" />
      <div>
        <h2>{say('Which of these holds?')}</h2>
        <div className="against">{side(pair.older, say('Earlier'))}{side(pair.newer, say('Later'))}</div>
        <small>{projectName(pair.project)}{more > 0 && `, ${say('{n} more question[s]', { n: num(more) })}`}</small>
      </div>
      <div className="ask-answers">
        <button type="button" className="btn btn-primary" onClick={() => holds(pair, pair.newer.id, toast)}>{say('The later one')}</button>
        <button type="button" className="btn" onClick={() => holds(pair, pair.older.id, toast)}>{say('The earlier one')}</button>
        <button type="button" className="btn btn-quiet" onClick={() => holds(pair, 'both', toast)}>{say('Both')}</button>
      </div>
    </section>
  );
}

/** Nothing waits: what it did lately, and early in the week the one that is over. */
function Quiet({ told }) {
  const brought = told.latest && Date.now() - new Date(told.latest).getTime() < 864e5;
  const early = (new Date().getDay() + 6) % 7 < 3;
  const last = new Date();
  last.setDate(last.getDate() - 7);
  return (
    <section className="side-note">
      <Helper mood={brought ? 'brings' : 'sits'} />
      <p>
        {told.times > 0 ? <Link to="/hafiza/hatirlatma">{say('I reminded your agents {n} time[s] in the last seven days.', { n: num(told.times) })}</Link> : say('Nothing waits for you. I keep listening.')}
        {early && <>{' '}<Link to={`/hafta?gun=${dayKey(last)}`}>{say('Look back at last week')}</Link></>}
      </p>
    </section>
  );
}

/** A record nobody but the person can judge. */
function Question({ data }) {
  const toast = useToast();
  const items = useMemo(() => [...data.items].sort((a, b) => (b.triage?.score ?? 0) - (a.triage?.score ?? 0)), [data]);
  const one = items[0];
  const everywhere = one.project === 'Genel';
  return (
    <section className="ask-card with-dog">
      <Helper mood="asks" />
      <div>
        <h2>{say('Should your agents remember this?')}</h2>
        <button type="button" className="quote clamp-2" {...opens('record', one.id)}>{plain(titleIsText(one.title, one.excerpt) ? one.excerpt : one.title)}</button>
        <small>{[projectName(one.project), one.agent, relative(one.createdAt)].filter(Boolean).join(', ')}{items.length > 1 && <>{' · '}<Link to="/hafiza/bekleyen">{say('{n} more question[s]', { n: num(data.total - 1) })}</Link></>}</small>
      </div>
      <div className="ask-answers">
        {everywhere ? <button type="button" className="btn btn-primary" onClick={() => approve(one, 'Genel', toast)}>{say('Yes, remember it')}</button> : (
          <>
            <button type="button" className="btn btn-primary" onClick={() => approve(one, one.project, toast)}>{say('Only in {project}', { project: one.project })}</button>
            <button type="button" className="btn" onClick={() => approve(one, 'Genel', toast)}>{say('In every project')}</button>
          </>
        )}
        <button type="button" className="btn btn-quiet" onClick={() => leaveOut(one, toast)}>{say('No')}</button>
      </div>
    </section>
  );
}

function Learned() {
  const toast = useToast();
  const { data } = useQuery(NEWEST);
  const items = [...(data?.items || [])].sort((a, b) => (b.createdAt || '').localeCompare(a.createdAt || ''));
  const today = items.filter((r) => dayKey(r.createdAt) === dayKey());
  const shown = today.length ? today : items.slice(0, 4);
  return (
    <section className="section">
      <div className="section-head"><h2>{today.length ? say('Learned today') : say('Learned lately')}</h2><span className="spacer" /><Link to="/hafiza" className="link">{say('All of it')}</Link></div>
      <div className="rows">
        {shown.map((r) => (
          <div key={r.id} className="row-with">
            <button type="button" className="row-link" {...opens('record', r.id)}><strong>{plain(r.title)}</strong><small>{[projectName(r.project), r.agent, relative(r.createdAt)].filter(Boolean).join(', ')}</small></button>
            <button type="button" className="text-button" aria-label={say('Take out: {title}', { title: r.title })} onClick={() => leaveOut(r, toast)}>{say('Take out')}</button>
          </div>
        ))}
        {data && !shown.length && <p className="row-empty">{say('Nothing yet. What you clearly want to last is picked up from your conversations.')}</p>}
      </div>
    </section>
  );
}
