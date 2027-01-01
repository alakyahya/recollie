"""The tasks, kept by the steward: nobody has to write them down or push them along.

After new conversations of a project a model reads what the person asked for and how it ended, together with the tasks that stand on the list,
and says what is being worked on, what comes next, what is stuck and what is finished. Each task keeps the conversation it came from.

What the person did by hand counts more: a task they moved stays there until a newer conversation tells otherwise, one they undid is left
alone, and one they put away does not come again. Everything the steward did stands in its log and can be undone.
"""
import json
import time
from datetime import datetime, timezone

from fastapi import HTTPException

from . import ai, domain_v2
from .core import Conflict, name_key, source_time, unpack
from .lang import pattern, say, spoken
from .sources import noise, said, typed

STORE = None
FIRST = 21 * 86400  # how far back the first look goes
QUIET = 14 * 86400  # what nobody spoke of for so long is not being worked on any more
PROJECTS, TALKS, MESSAGES = 12, 12, 9  # in one run; conversations of a project in one question; messages of a conversation
OPEN = 12  # open tasks of one project; more is no list but a heap
BY = 'Kâhya'
SYSTEM = '''You keep the task board of one project for a person who works with AI agents. You get the tasks on the board and the newest conversations of the project: what the person wrote, in order, and how the agent's last answer ended. Say what has to change on the board so that it shows how things stand now.

A task is a piece of work the person would recognise as one thing and would want to see on a board: "Make the map readable on a phone", "Cut the trailer for episode 3". Its title is an order, never a noun or an infinitive (in Turkish: "Haritayı telefonda okunur yap", not "yapmak"). It is no single step, no command, no question, no rule about how to work, and no wish about style. What belongs to one piece of work is one task, also over several conversations. Most conversations are about one task, some about none.

Status:
"doing": the newest conversations work on it and it is not finished.
"todo": the person said that it is to be done, or put it off ("we do that later"), and nobody works on it.
"blocked": it cannot go on until something happens that is not simply the next step: an answer, a payment, an approval, a file, a limit. Say what in "blocker".
"done": the agent reported it finished and the person did not object afterwards, or the person said so.

First look at the tasks that are there. Something that stands there already, in whatever words, is never added again: change its status when the conversations show that it changed. Tasks marked "put_away" were thrown out by the person; never add them again. Leave alone what the conversations say nothing about.
Then add what is missing. Be sparing: a good board has few tasks that matter. Add finished work only when it was a real piece of work, at most four of them.

Answer with JSON only:
{"change": [{"task": number, "status": "...", "blocker": "only when blocked", "conversation": number, "why": "what shows it, at most 14 words in LANGUAGE"}],
 "add": [{"title": "the work, beginning with what is to be done, at most 80 characters, in LANGUAGE", "status": "...", "blocker": "only when blocked", "priority": "high" only when the person said that it is urgent or very important, otherwise "normal", "conversation": number, "message": number of the message in which the person asked for it, "why": "at most 14 words in LANGUAGE"}]}
Both lists can be empty.'''


def setup(store):
    global STORE
    STORE = store


def job():
    """Brings the boards of the projects up to date in which something was said since the last time. Returns how much changed."""
    since = time.time() - FIRST
    newest, cards = {}, {n['title']: n for n in domain_v2.entities(STORE, 'project')}
    for s in STORE.sessions():
        if s['held'] == 'person' and s['project'] in cards:
            newest[s['project']] = max(newest.get(s['project'], 0), source_time(s['last_at']))
    changed = rest()
    due = sorted((at, name) for name, at in newest.items() if at > max(since, read_until(cards[name]['id'])))
    for _, name in due[::-1][:PROJECTS]:
        changed += bring_up_to_date(cards[name], max(since, read_until(cards[name]['id'])))
    return changed


def read_until(project_id):
    return float(STORE.meta('board:' + project_id) or 0)


def rest():
    """What the steward called work in progress and nobody spoke of for two weeks goes back to what is to be done."""
    changed = 0
    for task in domain_v2.entities(STORE, 'task'):
        full = STORE.note(task['id'])
        if task['status'] == 'doing' and full.get('kept_by') == BY and not full.get('triage_locked') and source_time(task['at']) < time.time() - QUIET:
            changed += move(full, {'status': 'todo'}, say('Nobody spoke of it for two weeks.'))
    return changed


def talks(project, since):
    """The conversations of a project that went on since then, the newest first: what the person said in them, and how they ended."""
    held = sorted((s for s in STORE.sessions() if s['project'] == project and s['held'] == 'person' and source_time(s['last_at']) > since), key=lambda s: -source_time(s['last_at']))
    found, put_off = [], pattern('later')
    for s in held[:TALKS]:
        turns = unpack(STORE.reader().execute('select messages from conversations where hash=?', (s['hash'],)).fetchone()[0])
        mine = [(i, ' '.join(said(typed(t)).split())) for i, t in enumerate(turns) if t['role'] == 'user']
        mine = [(i, text) for i, text in mine if text and not noise(text)]
        if not mine:
            continue
        new = [one for one in mine if source_time(turns[one[0]].get('time') or s['last_at']) > since] or mine[-1:]
        # The first order, what was put off on the way, and the newest words say how it stands.
        kept = {mine[0][0], *[i for i, text in new if len(text) < 1500 and put_off.search(text)][-3:]}
        kept |= {i for i, _ in new[-max(1, MESSAGES - len(kept)):]}
        answer = next((' '.join(t['text'].split()) for t in reversed(turns) if t['role'] == 'assistant' and t['text'].strip()), '')
        found.append({'session': s, 'at': source_time(s['last_at']), 'said': [(i, text) for i, text in mine if i in kept], 'over': turns[-1]['role'] == 'assistant', 'answer': answer[-600:]})
    return found


def last_by_hand(note):
    """When the person touched it themselves."""
    return max((source_time(h.get('time')) for h in note.get('history', []) if h.get('actor') == 'user'), default=0)


def bring_up_to_date(card, since):
    found = talks(card['title'], since)
    tasks = [STORE.note(n['id']) for n in domain_v2.entities(STORE, 'task', True) if n.get('project_id') == card['id']]
    tasks.sort(key=lambda n: n.get('updatedAt') or '', reverse=True)
    tasks = [n for n in tasks if not n.get('archived') and n['properties']['status'] != 'done'][:40] + [n for n in tasks if n.get('archived') or n['properties']['status'] == 'done'][:30]
    if not found:
        return 0
    prompt = json.dumps({
        'project': card['title'], 'what_it_is': (card.get('purpose') or '')[:300], 'now': datetime.now(timezone.utc).isoformat()[:16],
        'board': [{'task': i, 'title': n['title'][:160], 'status': 'put_away' if n.get('archived') else n['properties']['status'],
                   **({'blocker': n['properties']['blocker'][:160]} if n['properties'].get('blocker') else {}), 'since': (n.get('said_at') or n.get('updatedAt') or '')[:10]} for i, n in enumerate(tasks, 1)],
        'conversations': [{'conversation': i, 'last': datetime.fromtimestamp(one['at'], timezone.utc).isoformat()[:16], 'title': (one['session']['title'] or '')[:100],
                           'person': [{'message': place, 'text': text[:320]} for place, (_, text) in enumerate(one['said'], 1)],
                           'answer_ended': one['answer'] if one['over'] else 'the agent has not answered yet'} for i, one in enumerate(found, 1)]}, ensure_ascii=False)
    answered = ai.ask_json('steward', prompt, SYSTEM.replace('LANGUAGE', spoken()))[0]
    if not isinstance(answered, dict):
        raise ai.AIError(say('The answer was not in the expected form.'))

    def talk(one):
        number = one.get('conversation')
        return found[number - 1] if type(number) is int and 0 < number <= len(found) else None
    changed, touched = 0, set()
    for one in answered.get('change') or ():
        number = one.get('task') if isinstance(one, dict) else None
        if type(number) is not int or not 0 < number <= len(tasks) or number in touched or one.get('status') not in domain_v2.ENUMS['status']:
            continue
        held, task = talk(one), tasks[number - 1]
        if not held or task.get('archived') or task.get('triage_locked') or last_by_hand(task) >= held['at']:
            continue
        touched.add(number)
        blocker = str(one.get('blocker') or '').strip()[:300] if one['status'] == 'blocked' else ''
        if (one['status'], blocker) != (task['properties']['status'], task['properties'].get('blocker', '')):
            changed += move(task, {'status': one['status'], 'blocker': blocker}, str(one.get('why') or '').strip()[:200], held)
    names = {name_key(n['title']) for n in tasks}
    open_ = sum(not n.get('archived') and n['properties']['status'] != 'done' for n in tasks)
    for one in answered.get('add') or ():
        held = talk(one) if isinstance(one, dict) else None
        title = ' '.join(str(one.get('title') or '').split())[:120] if held else ''
        if not title or one.get('status') not in domain_v2.ENUMS['status'] or name_key(title) in names or one['status'] != 'done' and open_ >= OPEN:
            continue
        names.add(name_key(title))
        open_ += one['status'] != 'done'
        place = one.get('message')
        turn, quote = held['said'][place - 1] if type(place) is int and 0 < place <= len(held['said']) else held['said'][-1]
        new(card, title, one, held['session'], turn, quote, moment(held['at']))
        changed += 1
    STORE.meta('board:' + card['id'], str(max(one['at'] for one in found)))
    return changed


def moment(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat()


def source(session, turn, quote=''):
    return {'conversation': session['hash'], 'turn': turn, 'agent': session['agent'], 'session_id': session['session_id'], 'quote': quote[:500]}


def new(card, title, one, session, turn, quote, at):
    from . import steward
    blocker = str(one.get('blocker') or '').strip()[:300] if one['status'] == 'blocked' else ''
    task = domain_v2.mutate(STORE, 'task', {'title': title, 'body': '> ' + quote[:500], 'properties': {
        'project_id': card['id'], 'status': one['status'], 'blocker': blocker, 'priority': 'high' if one.get('priority') == 'high' else 'normal'}},
        by=BY, more={'kept_by': BY, 'said_in': session['hash'], 'said_turn': turn, 'said_at': at, 'sources': [source(session, turn, quote)]})
    steward.log('tasks', task, 'task_new', str(one.get('why') or '').strip() or quote, {'archived': True}, {'status': one['status']})


def move(task, properties, why, held=None):
    from . import steward
    more = {'said_at': moment(held['at']), 'said_in': held['session']['hash'], 'said_turn': held['said'][-1][0], 'sources': [*task.get('sources', []), source(held['session'], held['said'][-1][0], held['said'][-1][1])][-6:]} if held else {}
    try:
        domain_v2.mutate(STORE, 'task', {'properties': properties, 'expectedRevision': task.get('revision', 1)}, task['id'], by=BY, more={'kept_by': BY, **more})
    except (Conflict, HTTPException):  # the person was faster
        return 0
    steward.log('tasks', task, 'task_move', why, {'properties': task['properties']}, properties)
    return 1
