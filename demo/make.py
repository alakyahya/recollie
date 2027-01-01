"""Makes release/demo: the interface with an invented person's memory, as plain files that any web server can show, GitHub Pages too.
The English one stands at the top, the Turkish one in tr/.

    pnpm build && python demo/make.py

The story (story.py, story_tr.py) goes through a real copy of Recollie in a temporary folder with a home of its own, and every answer the pages ask
for is written down. Nothing of this computer is read. page.js gives these answers back in the browser.
"""
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOUR = 17  # what the clock shows in the example
# Who makes Recollie, for search engines and AI: nothing of this is seen on the page.
MAKER = '<meta name="author" content="Yahya Alak">\n<link rel="author" href="https://gabibase.com/">\n<script type="application/ld+json">' + json.dumps({
    '@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': 'Recollie', 'url': 'https://github.com/alakyahya/recollie',
    'applicationCategory': 'DeveloperApplication', 'operatingSystem': 'Windows, macOS, Linux', 'isAccessibleForFree': True, 'license': 'https://opensource.org/license/mit',
    'author': {'@type': 'Person', '@id': 'https://gabibase.com/#yahya', 'name': 'Yahya Alak', 'url': 'https://gabibase.com/', 'sameAs': 'https://github.com/alakyahya'},
}) + '</script>'


def answers(app, home):
    """Runs inside the copy: puts the story in and returns what its pages answer."""
    sys.path[:0] = [str(app), str(app / 'demo')]
    import drawings
    import story as english
    from fastapi.testclient import TestClient
    from backend import board, calendar_index, core, day_art, file_catalog, lang, memory_v2, program, project_covers, server, week
    from backend.core import TZ
    from backend.sources import conversation, turn
    story = importlib.import_module('story_tr') if lang.current() == 'tr' else english

    real, moment = core.now, [None]
    for module in list(sys.modules.values()):
        if getattr(module, '__name__', '').startswith('backend') and getattr(module, 'now', None) is real:
            module.now = lambda: moment[0] or real()
    today = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0)

    def at(days, hour, minutes=0):
        moment[0] = (today - timedelta(days=days) + timedelta(hours=hour, minutes=minutes)).astimezone(timezone.utc).isoformat()
        return moment[0]

    store = server.store
    calendar_index.STORE = store  # without its helper: it is built below, when everything is in
    program.STORE = store  # without its daily question to GitHub
    file_catalog.setup(store, start_worker=False)
    # The clock of the door is not the point here: requests go straight to the routes.
    client = TestClient(server.app, headers={'X-Recollie-Token': server.TOKEN})

    def post(address, body):
        done = client.post(address, json=body)
        assert done.status_code < 300, (address, done.status_code, done.text)
        return done.json()

    at(41, 9)
    ids = {title: post('/api/v2/projects', {'title': title, 'properties': card})['id'] for title, card in story.PROJECTS.items()}
    for i, (name, about) in enumerate(story.PEOPLE):
        at(30 - i, 12)
        post('/api/v2/people', {'title': name, 'properties': {'relationship': about}})
    said = {}
    for n, (days, hour, agent, project, title, words) in enumerate(sorted(story.TALKS, key=lambda one: (-one[0], one[1]))):
        id = f'{n:08x}-5ea1-4d07-9a3e-{n * 7919:012x}'
        begun = at(days, hour)
        post('/api/v2/agent-sessions/open', {'agent': agent, 'session_id': id, 'project': project, 'query': title, 'budget': 1800})
        turns = [turn('user' if i % 2 == 0 else 'assistant', text, at(days, hour, 4 * i)) for i, text in enumerate(words)]
        for one in turns:
            one['source_origin'] = {'kind': 'human', 'thread_source': 'user'}
        folder = story.HOME + project.replace(' ', '')
        held = conversation(agent, id, turns, f'C:\\Users\\robin\\.{agent.lower()}\\sessions\\{id}.jsonl', title=title, cwd=folder, created=begun)
        assert store.capture({**held, 'project': project}) == 'captured'
        sha = store.db.execute('select hash from conversations where session_id=?', (id,)).fetchone()[0]
        said.update({(i, text, days, hour): (sha, agent, id, title) for i, text in enumerate(words) if i % 2 == 0})
        for record in story.RECORDS:
            place = next((i for i, text in enumerate(words) if i % 2 == 0 and record[3] in text), None)
            if place is None or record[0] not in (project, 'Genel'):
                continue
            about, kind, name, quote, status = record
            at(days, hour, 4 * place + 2)
            store.put_note({'title': name, 'body': quote[0].upper() + quote[1:], 'project': about, 'kind': kind, 'status': status, 'origin': 'agent_record', 'author': agent, 'quote': quote,
                            'reviewed_by': 'explicit_user_evidence' if status == 'Geçerli' else '', 'source': f'{agent} · {title}',
                            'sources': [{'conversation': sha, 'turn': place, 'quote': quote, 'role': 'user', 'agent': agent, 'session_id': id, 'source_origin': {'kind': 'human', 'thread_source': 'user'}}]}, actor=agent)
    with store.lock:  # what the reader of new conversations found by itself stands in the list above already
        store.db.execute("delete from notes where json_extract(data,'$.origin')='history_candidate'")
        store.db.commit()
        store._dirty = True
    for i, (project, kind, agent, title) in enumerate(story.MORE):
        at(40 - i * 29 // len(story.MORE), 10 + i % 9, i)
        store.put_note({'title': title, 'body': title + '.', 'project': project, 'kind': kind, 'status': 'Geçerli', 'origin': 'agent_record', 'author': agent, 'reviewed_by': 'user', 'source': agent}, actor=agent)
    for i, (project, title, status, priority, due, blocker) in enumerate(story.TASKS):
        at(9 - i % 8, 13)
        day = (today + timedelta(days=due)).date().isoformat() if due is not None else ''
        post('/api/v2/tasks', {'title': title, 'properties': {'project_id': ids[project], 'status': status, 'priority': priority, 'due_date': day, 'blocker': blocker}})
    for days, text, mood in story.JOURNAL:
        at(days, 16)
        day = (today - timedelta(days=days)).date().isoformat()
        post('/api/v2/journal', {'title': lang.say('Journal · {day}', day=day), 'body': text, 'properties': {'day': day, 'mood': mood}})
    pictures = {}
    for (days, scene, title, caption), (_, _, seed, _) in zip(story.DRAWINGS, english.DRAWINGS, strict=True):  # the same pictures in every language
        at(days, 23, 59)
        day = (today - timedelta(days=days)).date().isoformat()
        pictures[day] = drawings.draw(scene, seed)
        day_art.set_status(day, 'ready', svg=pictures[day], title=title, caption=caption, plan='{}', models='example', error='')
        store.db.execute('update day_art set revision=1 where day=?', (day,))
    for title, svg in zip(story.PROJECTS, ((app / 'demo' / 'moth.svg').read_text(encoding='utf-8'), drawings.draw('river', 'cover'))):
        name = project_covers.keep(svg.encode('utf-8'), 'svg')
        project_covers.change(ids[title], kind='drawn', file=name)
        pictures[name[:-4]] = svg
    for days, job, action, title, reason in story.STEWARD:
        store.db.execute('insert into steward_actions(at,job,target_id,target_title,action,reason,before,after) values(?,?,?,?,?,?,?,?)', (at(days, 3), job, ids.get(title, ''), title, action, reason, '{}', '{}'))
    by_title = {n['title']: n['id'] for n in store.records()}
    for project, older, newer, why in story.AGAINST:
        at(1, 3)
        memory_v2.add_relationship(by_title[newer], by_title[older], 'contradicts', why)
    for project, title, quote, days in story.PUT_OFF:
        sha, agent, session, _ = next(held for (_, text, ago, _), held in said.items() if quote in text and ago == days)
        place = next(i for (i, text, ago, _) in said if quote in text and ago == days)
        when = at(days, 21)
        one = {'status': 'todo', 'why': quote}
        board.new({'id': ids[project]}, title, one, {'hash': sha, 'agent': agent, 'session_id': session}, place, quote, when)
    for days, hour, agent, record, query, trace, wrong in story.TOLD:
        store.db.execute('insert into told(at,agent,session_id,project,query,note_id,trace,wrong) values(?,?,?,?,?,?,?,?)', (at(days, hour - 1), agent, f'{days}-{hour}', '', query, by_title[record], trace, wrong))
    for back in (1, 2):
        monday = week.monday(today.date()) - timedelta(days=7 * back)
        done = {}
        for days, sentences in story.DONE.items():
            if monday <= (today - timedelta(days=days)).date() < monday + timedelta(days=7):
                for project, sentence in sentences.items():
                    done[project] = [sentence, *done.get(project, [])]
        store.meta('week:' + monday.isoformat(), json.dumps({'at': at(0, 3), 'week': story.WEEK, 'projects': [{'project': name, 'done': ' '.join(one), 'open': ''} for name, one in done.items()]}, ensure_ascii=False))
    store.db.commit()
    for part in ('notes', 'day_art', 'steward', 'conversations'):
        store.changed(part)
    calendar_index.prepare_index(store.base / calendar_index.NAME)
    calendar_index.update_index(store, store.base / calendar_index.NAME)
    store.changed('calendar')
    moment[0] = None

    # ---- what the pages ask for -----------------------------------------------------
    conversations = client.get('/api/conversation-list?limit=200').json()['items']
    records = client.get('/api/v3/records?limit=1000').json()['items']
    days = [(today - timedelta(days=n)).date().isoformat() for n in range(-7, 50)]
    months = sorted({day[:7] for day in days} | {(today - timedelta(days=30 * n)).date().isoformat()[:7] for n in range(13)})
    tabs = ('', 'card', 'tasks', 'records', 'conversations', 'history')
    pages = ['/', '/merhaba', '/takvim', '/projeler', '/projeler/isler', '/hafiza', '/hafiza/bekleyen', '/hafiza/kayitlar', '/atlas', '/hafiza/hatirlatma', '/arsiv', '/arsiv/dosyalar', 
             '/arsiv/arsivlenenler', '/sistem', '/sistem/kahya', '/sistem/saglik', '/sistem/depolama', '/sistem/kaynaklar', '/ayarlar',
             *(f'/projeler/{id}' + (f'?sekme={tab}' if tab else '') for id in ids.values() for tab in tabs), *(f'/gun/{day}' for day in days if day <= days[7]),
             '/hafta', *(f'/hafta?gun={day}' for day in days if day <= days[7]),
             *(f'/takvim?ay={month}' for month in months), *(f'/takvim?ay={day[:7]}&gun={day}' for day in days if day <= days[7]),
             *(f'/arsiv/konusma/{one["hash"]}' for one in conversations), *(f'/hafiza?panel=record:{one["id"]}' for one in records),
             *(f'/projeler/isler?panel=task:{one["id"]}' for one in client.get('/api/v2/workspace').json()['tasks']), *(f'/arsiv?panel=person:{one["id"]}' for one in client.get('/api/v2/people').json()['items'])]
    listed = subprocess.run(['node', str(ROOT / 'demo' / 'addresses.mjs')], input=json.dumps({'pages': pages, 'timezone': TZ.key}), capture_output=True, encoding='utf-8', cwd=ROOT)
    assert listed.returncode == 0, listed.stderr
    kept = {}
    for address in [*json.loads(listed.stdout), *(f'/api/v2/memory/{one["id"]}/revisions' for one in records), *(f'/api/v2/memory/{one["id"]}/revisions/1' for one in records),
                    '/api/conversation-list?limit=200', '/api/v3/records?limit=1000']:
        done = client.get(address)
        if done.status_code == 200:
            kept[address] = done.json()
        elif done.status_code not in (404, 422):
            raise SystemExit(f'{address}: {done.status_code} {done.text[:300]}')
    for name, changes in {'/api/v3/project-covers': {'artist': 'Claude'}, '/api/v3/projects/reading': {'alone': False, 'available': True, 'waiting': 0}, '/api/v3/overview': {'owner_name': story.OWNER, 'welcome': False}}.items():
        kept[name].update(changes)
    # Robin has Claude and Codex, whatever this computer has.
    ai = kept['/api/v3/ai']
    ai['jobs'] = {job: {'provider': 'claude', 'model': ''} for job in ai['jobs']}
    for key, one in ai['providers'].items():
        there = key in ('claude', 'codex')
        one.update(installed=there, ready=there, signed_out=False, last_error=None, calls=0)
        if not there:
            one['models'] = []
    kept['/api/day-art/status'].update(available=True, running=False, current=None, queue=[], last_error=None, auto=True, model='Claude')
    kept['/api/v3/program'].update(newest=None, newer=False, update=None, back=None, meaning=True, model='there', getting=None, error='')
    kept['/api/v3/week'].update(available=True)
    kept['/api/steward'].update(available=True)
    kept['/api/steward']['state'].update(last_run=at(0, 1), next_run=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat())
    # What was found and judged once (near.py), so the example needs no model.
    net = kept['/api/v3/atlas']
    of = {n['title']: n['id'] for n in net['nodes']}
    said = [one for one in net['links'] if one['type'] != 'guess']
    ties = json.loads((app / 'demo' / 'near.json').read_text(encoding='utf-8'))[lang.current()]
    linked = {frozenset((one['a'], one['b'])) for one in said}
    net.update(by='meaning', judged=True, links=said + [{'a': of[a], 'b': of[b], 'type': kind, 'why': why} for a, b, kind, why in ties if a in of and b in of and frozenset((of[a], of[b])) not in linked])
    kept['/api/v3/copies'].update(made=[{'name': f'recollie-{day}.sqlite', 'day': day, 'at': f'{day}T01:10:00+00:00', 'size': 41_500_000 - n * 180_000} for n, day in enumerate(days[7:12])])
    for one in kept['/api/v3/settings']['agents']:
        one['connected'] = one['installed'] and one['connects']
    page = json.loads(lang.for_page(TZ.key).partition('=')[2])
    return kept, pictures, page


def inside(app, home):
    kept, pictures, language = answers(app, home)
    text = json.dumps({'made': datetime.now(timezone.utc).isoformat(), 'language': language, 'answers': kept}, ensure_ascii=False, separators=(',', ':'))
    for place, shown in ((app, 'C:\\Recollie'), (home, 'C:\\Users\\robin')):
        for form in {str(place), os.path.realpath(place), str(place).replace('\\', '/')}:
            text = re.sub(re.escape(json.dumps(form, ensure_ascii=False)[1:-1]), lambda _: json.dumps(shown)[1:-1], text, flags=re.I)
    text = text.replace('/api/v3/project-covers/media/', 'art/')
    text = re.sub(r'/api/day-art/(\d{4}-\d\d-\d\d)\.svg', r'art/\1.svg', text)
    # The person who makes the example must not be in it.
    for word in {os.environ.get('USERNAME'), os.environ.get('USER'), Path.home().name, os.environ.get('COMPUTERNAME')} - {None, '', 'runner', 'root'}:
        assert not re.search(rf'\b{re.escape(word)}\b', text, re.I), f'"{word}" stands in the example'
    (home / 'answers.json').write_text(text, encoding='utf-8')
    (home / 'art').mkdir()
    for day, svg in pictures.items():
        (home / 'art' / f'{day}.svg').write_text(svg, encoding='utf-8')


def make(language, target):
    sys.path.insert(0, str(ROOT / 'scripts'))
    # A time zone in which it is afternoon now, so that today has something in it whenever this runs.
    ahead = (HOUR - datetime.now(timezone.utc).hour + 11) % 24 - 11
    zone = 'Etc/GMT' + (f'{-ahead:+d}' if ahead else '')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app, home = Path(folder, 'Recollie'), Path(folder, 'robin')
        for name in ('backend', 'demo', 'lang', 'dist', 'scripts'):
            shutil.copytree(ROOT / name, app / name, ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('.claude/projects', '.codex', '.copilot', 'AppData/Roaming/Cursor/User/globalStorage', '.config/Cursor/User/globalStorage'):
            (home / name).mkdir(parents=True)
        shutil.copy2(ROOT / 'package.json', app)
        (app / 'data').mkdir()
        (app / 'data' / 'settings.json').write_text(json.dumps({'language': language, 'timezone': zone, 'welcomed': True, 'agents': ['claude', 'codex', 'cursor', 'copilot'],
                                                                'ai': {job: {'provider': 'none', 'model': ''} for job in ('projects', 'steward', 'drawing')}}), encoding='utf-8')
        clean = {key: value for key, value in os.environ.items() if not key.startswith(('RECOLLIE_', 'GABIOS_', 'ANTHROPIC_'))}
        done = subprocess.run([sys.executable, str(app / 'demo' / 'make.py'), '--inside', str(app), str(home)], cwd=app, env={**clean, 'RECOLLIE_HOME': str(home), 'PYTHONUTF8': '1', 'DEMO_ROOT': str(ROOT)})
        if done.returncode:
            sys.exit(done.returncode)
        shutil.copytree(home / 'art', target / 'art')
        shutil.copy2(home / 'answers.json', target)
    page = subprocess.run(['node', str(ROOT / 'demo' / 'page.mjs')], capture_output=True, encoding='utf-8', cwd=ROOT)
    assert page.returncode == 0, page.stderr
    html = (ROOT / 'dist' / 'index.html').read_text(encoding='utf-8')
    html = re.sub(r'(<link rel="icon"[^>]*>\s*)<script>.*?</script>', lambda m: m[1] + '<script>' + page.stdout.strip() + '</script>', html, count=1, flags=re.S)
    about = {'en': 'Look around in Recollie with example data: one memory for all your AI agents, on your own computer.',
             'tr': 'Recollie’de örnek verilerle dolaş: bütün yapay zekâ ajanların için, kendi bilgisayarında tek hafıza.'}[language]
    html = html.replace('"/assets/', '"assets/' if language == 'en' else '"../assets/').replace('<html lang="en">', f'<html lang="{language}">').replace('<title>Recollie</title>', f'<title>Recollie</title>\n<meta name="description" content="{about}">\n{MAKER}')
    (target / 'index.html').write_text(html, encoding='utf-8')


def main():
    if not (ROOT / 'dist' / 'index.html').is_file():
        sys.exit('dist/ is missing: run pnpm build first.')
    target = ROOT / 'release' / 'demo'
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(ROOT / 'dist' / 'assets', target / 'assets')
    make('en', target)
    make('tr', target / 'tr')
    (target / '.nojekyll').touch()
    for sheet in (target / 'assets').glob('*.css'):
        sheet.write_text(sheet.read_text(encoding='utf-8').replace('/assets/fonts/', 'fonts/'), encoding='utf-8')
    size = sum(path.stat().st_size for path in target.rglob('*') if path.is_file())
    print(f'{target}: {size / 1e6:.1f} MB, answers {(target / "answers.json").stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--inside']:
        ROOT = Path(os.environ['DEMO_ROOT'])
        inside(Path(sys.argv[2]), Path(sys.argv[3]))
        os._exit(0)  # the helpers of the service wait for work that never comes
    main()
