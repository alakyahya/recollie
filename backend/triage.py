"""Automatic review of memory candidates.

Candidates come from a coarse keyword scan of past conversations, so most of them are
one-off task instructions, pasted prompts, questions or agents' dated progress logs.
Each candidate gets one of three verdicts, always with a human-readable reason:

  dismiss  -> archived as out of scope (excluded_curation); the source stays intact
  approve  -> becomes a valid record; only short, durable, first-person rules or
              preferences written by the user, never agent claims
  review   -> stays in the inbox, ranked by how likely it is to matter

Every automatic decision is reversible from the interface; a record the user has
touched is never re-triaged.
"""
import re
import sqlite3
import unicodedata
from .core import now, source_key
from .sources import codex_metadata, codex_origin
from .lang import pattern, say, wording

VERSION = 3
# What sounds like a rule, a question or an order for the moment depends on the language, so its wording is in lang/<code>.json.
DURABLE, PREFERENCE, ONE_OFF = pattern('durable'), pattern('preference'), pattern('one_off')
QUESTION = re.compile(r'\?|' + wording('question'), re.I)
TASK_SPEC = re.compile(r'^\s*(##|#|\[|\{|<|```|- id:|id:|Story:|\d+\.\s*\*\*|' + wording('task_spec') + ')', re.I)
DATED_LOG = re.compile(r'^\s*(\d{1,2}\s*(' + wording('months') + r')\b|\d{4}-\d{2}-\d{2}|hourly|operator QA)', re.I)
PATH = re.compile(r'[A-Za-z]:\\|\\\\|/[\w.-]+/[\w.-]+|`[^`]+\.(py|js|jsx|ts|css|md|json|bat)`')
MARKUP = re.compile(r'(\n\s*[-*]\s+.*){3,}|\n\s*\d+\.\s+.*\n\s*\d+\.\s+', re.M)
BROKEN = re.compile('�')
# Words that tie an instruction to one moment, file or object; such text is never auto-approved.
SPECIFIC = re.compile(r'%|x:|@\[|' + wording('specific'), re.I)
# A reply such as "tamam, öyle yapalım" only makes sense next to the message it answers.
REPLY = re.compile(r'^\W*(?:' + wording('reply') + r')\b', re.I)
GENERATED_VOICE = re.compile(r'^\s*Primary Request|' + wording('generated_voice'), re.I)
AGENT_CLAIM_KINDS = {'result', 'verified_result', 'Sonuç', 'decision'}


def normalized(text):
    text = unicodedata.normalize('NFKC', str(text)).casefold().replace('ı', 'i')
    text = ''.join(c for c in unicodedata.normalize('NFKD', text) if not unicodedata.combining(c))
    return re.sub(r'[^\w]+', ' ', text).strip()


def is_human(source):
    """Codex marks subagent prompts as role=user; its own table of sessions tells them apart."""
    origin = (source.get('source_origin') or {}).get('kind')
    if origin:
        return origin in ('human', 'user_role')
    if source.get('agent') != 'Codex':
        return True
    try:
        meta = codex_metadata([source.get('session_id')]).get(source.get('session_id'))
    except (OSError, sqlite3.Error):
        meta = None
    return bool(meta) and codex_origin(meta)['kind'] == 'human'


def human_sources(n):
    return [s for s in n.get('sources', []) if s.get('role') == 'user' and is_human(s)]


def assess(n):
    """Return (verdict, reason, score, kind)."""
    body = (n.get('body') or '').strip()
    quote = (n.get('quote') or body).strip()
    text = quote or body
    origin = n.get('origin') or 'history_candidate'
    sessions = {(s.get('agent'), s.get('session_id')) for s in n.get('sources', []) if s.get('session_id')}

    if BROKEN.search(text):
        return 'dismiss', say('A copy with broken letters; the proper one is judged on its own.'), 0, None
    if origin == 'agent_record':
        if DATED_LOG.search(body) or n.get('kind') in AGENT_CLAIM_KINDS:
            return 'dismiss', say('A dated work log of an agent. It stays in the archive as history and is no lasting memory.'), 0, None
        return 'review', say('Proposed by an agent; it has a source but no approval by a person.'), 40, None
    if DATED_LOG.search(text):
        return 'dismiss', say("A dated note about that day's work, not a lasting rule."), 0, None
    if TASK_SPEC.search(text) or (MARKUP.search(text) and len(text) > 220):
        return 'dismiss', say('A pasted task or prompt template that belongs to one piece of work.'), 0, None
    if GENERATED_VOICE.search(text):
        return 'dismiss', say('A summary or instruction that an agent wrote for you; not your own words.'), 0, None
    if len(text) > 600:
        return 'dismiss', say('A very long instruction; a detailed request for one task.'), 0, None
    if QUESTION.search(text):
        return 'dismiss', say('A question or an exchange of ideas; not a decision.'), 0, None

    durable = bool(DURABLE.search(text))
    preference = bool(PREFERENCE.search(text))
    one_off = bool(ONE_OFF.search(text))
    path = bool(PATH.search(text))
    if one_off and not durable:
        return 'dismiss', say('A one-time instruction about the work at that moment.'), 0, None
    if not durable and not preference:
        return 'dismiss', say('Says nothing that sounds like a lasting rule or preference.'), 0, None

    score = 20 + 25 * durable + 10 * preference + 15 * min(len(sessions) - 1, 2) - 15 * one_off - 10 * path - max(0, len(text) - 250) // 25
    kind = 'Kural' if pattern('prohibition').search(text) else 'Tercih'
    # Auto-approval is reserved for short, durable, user-written statements without one-off context.
    specific = bool(SPECIFIC.search(text)) or bool(REPLY.search(text))
    score -= 15 * specific
    if score < 35:
        return 'dismiss', say('Not clearly lasting and tied to one piece of work; archived with low priority.'), score, kind
    protective = bool(pattern('protective').search(text))
    if durable and not one_off and not specific and (not path or protective) and len(text) <= 220 and human_sources(n) and score >= 40:
        where = ' ' + say('Repeated in {n} separate conversations.', n=len(sessions)) if len(sessions) > 1 else ''
        return 'approve', (say('A short, lasting rule in your own words.') if kind == 'Kural' else say('A short, lasting preference in your own words.')) + where, score, kind
    return 'review', (say('It may last, but its context is unclear.') if durable else say('It looks like a preference, but it is unclear for how long.')), score, kind


def candidates(store):
    for lean in store.records():
        if lean.get('entity_type') or lean.get('archived') or lean.get('superseded_by'):
            continue
        triage = lean.get('triage') or {}
        if lean.get('triage_locked') or triage.get('undone_at') or triage.get('version') == VERSION:
            continue
        judged = triage.get('verdict') in ('approve', 'dismiss', 'review') and lean.get('reviewed_by') in ('auto_triage', '', None)
        if not judged and (lean.get('status') != 'İncelemede' or lean.get('excluded_curation')):
            continue
        n = store.note(lean['id'])
        if judged:
            # Earlier automatic decisions are re-evaluated when the rules change; user decisions never are.
            n['status'] = triage.get('previous_status') or 'İncelemede'
            n['excluded_curation'] = False
            n['exclude_reason'] = ''
            if n.get('reviewed_by') == 'auto_triage':
                n['reviewed_by'] = ''
                n.pop('evidence_class', None)
                n['kind'] = triage.get('previous_kind') or n.get('kind')
            yield n
            continue
        if n.get('reviewed_by') not in ('user', 'explicit_user_evidence', 'Obsidian kullanıcı düzenlemesi'):
            yield n


STOP = {'ve', 'bir', 'bu', 'şu', 'da', 'de', 'ile', 'için', 'kanka', 'aga', 'arada', 'olarak', 'ama', 'ki', 'vs', 'ya', 'çok', 'daha', 'gibi'}


def words(text):
    return {w for w in normalized(text).split() if len(w) > 2 and w not in STOP}


def similar(a, b):
    if not a or not b:
        return False
    return len(a & b) / len(a | b) >= .55


def merge_duplicates(store, notes):
    """The same statement in several conversations becomes one record with all its evidence."""
    groups = []
    for n in sorted(notes, key=lambda x: -len(x.get('sources', []))):
        tokens = words(n.get('quote') or n.get('body'))
        for group in groups:
            if group['project'] == n.get('project') and similar(group['tokens'], tokens):
                group['items'].append(n)
                break
        else:
            groups.append({'project': n.get('project'), 'tokens': tokens, 'items': [n]})
    groups = {i: g['items'] for i, g in enumerate(groups)}
    merged = 0
    survivors = []
    for group in groups.values():
        group.sort(key=lambda x: (-len(x.get('sources', [])), x.get('createdAt') or x.get('date') or ''))
        keep = group[0]
        known = {source_key(s) for s in keep.get('sources', [])}
        for other in group[1:]:
            for s in other.get('sources', []):
                if source_key(s) not in known:
                    keep.setdefault('sources', []).append(s)
                    known.add(source_key(s))
            other['superseded_by'] = keep['id']
            other['triage'] = {'version': VERSION, 'verdict': 'merged', 'reason': say('The same words again; joined into one record.'), 'at': now(), 'into': keep['id']}
            store._index_note(other)
            merged += 1
        survivors.append(keep)
    return survivors, merged


def run(store):
    """Triage pending candidates in place. Returns counts per verdict."""
    with store.lock:
        pending = list(candidates(store))
        if not pending:
            return {'pending': 0}
        survivors, merged = merge_duplicates(store, pending)
        counts = {'pending': len(pending), 'merged': merged, 'approve': 0, 'dismiss': 0, 'review': 0}
        for n in survivors:
            verdict, reason, score, kind = assess(n)
            n['triage'] = {'version': VERSION, 'verdict': verdict, 'reason': reason, 'score': score, 'at': now(),
                           'previous_status': n.get('status'), 'previous_kind': n.get('kind')}
            if verdict == 'dismiss':
                n['excluded_curation'] = True
                n['exclude_reason'] = reason
            elif verdict == 'approve':
                n['status'] = 'Geçerli'
                n['reviewed_by'] = 'auto_triage'
                n['evidence_class'] = 'auto_triaged'
                if kind:
                    n['kind'] = kind
            n['revision'] = n.get('revision', 1) + 1
            n['updatedAt'] = now()
            n['_revision_actor'] = say('Recollie, automatic sorting')
            store._index_note(n)
            counts[verdict] += 1
        store.db.commit()
        store._dirty = True
        store.flush()
        store.event('memory_triaged', counts)
        return counts


def undo(store, identifier, expected):
    """Return an automatically triaged record to the inbox and keep it out of later passes."""
    n = store.note(identifier)
    triage = n.get('triage') or {}
    if not triage:
        raise ValueError(say('This record was not sorted automatically.'))
    patch = {'id': identifier, 'status': 'İncelemede', 'excluded_curation': False, 'exclude_reason': '', 'superseded_by': None,
             'reviewed_by': '', 'triage_locked': True, 'kind': triage.get('previous_kind') or n.get('kind'),
             'triage': {**triage, 'undone_at': now()}}
    return store.put_note(patch, expected=expected, actor='user')
