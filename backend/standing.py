"""Where a project stands: what somebody has to know who goes on with it. An agent hears it when a session begins in that project, and a
project that is opened in an agent takes it along (yours.py)."""
from .core import source_time, unpack
from .lang import say
from .readcache import remember
from .sources import noise, plain, said, typed

LATELY = 21 * 86400  # a decision that is older than this is no news


def card(store, project):
    return next((n for n in store.records() if n.get('entity_type') == 'project' and not n.get('archived') and n['title'] == project), None)


def tasks(store, project):
    """The open tasks: what is stuck first, then what somebody is at, then by their days."""
    own = card(store, project)
    found = [n for n in store.records(archived=False) if n.get('entity_type') == 'task' and not n.get('archived') and n['properties'].get('status') in ('todo', 'doing', 'blocked')
             and (n['project'] == project or own and n['properties'].get('project_id') == own['id'])]
    return sorted(found, key=lambda n: ({'blocked': 0, 'doing': 1}.get(n['properties']['status'], 2), n['properties'].get('due_date') or '9999', n['title']))


def last_talk(store, project, without=''):
    """The last conversation the person held about it: how it ended. `without` is the session that asks."""
    held = max((s for s in store.sessions() if s['project'] == project and s['held'] == 'person' and s['session_id'] != without), key=lambda s: source_time(s['last_at']), default=None)
    if not held:
        return None

    def build():
        turns, mine, other = unpack(store.reader().execute('select messages from conversations where hash=?', (held['hash'],)).fetchone()[0]), '', ''
        for t in reversed(turns):
            if t['role'] == 'user' and not mine:
                text = said(typed(t))
                mine = '' if noise(text) else ' '.join(text.split())
            elif t['role'] == 'assistant' and not other and not mine:  # what it said after the last word of the person
                other = ' '.join((t.get('text') or '').split())
            if mine:
                break
        return mine, other
    mine, other = remember(store, ('last-words', held['hash']), ('conversations',), build)
    return {'title': held['title'], 'agent': held['agent'], 'at': held['last_at'], 'hash': held['hash'], 'mine': mine, 'other': other}


def decided(store, project, most=4):
    """The newest records of the project, the last one first."""
    found = [n for n in store.current_notes() if n['project'] == project and n.get('kind') != 'Not']
    return sorted(found, key=lambda n: source_time(n.get('createdAt') or n.get('date')), reverse=True)[:most]


def lines(store, project, without='', english=True):
    """The same as short lines of text. What an agent is told beside the conversation has English labels, like everything it gets there."""
    def label(own, theirs):
        return own if english else theirs
    props, found = (card(store, project) or {}).get('properties') or {}, []
    for name, text in ((label('What it is', say('What it is')), props.get('purpose')), (label('Next step', say('Next step')), props.get('next_step')),
                       (label('In the way', say('In the way')), props.get('blocker'))):
        if text:
            found.append(f'{name}: {" ".join(text.split())[:300]}')
    open_ = tasks(store, project)
    if open_:
        found.append(label('Open tasks', say('Open tasks')) + ': ' + '; '.join(n['title'][:110] for n in open_[:5]) + (f' (+{len(open_) - 5})' if len(open_) > 5 else ''))
    talk = last_talk(store, project, without)
    if talk:
        found.append(f"{label('Last conversation', say('Last conversation'))}: {talk['at'][:10]}, {talk['agent']}, “{plain(talk['title'])}”")
        if talk['mine']:
            found.append(f"{label('The last thing the person said there', say('The last thing I said there'))}: “{talk['mine'][:260]}”")
        if talk['other']:
            end = talk['other'] if len(talk['other']) <= 380 else talk['other'][:230] + ' … ' + talk['other'][-140:]
            found.append(f"{label('The last answer of the agent there (its own claim)', say('The last answer of the agent there'))}: “{end}”")
    newest = [n for n in decided(store, project) if source_time(n.get('createdAt') or n.get('date')) > source_time(talk['at'] if talk else '') - LATELY]
    if newest:
        found.append(label('Decided lately', say('Decided lately')) + ': ' + '; '.join(n['title'][:110] for n in newest))
    return found
