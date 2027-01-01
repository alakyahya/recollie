"""How the records hang together: every record with the ones that belong to it, across all projects.

Finding is not judging. The numbers for meaning (meaning.py), or rare words in common where the model is not installed, say which records
could belong together; many of them only sound alike. So a model reads every such pair and says what it is: the same rule in two places
(one thing often holds for several projects), two records about the same thing, or nothing. What is nothing is not drawn. A pair nobody has
judged yet is drawn only when it is very near, and as a guess. The person can take out any of them for good; what they linked themselves
comes first and is never touched.
"""
import json
import math
import re
import threading
from array import array
from collections import Counter, defaultdict
from operator import mul

from fastapi import APIRouter, Body, HTTPException

from . import ai, api_v3
from .core import now, terms
from .lang import say, spoken
from .readcache import answer, breathe
from .sources import digest

router = APIRouter(prefix='/api/v3/atlas')
STORE = None
MOST = 1000  # records, the newest first
SHORT = 256  # the model puts what matters into the first numbers; with these the candidates are found, with all of them they are judged
CANDIDATES, LINKS = 12, 4  # kept for every record, and drawn at most while they are guesses
NEAR, NEAR_WORDS = .42, .27  # below this nothing is near
GUESS = .6  # and from here on it is worth showing before anybody judged it
BOTH = 2  # at least so many words in common
BESIDE = 5  # pairs of a record that are judged
TOGETHER, QUESTIONS = 45, 6  # pairs in one question, and questions in one run
PROJECT = 'project '  # a record can also belong to another project as a whole
SYSTEM = '''You look after the net of a person's long-term memory. Each record is a rule, a decision, a preference or a fact from one of their projects. A machine has laid pairs of records beside each other because they sound alike. Most of these pairs do NOT belong together. Say which ones do.

"same": both say the same thing, in whatever words: following one of them means following the other. The same rule often stands in several projects; that is exactly what is wanted here.
"related": they are about the very same subject, and somebody who works by one of them should know the other: it adds to it, limits it, explains it or is the exception to it. Name that subject to yourself in two to four words; when you need a wide word for it ("design", "work", "rules", "text", "always"), they are not related.
Not connected, so leave the pair out: they only share words, a tone ("never", "only", "always"), a form or a general topic; they are about different things that merely look alike (a limit of files and a limit of minutes, the order of scenes and the order of payments).

Some entries compare a record with a whole project ("project": name). Answer "concerns" only when the record really speaks about that project, for example names it or one of its parts and says something about it. An ordinary word that happens to be the name of the project does not count.

Be strict: a wrong connection does more harm than a missing one. When in doubt, leave it out.
Answer with JSON only: {"pairs": [{"pair": number, "is": "same" | "related" | "concerns", "why": "what connects them, at most ten words in LANGUAGE"}]}. {"pairs": []} when none belongs together.'''


def setup(store):
    global STORE
    STORE = store
    with store.lock:
        # is_: 'same', 'related', 'concerns' or '' for nothing; mark: the two texts it was said about; by: 'model' or 'user'
        store.db.execute('CREATE TABLE IF NOT EXISTS ties(a TEXT, b TEXT, mark TEXT, is_ TEXT, why TEXT, by TEXT, at TEXT, PRIMARY KEY(a,b)) WITHOUT ROWID')
        store.db.commit()
        store.watch('ties')
    store.near = Near()


class Near:
    """The nearest records of each record. Only what is new is compared, so a changed record costs a moment and not everything again."""

    def __init__(self):
        self.guard = threading.Lock()
        self.short, self.found = {}, {}  # id -> (mark, numbers), id -> {other: nearness}

    def pairs(self, vectors):
        """(nearness, one, other) for what is near by meaning."""
        with self.guard:
            for id in [id for id, (mark, _) in self.short.items() if id not in vectors or vectors[id][0] != mark]:
                del self.short[id]
                for other in self.found.pop(id):
                    self.found.get(other, {}).pop(id, None)
            for id, (mark, vector) in vectors.items():
                if id in self.short:
                    continue
                part = vector[:SHORT]
                size = math.sqrt(sum(map(mul, part, part))) or 1
                part = array('f', [x / size for x in part])
                close = sorted(((sum(map(mul, part, other)), key) for key, (_, other) in self.short.items()), reverse=True)[:CANDIDATES]
                self.short[id] = mark, part
                self.found[id] = {}
                for _, key in close:
                    near = sum(map(mul, vector, vectors[key][1]))
                    self.found[id][key] = self.found[key][id] = near
                breathe()
            return [(near, id, other) for id, others in self.found.items() for other, near in others.items() if id < other and near >= NEAR]


def by_words(notes):
    """(nearness, one, other) by rare words in common; the beginning of a word stands for all its forms."""
    counted = {n['id']: Counter(word[:6] for word in terms(n['title'] + ' ' + n['title'] + ' ' + (n.get('body') or '')[:600]) if len(word) > 3) for n in notes}
    spread = Counter(word for words in counted.values() for word in words)
    weight = {word: math.log(len(counted) / count) for word, count in spread.items() if 1 < count <= max(3, len(counted) // 8)}
    holders, sizes, sums, common = defaultdict(list), {}, Counter(), Counter()
    for id, words in counted.items():
        kept = {word: (1 + math.log(times)) * weight[word] for word, times in words.items() if word in weight}
        sizes[id] = math.sqrt(sum(value * value for value in kept.values())) or 1
        for word, value in kept.items():
            for other, its in holders[word]:
                sums[other, id] += value * its
                common[other, id] += 1
            holders[word].append((id, value))
    return [(total / sizes[a] / sizes[b], a, b) for (a, b), total in sums.items() if common[a, b] >= BOTH and total / sizes[a] / sizes[b] >= NEAR_WORDS]


def thin(pairs, records):
    """The guesses that are drawn: the nearest first, and no record gets more than a few."""
    had, kept = Counter(), []
    for near, a, b in sorted(pairs, key=lambda pair: (-pair[0], pair[1], pair[2])):
        if len(kept) >= records:
            break
        if had[a] < LINKS and had[b] < LINKS:
            had.update((a, b))
            kept.append({'a': a, 'b': b, 'type': 'guess', 'near': round(near, 3)})
    return kept


def text(note):
    return ' '.join((note.get('body') or '').split())[:420]


def mark(*texts):
    return digest('\n'.join(texts))[:16]


def mark_of(a, b, notes):
    return mark(*(key if key.startswith(PROJECT) else notes[key]['title'] + '|' + text(notes[key]) for key in (a, b)))


def projects():
    """{title: the names it goes by}"""
    return {n['title']: [n['title'], *((n.get('properties') or {}).get('aliases') or [])] for n in STORE.records(archived=False) if n.get('entity_type') == 'project'}


def named(notes):
    """(record, other project) where the record names it. Whether it means it is judged like everything else."""
    names = [(title, re.compile(r'(?<!\w)' + re.escape(name) + r'(?!\w)')) for title, all_names in projects().items() for name in all_names if len(name) > 2]
    for id, n in notes.items():
        said = n['title'] + '\n' + text(n)
        for title in {title for title, pattern in names if title != n['project'] and pattern.search(said)}:
            yield id, PROJECT + title


def candidates(notes):
    """Every pair that could belong together, the nearest first: [(nearness, a, b)] with a < b."""
    meaning = getattr(STORE, 'meaning', None)
    vectors = {id: kept for id, kept in (meaning.vectors if meaning else {}).items() if id in notes}
    pairs = STORE.near.pairs(vectors)
    if len(vectors) < len(notes):
        pairs += [pair for pair in by_words(notes.values()) if pair[1] not in vectors or pair[2] not in vectors]
    return sorted(((near, *sorted((a, b))) for near, a, b in pairs), key=lambda pair: (-pair[0], pair[1], pair[2])), bool(vectors)


def connected():
    """What the person or the steward connected with a relation of its own."""
    return [dict(r) for r in STORE.reader().execute('select from_id,to_id,type,explanation from relationships')]


def judged():
    return {(r['a'], r['b']): dict(r) for r in STORE.reader().execute('select * from ties')}


def waiting(notes):
    """The pairs somebody still has to read."""
    linked = {frozenset((r['from_id'], r['to_id'])) for r in connected()}
    known, had, found = judged(), Counter(), []
    for _, a, b in candidates(notes)[0]:
        if frozenset((a, b)) in linked or had[a] >= BESIDE and had[b] >= BESIDE:
            continue
        had.update((a, b))
        found.append((a, b))
    found += list(named(notes))
    return [pair for pair in found if pair not in known or known[pair]['by'] != 'user' and known[pair]['mark'] != mark_of(*pair, notes)]


def records_in_force():
    return {n['id']: n for n in STORE.current_notes() if n.get('kind') != 'Not'}


def job(most=QUESTIONS):
    """Reads what came or changed since the last time. Returns how many connections were found."""
    notes = records_in_force()
    left, found = waiting(notes), 0
    for at in range(0, min(len(left), most * TOGETHER), TOGETHER):
        found += judge(left[at:at + TOGETHER], notes)
    with STORE.lock:  # what belonged to records that are gone
        gone = [(a, b) for a, b in judged() if a not in notes or not b.startswith(PROJECT) and b not in notes]
        if gone:
            STORE.db.executemany("delete from ties where a=? and b=? and by<>'user'", gone)
            STORE.db.commit()
    return found


def read(pairs, notes, language):
    """What a model says about these pairs: {(a, b): (what it is, why)} for those that belong together."""
    ids = list(dict.fromkeys(key for pair in pairs for key in pair if not key.startswith(PROJECT)))
    numbers = {id: i for i, id in enumerate(ids, 1)}
    prompt = json.dumps({'records': [{'number': numbers[id], 'project': notes[id]['project'], 'kind': notes[id].get('kind'), 'title': notes[id]['title'][:160], 'text': text(notes[id])} for id in ids],
                         'pairs': [{'pair': i, 'a': numbers[a], **({'project': b[len(PROJECT):]} if b.startswith(PROJECT) else {'b': numbers[b]})} for i, (a, b) in enumerate(pairs, 1)]}, ensure_ascii=False)
    answered = ai.ask_json('steward', prompt, SYSTEM.replace('LANGUAGE', language))[0]
    if not isinstance(answered, dict) or not isinstance(answered.get('pairs'), list):
        raise ai.AIError(say('The answer was not in the expected form.'))
    said = {}
    for one in answered['pairs']:
        try:
            place, kind = int(one['pair']), one['is']
            a, b = pairs[place - 1] if place > 0 else (None, None)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if b and kind in (('concerns',) if b.startswith(PROJECT) else ('same', 'related')):
            said[a, b] = kind, str(one.get('why') or '').strip()[:160]
    return said


def judge(pairs, notes):
    said = read(pairs, notes, spoken())
    with STORE.lock:
        # Somebody may have taken one of them out while the model was reading.
        STORE.db.executemany("insert into ties values(?,?,?,?,?,'model',?) on conflict(a,b) do update set mark=excluded.mark,is_=excluded.is_,why=excluded.why,by='model',at=excluded.at where by<>'user'",
                             [(a, b, mark_of(a, b, notes), *said.get((a, b), ('', '')), now()) for a, b in pairs])
        STORE.db.commit()
    return len(said)


def atlas():
    chosen = api_v3.records(sort='created', limit=MOST)['items']
    ids = {r['id'] for r in chosen}
    homes = {r['project'] for r in chosen}
    notes = {n['id']: n for n in STORE.records(archived=False) if n['id'] in ids}
    links, drawn = [], set()
    for r in connected():
        if r['from_id'] in ids and r['to_id'] in ids:
            links.append({'a': r['from_id'], 'b': r['to_id'], 'type': r['type'], 'why': r['explanation'] or ''})
            drawn.add(frozenset((r['from_id'], r['to_id'])))
    known = judged()
    for (a, b), one in known.items():
        there = a in ids and (b in ids or b.startswith(PROJECT) and b[len(PROJECT):] in homes)
        if there and one['is_'] and frozenset((a, b)) not in drawn and (one['by'] == 'user' or one['mark'] == mark_of(a, b, notes)):
            links.append({'a': a, 'b': b, 'type': one['is_'], 'why': one['why']})
    pairs, by_meaning = candidates(notes)
    least = GUESS if by_meaning else NEAR_WORDS
    guesses = thin([(near, a, b) for near, a, b in pairs if near >= least and (a, b) not in known and frozenset((a, b)) not in drawn], len(ids))
    return {'nodes': [{key: r[key] for key in ('id', 'title', 'project', 'kind', 'status', 'agent', 'createdAt')} for r in chosen],
            'links': links + guesses, 'by': 'meaning' if by_meaning else 'words', 'judged': bool(known)}


@router.get('')
def atlas_answer():
    return answer(STORE, 'atlas', ('notes', 'relationships', 'note_vectors', 'ties'), atlas)


@router.post('/ties')
def decide(data: dict = Body(...)):
    """{"a": id, "b": id, "wrong": true} takes a connection out for good; false lets it be judged again."""
    a, b = data.get('a'), data.get('b')
    notes = {n['id']: n for n in STORE.records()}
    if not isinstance(a, str) or not isinstance(b, str) or not isinstance(data.get('wrong'), bool):
        raise HTTPException(422, say('This choice is not known.'))
    if not b.startswith(PROJECT):
        a, b = sorted((a, b))
    if a not in notes or not b.startswith(PROJECT) and b not in notes:
        raise HTTPException(404, say('The record was not found'))
    with STORE.lock:
        before = STORE.db.execute('select * from ties where a=? and b=?', (a, b)).fetchone()
        if data['wrong']:
            # What it was is kept behind the word of the person, so that they can take the word back.
            kept = json.dumps([before['is_'], before['why']]) if before and before['by'] != 'user' else before['why'] if before else ''
            STORE.db.execute("insert or replace into ties values(?,?,?,'',?,'user',?)", (a, b, mark_of(a, b, notes), kept, now()))
        elif before and before['by'] == 'user':
            STORE.db.execute('delete from ties where a=? and b=?', (a, b))
            if before['why']:
                STORE.db.execute("insert into ties values(?,?,?,?,?,'model',?)", (a, b, before['mark'], *json.loads(before['why']), now()))
        STORE.db.commit()
    return {'wrong': data['wrong']}
