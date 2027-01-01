"""Decisions that speak against each other.

A person changes their mind, and then two records stand in the memory that cannot both hold. Every record that is new or changed is laid
beside the ones of its project that are nearest to it, and a model says which of them contradict each other. When it is sure and the newer
one weighs at least as much, the newer one takes the place of the older one (the steward's log can undo it). Otherwise the two are
connected as "contradicts", and that is one question for the person. What was decided about a pair once is never looked at again:
any relation between the two says so.
"""
import json
from datetime import datetime, timezone
from operator import mul

from fastapi import APIRouter, Body, HTTPException

from . import ai, memory_v2, relevance
from .core import Conflict, now, source_time, terms, unpack_one
from .lang import say, spoken
from .readcache import answer, remember
from .sources import digest

router = APIRouter(prefix='/api/v3/contradictions')
STORE = None
TOGETHER = 30  # new records in one question
BESIDE = 6  # older ones that each of them is laid beside
NEAR = .3  # records that mean less alike than this are about different things
GENERAL = ('Genel', 'Genel tercihler')
SYSTEM = '''You look after the long-term memory that AI agents read before they work for one person. People change their minds, and then an old decision and a new one stand there side by side.
You get records with their dates, and for some of them the numbers of the records to compare them with. Find the pairs that contradict each other.

Two records contradict each other only when nobody could follow both at the same time: the same thing is decided in two different ways (one colour and another for the same cover, "always ask first" and "never ask", two different prices, hosts or names for the same thing).
No contradiction: one adds a detail to the other; they are about different things, parts, cases or phases; one is the exception to the other; one is a plan and the other its result; both say the same in other words; one is a rule for everything and the other a choice for one thing.
Most lists hold no contradiction at all. Leave out every pair you would have to explain away.

"sure" is true only when the newer record is clearly the person's later decision about the very same thing, so that the older one no longer holds and nothing else in it is still of use. Otherwise it is false, and the person is asked.
Answer with JSON only: {"pairs": [{"a": number, "b": number, "sure": true | false, "about": "what both decide, two to five words in LANGUAGE", "why": "one short sentence in LANGUAGE: what the older one says and what the newer one says"}]}. {"pairs": []} when there are none.'''


def setup(store):
    global STORE
    STORE = store


def said_at(note):
    """When the person said it last, in seconds: the time of the message it rests on, or else when the record was made."""
    moments = []
    for source in note.get('sources') or []:
        if source.get('conversation') and isinstance(source.get('turn'), int):
            row = STORE.reader().execute('select messages from conversations where hash=?', (STORE.resolve_conversation(source['conversation']),)).fetchone()
            message = unpack_one(row[0], source['turn']) if row else None
            moments.append(source_time((message or {}).get('time')))
    latest = max(moments, default=float('-inf'))
    return latest if latest != float('-inf') else max(0, source_time(note.get('createdAt') or note.get('date')))


def weight(note):
    """How much the word behind a record weighs: 2 the person wrote or approved it, 1 they said it in a conversation, 0 somebody understood it so."""
    if note.get('reviewed_by') == 'user' or note.get('pinned') or note.get('evidence_class') == 'human_note':
        return 2
    return int(note.get('reviewed_by') == 'explicit_user_evidence')


def mark(note):
    return digest('\n'.join((note['project'], note['title'], (note.get('body') or '')[:600])))[:20]


def kin(note, others, index):
    """The records that are about the same thing as this one, the nearest first."""
    vectors = STORE.meaning.vectors if STORE.meaning else {}
    if note['id'] in vectors:
        own = vectors[note['id']][1]
        near = sorted(((sum(map(mul, own, vectors[o['id']][1])), o['id']) for o in others if o['id'] in vectors), reverse=True)
        found = [id for worth, id in near if worth > NEAR]
    else:
        found = []
    if len(found) < BESIDE:
        fits = index.look(list(dict.fromkeys(terms(note['title'] + ' ' + (note.get('body') or '')[:300])))[:40])
        ids = {o['id'] for o in others}
        found += [id for id, fit in sorted(fits.items(), key=lambda one: -one[1].points) if id in ids and id not in found]
    return found[:BESIDE]


def related():
    """The pairs that are connected already."""
    return {frozenset((r['from_id'], r['to_id'])) for r in STORE.reader().execute('select from_id,to_id from relationships')}


def waiting():
    """The new and changed records, and for each the ones to compare it with: [(record, [ids])]; and the memo with everything that was looked at."""
    notes = [n for n in STORE.current_notes() if n.get('kind') != 'Not']
    memo = STORE.base / 'contradictions-checked.json'
    try:
        checked = json.loads(memo.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        checked = {}
    checked = {n['id']: checked[n['id']] for n in notes if n['id'] in checked}
    projects = {}
    for n in notes:
        projects.setdefault('Genel' if n['project'] in GENERAL else n['project'], []).append(n)
    index, known, found = relevance.Index(notes, terms), related(), []
    for records in projects.values():
        for n in records:
            if checked.get(n['id']) != mark(n):
                beside = [id for id in kin(n, [o for o in records if o is not n], index) if frozenset((n['id'], id)) not in known]
                known |= {frozenset((n['id'], id)) for id in beside}  # two new records are laid beside each other once
                found.append((n, beside))
    return found, checked, memo


def job():
    """One question per run, about the records that came or changed since the last one."""
    found, checked, memo = waiting()
    asked, seen = [], []
    for n, beside in found:
        if beside and len(asked) == TOGETHER:
            break
        seen.append(n)
        if beside:
            asked.append((n, beside))
    changed = look(asked) if asked else 0
    if seen:
        memo.write_text(json.dumps({**checked, **{n['id']: mark(n) for n in seen}}), encoding='utf-8')
    return changed


def look(asked):
    ids = list(dict.fromkeys(id for n, beside in asked for id in (n['id'], *beside)))
    notes = {id: STORE.note(id) for id in ids}
    numbers, moments = {id: i for i, id in enumerate(ids, 1)}, {id: said_at(n) for id, n in notes.items()}
    records = [{'number': numbers[id], 'date': datetime.fromtimestamp(moments[id], timezone.utc).date().isoformat(), 'project': n['project'], 'kind': n.get('kind'),
                'title': n['title'][:160], 'text': ' '.join((n.get('body') or '').split())[:500]} for id, n in notes.items()]
    prompt = json.dumps({'records': records, 'compare': {str(numbers[n['id']]): [numbers[id] for id in beside] for n, beside in asked}}, ensure_ascii=False)
    answered = ai.ask_json('steward', prompt, SYSTEM.replace('LANGUAGE', spoken()))[0]
    if not isinstance(answered, dict) or not isinstance(answered.get('pairs'), list):
        raise ai.AIError(say('The answer was not in the expected form.'))
    laid, changed, gone = {frozenset((n['id'], id)) for n, beside in asked for id in beside}, 0, set()
    for pair in answered['pairs']:
        try:
            places = [int(pair[key]) for key in 'ab']
            if min(places) < 1:
                continue
            one, other = (ids[place - 1] for place in places)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if frozenset((one, other)) not in laid or gone & {one, other}:
            continue
        older, newer = sorted((notes[one], notes[other]), key=lambda n: moments[n['id']])
        why = str(pair.get('why') or '').strip()[:300]
        # Only what the person said at least as clearly pushes something aside by itself, and never a rule for every project.
        if pair.get('sure') is True and moments[older['id']] < moments[newer['id']] and weight(older) <= min(1, weight(newer)) and older['project'] not in GENERAL:
            if replace(older, newer, why):
                gone.add(older['id'])
                changed += 1
        else:
            memory_v2.add_relationship(newer['id'], older['id'], 'contradicts', why or str(pair.get('about') or ''))
            changed += 1
    return changed


def replace(older, newer, why):
    from . import steward
    reason = why or say('A newer decision took its place.')
    before = {'superseded_by': None, 'valid_until': older.get('valid_until')}
    after = {'superseded_by': newer['id'], 'valid_until': older.get('valid_until') or now()}
    try:
        steward.put(older['id'], after, f"{reason} ({newer['id']})")
    except (Conflict, KeyError, ValueError):
        return False
    memory_v2.add_relationship(newer['id'], older['id'], 'supersedes', reason)
    steward.log('contradictions', older, 'replace', reason, before, after)
    return True


def taken_back(id, newer):
    """The person undid it: both hold, and nobody asks about these two again."""
    settle(newer, id, say('Both hold, the person said.'))


def settle(newer, older, why):
    with STORE.lock:
        STORE.db.execute("delete from relationships where type in ('contradicts','supersedes') and (from_id=? and to_id=? or from_id=? and to_id=?)", (newer, older, older, newer))
        STORE.db.commit()
    memory_v2.add_relationship(newer, older, 'related_to', why)


def pairs(store):
    """The open ones as {older: newer}, as long as both records hold."""
    def build():
        valid = {n['id'] for n in store.current_notes()}
        return {r['to_id']: r['from_id'] for r in store.reader().execute("select from_id,to_id from relationships where type='contradicts' order by created") if {r['from_id'], r['to_id']} <= valid}
    return remember(store, 'open-contradictions', ('notes', 'relationships'), build)


@router.get('')
def contradictions_answer():
    return answer(STORE, 'contradictions', ('notes', 'relationships', 'conversations'), contradictions)


def contradictions():
    """What the person is asked: two records that cannot both hold, the newer one first."""
    def shown(id):
        n = STORE.note(id)
        source = next((s for s in n.get('sources') or [] if s.get('conversation')), {})
        return {'id': id, 'title': n['title'], 'body': (n.get('body') or '')[:400], 'revision': n.get('revision', 1), 'at': datetime.fromtimestamp(said_at(n), timezone.utc).isoformat(),
                'agent': source.get('agent') or n.get('author', '')}
    valid, items = {n['id']: n for n in STORE.current_notes()}, []
    for r in STORE.reader().execute("select * from relationships where type='contradicts' order by created"):
        if r['from_id'] in valid and r['to_id'] in valid:
            newer, older = sorted((shown(r['from_id']), shown(r['to_id'])), key=lambda n: n['at'], reverse=True)
            items.append({'id': r['id'], 'project': valid[r['from_id']]['project'], 'why': r['explanation'] or '', 'newer': newer, 'older': older})
    return {'items': items}


@router.post('/{identifier}')
def decide(identifier: str, data: dict = Body(...)):
    """{"holds": the id of the record that holds, or "both"}"""
    row = STORE.db.execute("select * from relationships where id=? and type='contradicts'", (identifier,)).fetchone()
    if not row:
        raise HTTPException(404, say('This question was answered already.'))
    ends, holds = [row['from_id'], row['to_id']], data.get('holds')
    if holds == 'both':
        settle(*ends, say('Both hold, the person said.'))
        return {'holds': 'both'}
    if holds not in ends:
        raise HTTPException(422, say('This choice is not known.'))
    gone = ends[ends.index(holds) - 1]
    done = memory_v2.supersede(gone, {'replacementId': holds, 'expectedRevision': STORE.note(gone).get('revision', 1), 'explanation': say('The person said which one holds.')})
    if isinstance(done, dict):
        with STORE.lock:
            STORE.db.execute('delete from relationships where id=?', (identifier,))
            STORE.db.commit()
    return {'holds': holds, 'gone': gone}
