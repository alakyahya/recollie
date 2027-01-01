import { say } from '../../lib/lang.js';
import React from 'react';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { num, plain, relative, shortDay } from '../../lib/format.js';
import { projectName } from '../../lib/labels.js';
import { ErrorNotice, Facts, Skeleton, useToast } from '../../ui/index.jsx';
import { opens } from '../../shell/ui-state.js';
import { judge, leaveOut } from './actions.js';
import { api } from '../../lib/api.js';

const trace = (one) => (one.wrong ? say('did not fit, you said') : one.trace === 1 ? say('left a trace in the answer') : one.trace === 0 ? say('no trace in the answer') : say('not looked at yet'));

function Wrong({ one }) {
  const toast = useToast();
  return <button type="button" className="text-button" onClick={() => judge(one, !one.wrong, toast)}>{one.wrong ? say('It did fit') : say('Did not fit')}</button>;
}

/** The last seven days: how often something came by itself, what became of it, and what always comes for nothing. */
export function Told() {
  const toast = useToast();
  const { data, loading, error, reload } = useQuery(at.told);
  if (loading) return <Skeleton rows={6} />;
  if (error) return <ErrorNotice error={error} onRetry={reload} />;
  const most = Math.max(1, ...data.days.map((d) => d.records));
  const takeOut = async (id) => { try { await leaveOut(await api(at.record(id)), toast); } catch (e) { toast(e.message, { tone: 'error' }); } };
  return (
    <div className="stack">
      <Facts items={[
        [say('Reminded'), num(data.times), say('times in the last seven days')],
        [say('Records handed over'), num(data.records)],
        [say('Left a trace'), data.judged ? `${num(data.helped)} / ${num(data.judged)}` : '—', say('words of the record stand in the answer; a sign, no proof')],
        [say('Did not fit'), num(data.wrong), data.stricter ? say('so only what fits better comes by itself now') : ''],
      ]} />
      {data.times > 0 && (
        <div className="week-bars" role="img" aria-label={say('Records handed over on each of the last seven days')}>
          {data.days.map((d) => <div key={d.day}><span className="tnum">{d.records || ''}</span><i style={{ height: `${(d.records / most) * 90}px` }} />{shortDay(d.day)}</div>)}
        </div>
      )}
      {data.useless.length > 0 && (
        <section className="section">
          <div className="section-head"><h2>{say('Always came for nothing')}</h2></div>
          <p className="muted">{say('These are held back already: they come by themselves only when they fit very well. An agent that asks still finds them.')}</p>
          <div className="rows">
            {data.useless.map((r) => (
              <div key={r.id} className="came">
                <button type="button" className="row-link" {...opens('record', r.id)}><strong>{plain(r.title)}</strong><small>{projectName(r.project)}, {say('came {n} time[s]', { n: num(r.times) })}{r.wrong > 0 && `, ${say('{n} time[s] you said it did not fit', { n: num(r.wrong) })}`}</small></button>
                <button type="button" className="text-button" onClick={() => takeOut(r.id)}>{say('Take out')}</button>
              </div>
            ))}
          </div>
        </section>
      )}
      <section className="section">
        <div className="section-head"><h2>{say('What came last')}</h2></div>
        <div className="rows">
          {data.last.map((one) => (
            <div key={one.id} className="came" data-wrong={Boolean(one.wrong)}>
              <button type="button" className="row-link" {...opens('record', one.record.id)}><strong>{plain(one.record.title)}</strong>
                <small>{say('{agent}, {when}, for “{query}”', { agent: one.agent, when: relative(one.at), query: one.query.length > 90 ? `${one.query.slice(0, 90)}…` : one.query })}</small><small>{trace(one)}</small></button>
              <Wrong one={one} />
            </div>
          ))}
          {!data.last.length && <p className="row-empty">{say('Nothing came by itself in the last seven days. It does when a message clearly fits a record, in the agents that allow it.')}</p>}
        </div>
      </section>
    </div>
  );
}

/** In the panel of a record: where it came by itself lately. */
export function Given({ id }) {
  const { data } = useQuery(at.toldOf(id));
  if (!data?.items.length) return null;
  return (
    <div>
      <span className="label">{say('Came by itself')}</span>
      <div className="rows">
        {data.items.map((one) => <div key={one.id} className="came" data-wrong={Boolean(one.wrong)}><span className="row-link"><small>{one.agent}, {relative(one.at)}: {trace(one)}</small></span><Wrong one={one} /></div>)}
      </div>
    </div>
  );
}
