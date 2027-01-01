"""Did it help? What agents were told without having asked (Store.recall) is kept here record by record, and looked at once the answer stands
in the conversation: when words that only the record brought in turn up in it, the record left a trace. That is a sign and no proof.

The person can say of any of them that it did not fit. That counts: this record needs more to come again by itself, and when it happens more
often, everything does. A record that came again and again without a trace is held back, too. It is never taken out of the memory, and an
agent that asks still finds it.
"""
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Body, HTTPException

from .agent_protocol_v2 import canonical_agent
from .core import TZ, now, source_time, terms, unpack
from .lang import say
from .readcache import answer, remember
from .relevance import COMMON, alike

router = APIRouter(prefix='/api/v3/told')
STORE = None
KEEP = 5000
WAIT = 600  # an answer can take a while
GIVEN_UP = 3 * 86400  # no conversation was found for it by then
OFTEN = 4  # so many times without a trace, and the record is held back
MONTH = timedelta(days=30)


def setup(store):
    global STORE
    STORE = store
    with store.lock:
        store.db.execute('''CREATE TABLE IF NOT EXISTS told(id INTEGER PRIMARY KEY, at TEXT, agent TEXT, session_id TEXT, project TEXT, query TEXT, note_id TEXT,
            trace INTEGER, wrong INTEGER DEFAULT 0)''')
        store.db.execute('CREATE INDEX IF NOT EXISTS told_note ON told(note_id)')
        store.db.commit()
        store.watch('told')
    store.hold, store.noticed = hold, add


def add(agent, session, project, query, ids):
    with STORE.lock:
        STORE.db.executemany('insert into told(at,agent,session_id,project,query,note_id) values(?,?,?,?,?,?)', [(now(), agent, session, project, query[:300], id) for id in ids])
        STORE.db.execute('delete from told where id<=(select max(id) from told)-?', (KEEP,))
        STORE.db.commit()


# ---- what it changes ---------------------------------------------------------------------
def holds():
    """(how much surer everything has to be, {record: how much surer this one has to be})"""
    def build():
        since, counts, wrong = (datetime.now(timezone.utc) - MONTH).isoformat(), defaultdict(Counter), 0
        for r in STORE.reader().execute('select at,note_id,trace,wrong from told'):
            counts[r['note_id']]['wrong'] += r['wrong']
            if r['trace'] is not None and not r['wrong']:
                counts[r['note_id']]['trace' if r['trace'] else 'none'] += 1
            wrong += r['wrong'] and r['at'] > since
        each = {id: min(.5, .2 * c['wrong'] + (.15 if c['none'] >= OFTEN and not c['trace'] else 0)) for id, c in counts.items()}
        return min(.2, .03 * max(0, wrong - 1)), {id: more for id, more in each.items() if more}
    return remember(STORE, 'told-holds', ('told', '@day'), build)


def hold(id):
    everything, each = holds()
    return everything + each.get(id, 0)


# ---- whether it left a trace -------------------------------------------------------------
def look():
    """Judge what was told and has its answer by now."""
    rows = STORE.reader().execute('select * from told where trace is null and at<?', (datetime.fromtimestamp(time.time() - WAIT, timezone.utc).isoformat(),)).fetchall()
    if not rows:
        return 0
    places, judged = {}, []
    for s in STORE.sessions():
        places[s['session_id']] = s['hash']
    by_session = defaultdict(list)
    for r in rows:
        by_session[r['session_id']].append(r)
    notes = {n['id']: n for n in STORE.records()}
    for session, told in by_session.items():
        turns = unpack(STORE.reader().execute('select messages from conversations where hash=?', (places[session],)).fetchone()[0]) if session in places else []
        for r in told:
            at, note = source_time(r['at']), notes.get(r['note_id'])
            said, over = after(turns, at)
            if note and said and (over or time.time() - at > 6 * WAIT):
                judged.append((trace(note, r['query'], said), r['id']))
            elif time.time() - at > GIVEN_UP:
                judged.append((-1, r['id']))  # nobody will know
    if judged:
        with STORE.lock:
            STORE.db.executemany('update told set trace=? where id=?', judged)
            STORE.db.execute('delete from told where trace=-1 and wrong=0')
            STORE.db.commit()
    return len(judged)


def after(turns, at):
    """What the agent said between this moment and the next message of the person, and whether that message has come."""
    said = []
    for t in turns:
        when = source_time(t.get('time'))
        if t['role'] == 'user' and when > at + 2 and said:
            return ' '.join(said), True
        if t['role'] == 'assistant' and when >= at - 2:
            said.append(t.get('text') or '')
    return ' '.join(said), False


def trace(note, query, said):
    """1 when words that the record has and the question had not stand in the answer: two of them, or a number that nobody could guess.
    0 when they do not, and -1 when the record has no such word."""
    asked, heard = set(terms(query)), set(terms(said))
    own = {word for word in terms(note['title'] + ' ' + (note.get('body') or '')) if word not in COMMON and (len(word) > 3 or word.isdigit() and len(word) > 1 and word[:2] not in ('19', '20'))}
    own = {word for word in own if not any(alike(word, one) for one in asked)}
    found = {word for word in own if word in heard or any(alike(word, one) >= .75 for one in heard)}
    return int(any(word.isdigit() for word in found) or len(found) >= min(2, len(own))) if own else -1


# ---- what the person sees ----------------------------------------------------------------
@router.get('')
def week_answer():
    return answer(STORE, 'told', ('told', 'notes', '@day'), week)


def since(days):
    first = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
    return first.astimezone(timezone.utc).isoformat()


def numbers(start, end='9999'):
    """What was told between two moments: how often, how many records, and what became of it."""
    rows = [dict(r) for r in STORE.reader().execute('select * from told where at>=? and at<? order by at desc,id desc', (start, end))]
    judged = [r for r in rows if r['trace'] is not None or r['wrong']]
    return rows, {'times': len({(r['session_id'], r['at'][:19]) for r in rows}), 'records': len({r['note_id'] for r in rows}), 'judged': len(judged),
                  'helped': sum(r['trace'] == 1 and not r['wrong'] for r in judged), 'wrong': sum(r['wrong'] for r in rows),
                  'agents': [{'agent': name, 'times': n} for name, n in Counter(canonical_agent(r['agent']) for r in rows).most_common()]}


def week():
    rows, found = numbers(since(7))
    notes = {n['id']: n for n in STORE.records()}
    everything, each = holds()
    days = Counter(datetime.fromisoformat(r['at']).astimezone(TZ).date().isoformat() for r in rows)
    ever = defaultdict(Counter)
    for r in STORE.reader().execute('select note_id,trace,wrong from told'):
        ever[r['note_id']]['times'] += 1
        ever[r['note_id']]['helped'] += r['trace'] == 1 and not r['wrong']
        ever[r['note_id']]['judged'] += r['trace'] is not None or r['wrong']
        ever[r['note_id']]['wrong'] += r['wrong']

    def shown(id):
        n = notes[id]
        return {'id': id, 'title': n['title'], 'project': n['project'], 'kind': n.get('kind'), **ever[id], 'held': id in each}
    useless = sorted((id for id, c in ever.items() if id in notes and not notes[id].get('superseded_by') and not notes[id].get('excluded_curation') and not c['helped'] and (c['wrong'] or c['judged'] >= OFTEN)),
                     key=lambda id: (-ever[id]['wrong'], -ever[id]['times']))
    last = [{**{key: r[key] for key in ('id', 'at', 'query', 'trace', 'wrong')}, 'agent': canonical_agent(r['agent']), 'record': shown(r['note_id'])} for r in rows if r['note_id'] in notes][:60]
    first = datetime.now(TZ).date() - timedelta(days=6)
    return {**found, 'days': [{'day': (day := (first + timedelta(days=i)).isoformat()), 'records': days[day]} for i in range(7)], 'last': last, 'useless': [shown(id) for id in useless[:12]],
            'stricter': everything > 0, 'latest': rows[0]['at'] if rows else None}


@router.get('/record/{identifier}')
def record_answer(identifier: str):
    return answer(STORE, ('told', identifier), ('told',), lambda: {'items': [
        {**{key: r[key] for key in ('id', 'at', 'query', 'trace', 'wrong')}, 'agent': canonical_agent(r['agent'])}
        for r in STORE.reader().execute('select * from told where note_id=? order by id desc limit 6', (identifier,))]})


@router.post('/{identifier}')
def judge(identifier: int, data: dict = Body(...)):
    """{"wrong": true} says that it did not fit."""
    with STORE.lock:
        done = STORE.db.execute('update told set wrong=? where id=?', (int(bool(data.get('wrong'))), identifier)).rowcount
        STORE.db.commit()
    if not done:
        raise HTTPException(404, say('The record was not found.'))
    return {'id': identifier, 'wrong': bool(data.get('wrong'))}
