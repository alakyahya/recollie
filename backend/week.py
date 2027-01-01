"""A week on one page: what was worked on, what was decided, what is left half done. All of it is counted from the conversations, the records
and the tasks. Only the few sentences about each project are written by a model: by the steward once the week is over, or when the person asks."""
import json
import re
import threading
from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, HTTPException

from . import ai, standing, told
from .api_v3 import month_overview
from .core import TZ, now, unpack
from .day_summary import day_work, decision_days, task_sections
from .lang import say, spoken
from .readcache import answer, fresh, remember
from .sources import words

router = APIRouter(prefix='/api/v3/week')
STORE = None
STATE = {'writing': '', 'error': ''}
_one = threading.Lock()
PROJECTS, TALKS = 10, 14  # so much of a week is read for the sentences
SYSTEM = '''You write the review of one week for the person whose week it was. For each project you get the conversations they held with AI agents: the title, how they began, and the last things the person wrote, also what was decided.
Say for each project in one or two short sentences in LANGUAGE what was done, plainly and concretely, as you would tell a friend who was away. Then say what was left half done, if the conversations show it; otherwise leave that empty. Speak to the person, use no names of agents, no praise and no advice. Write only what the material shows: that something was asked for does not mean that it was finished.
Answer with JSON only: {"week": "one sentence in LANGUAGE about the whole week", "projects": [{"project": "the name as given", "done": "...", "open": "... or empty"}]}'''


def setup(store):
    global STORE
    STORE = store


def monday(day):
    return day - timedelta(days=day.weekday())


def bounds(start):
    """The two moments between which the week lies."""
    return tuple(datetime.combine(start + timedelta(days=n), time.min, TZ).astimezone(timezone.utc) for n in (0, 7))


def first_day(text):
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
            raise ValueError
        return monday(date.fromisoformat(text))
    except (ValueError, OverflowError):
        raise HTTPException(400, say('The day must be a valid date of the form YYYY-MM-DD.'))


def days_of(start):
    return [(start + timedelta(days=n)).isoformat() for n in range(7)]


def worked(start):
    """{project: {messages, days, talks}}: what the person talked about themselves, the longest conversations first."""
    found = {}
    for day in days_of(start):
        for s in day_work(day)[0]:
            if not s['yours']:
                continue
            project = found.setdefault(s['project'], {'messages': 0, 'days': set(), 'talks': {}})
            project['messages'] += s['messages']
            project['days'].add(day)
            talk = project['talks'].setdefault(s['source']['hash'], {'hash': s['source']['hash'], 'turn': s['source']['turn_idx'], 'title': s['title'], 'agent': s['agent'], 'day': day, 'messages': 0})
            talk['messages'] += s['messages']
    return found


def review(text):
    start = first_day(text)
    days, (begin, end) = days_of(start), bounds(start)
    months = {month: remember(STORE, ('week-month', month), ('calendar', 'conversations', 'notes', 'day_art', 'films'), lambda month=month: month_overview(month)) for month in {day[:7] for day in days}}
    decided, written = {}, kept(start)
    for day in days:
        for one in decision_days().get(day, []):
            decided.setdefault(one['project'], []).append({'id': one['id'], 'title': one['title'], 'day': day})
    tasks, projects, held = task_sections(STORE, begin, end), [], worked(start)
    said = {one.get('project'): one for one in written.get('projects') or ()}
    for name, one in sorted(held.items(), key=lambda item: (not item[0], -item[1]['messages'])):
        card = standing.card(STORE, name) if name else None
        props = (card or {}).get('properties') or {}
        talks = sorted(one['talks'].values(), key=lambda talk: -talk['messages'])
        projects.append({'project': name, 'id': card and card['id'], 'messages': one['messages'], 'days': len(one['days']), 'conversations': len(talks), 'talks': talks[:5], 'decided': decided.pop(name, []),
                         'done': (said.get(name) or {}).get('done') or '', 'left': (said.get(name) or {}).get('open') or '', 'next': props.get('next_step') or '', 'blocker': props.get('blocker') or '',
                         'tasks': [{'id': n['id'], 'title': n['title'], 'status': n['properties']['status']} for n in standing.tasks(STORE, name)[:5]] if name else []})
    return {'start': days[0], 'end': days[6], 'current': days[0] <= datetime.now(TZ).date().isoformat() <= days[6], 'text': written.get('week') or '', 'written_at': written.get('at'),
            'days': [{'day': day, 'messages': (months[day[:7]]['days'].get(day) or {}).get('messages', 0), 'art': months[day[:7]]['art'].get(day)} for day in days],
            'messages': sum(one['messages'] for one in held.values()), 'conversations': sum(len(one['talks']) for one in held.values()),
            'projects': projects, 'decided_elsewhere': [{'project': name, 'decided': found} for name, found in decided.items()], 'finished': tasks['completed']['items'],
            'told': told.numbers(begin.isoformat(), end.isoformat())[1]}


# ---- the sentences -----------------------------------------------------------------------
def kept(start):
    try:
        return json.loads(STORE.meta('week:' + start.isoformat()) or '{}')
    except ValueError:
        return {}


def write(start):
    """Asks for the sentences and keeps them; False when nothing was talked about in this week."""
    held, decided, material = worked(start), {}, []
    for day in days_of(start):
        for one in decision_days().get(day, []):
            decided.setdefault(one['project'], []).append(one['title'])
    for name, one in sorted(((name, one) for name, one in held.items() if name), key=lambda item: -item[1]['messages'])[:PROJECTS]:
        talks = []
        for talk in sorted(one['talks'].values(), key=lambda talk: -talk['messages'])[:TALKS]:
            mine = [' '.join(text.split()) for text in words(unpack(STORE.reader().execute('select messages from conversations where hash=?', (talk['hash'],)).fetchone()[0]))]
            talks.append({'day': talk['day'], 'title': talk['title'][:120], 'began': mine[0][:260] if mine else '', 'last': [text[:180] for text in mine[1:][-5:]]})
        material.append({'project': name, 'conversations': sorted(talks, key=lambda talk: talk['day']), 'decided': decided.get(name, [])[:12]})
    if not material:
        return False
    found = ai.ask_json('steward', json.dumps({'from': days_of(start)[0], 'to': days_of(start)[6], 'projects': material}, ensure_ascii=False), SYSTEM.replace('LANGUAGE', spoken()))[0]
    if not isinstance(found, dict) or not isinstance(found.get('projects'), list):
        raise ai.AIError(say('The answer was not in the expected form.'))
    names = {one['project'] for one in material}
    STORE.meta('week:' + start.isoformat(), json.dumps({'at': now(), 'week': str(found.get('week') or '')[:400], 'projects': [
        {'project': one['project'], 'done': str(one.get('done') or '')[:500], 'open': str(one.get('open') or '')[:400]} for one in found['projects'] if isinstance(one, dict) and one.get('project') in names]}, ensure_ascii=False))
    STORE.changed('weeks')
    return True


def job():
    """The week that is over, once; what was written while it went on is written again."""
    start = monday(datetime.now(TZ).date()) - timedelta(days=7)
    if (kept(start).get('at') or '') >= bounds(start)[1].isoformat() or STORE.meta('week_done') == start.isoformat():
        return 0
    done = write(start)
    STORE.meta('week_done', start.isoformat())
    return int(done)


@router.get('/{day}')
def review_answer(day: str):
    return answer(STORE, ('week', day), ('calendar', 'conversations', 'notes', 'day_art', 'films', 'told', 'weeks', '@day'), lambda: review(day))


@router.get('')
def state_answer():
    return fresh(STORE, ('weeks', 'settings'), lambda: {**STATE, 'available': ai.available('steward')})


@router.post('/{day}')
def write_now(day: str):
    start = first_day(day)
    if not ai.available('steward'):
        raise HTTPException(503, ai.missing('steward'))
    if not _one.acquire(blocking=False):
        raise HTTPException(409, say('It is being written already.'))

    def work():
        try:
            if not write(start):
                STATE['error'] = say('Nothing was talked about in this week.')
        except Exception as error:  # noqa: BLE001 - shown on the page
            STATE['error'] = str(error)[:300]
        finally:
            STATE['writing'] = ''
            _one.release()
            STORE.changed('weeks')
    STATE.update(writing=start.isoformat(), error='')
    STORE.changed('weeks')
    threading.Thread(target=work, name='week', daemon=True).start()
    return STATE
