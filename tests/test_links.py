"""A conversation finds its project through its kin: what started it, where it was held, what it names, the same order before."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from backend import links, sources
from backend.core import Store
from backend.sources import codex_kin, conversation, said, title_of, turn, unwrapped

WS = str(links.HOME / 'İşler')
links.work_in([WS])
TEMP = str(links.HOME / 'AppData' / 'Local' / 'Temp')
RULES = '# AGENTS.md instructions\n\n<INSTRUCTIONS>\n' + rf'{WS}\Notebook ' * 5 + '\n</INSTRUCTIONS>'


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.store = Store(base / 'data')
        self.clock = 0
        for title, *aliases in (['My Game', 'Old Name'], ['Notebook'], ['Sites']):
            self.store.put_note({'title': title, 'project': title, 'body': '', 'entity_type': 'project', 'properties': {'aliases': aliases, 'origin': 'conversations'}})

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def talk(self, name, *texts, cwd='', judged=None, rule='claude', agent='Codex', at=None, **more):
        """Capture a conversation, the person speaking first and in turn with the agent; its project."""
        self.clock = at or self.clock + 1
        stamp = f'2026-05-{1 + self.clock // 60:02}T10:{self.clock % 60:02}:00Z'
        turns = [t if isinstance(t, dict) else turn('user' if n % 2 == 0 else 'assistant', t, stamp) for n, t in enumerate(texts or ('Selam', 'Selam', 'Devam'))]
        c = {**conversation(agent, name, turns, name + '.jsonl', cwd=cwd, created=stamp), **more}
        self.store.capture(c)
        if judged is not None:
            self.store.db.execute('update conversation_links set project=?,rule=? where session_id=?', (judged, rule, name))
            self.store.db.commit()
            links.settle(self.store)
        return self.project(name)

    def project(self, name):
        return self.store.db.execute('select project from conversations where session_id=?', (name,)).fetchone()[0]

    def link(self, name):
        return dict(self.store.db.execute('select * from conversation_links where session_id=?', (name,)).fetchone())

    def facts(self, *texts, cwd='', agent='Antigravity', origin=None, **more):
        turns = [{**turn('user', text), **({'source_origin': {'kind': origin}} if origin else {})} for text in texts]
        return links.facts({**conversation(agent, 'x', turns, 'x', cwd=cwd), **more}, turns, 0)

    def test_who_held_a_conversation(self):
        order = 'You are the reviewer. ' * 40
        self.assertEqual(self.facts('Selam', 'Kapıyı düzelt')['held'], 'person')
        self.assertEqual(self.facts(order)['held'], 'program')
        self.assertEqual(self.facts('Kapıyı düzelt', parent='abc')['held'], 'program')
        self.assertEqual(self.facts('Kapıyı düzelt', program=True)['held'], 'program')
        self.assertEqual(self.facts('Devam et', agent='Hermes', parent='abc')['held'], 'person')  # the same talk in its next session
        self.assertEqual(self.facts(order, agent='Hermes', parent='abc')['held'], 'program')
        self.assertEqual([codex_kin({'source': source, 'thread_source': kind})['program'] for source, kind in (
            ('vscode', 'user'), ('exec', 'user'), ('vscode', 'agent_created_thread'), ('vscode', 'guardian_review'))], [False, True, False, True])
        self.assertEqual(self.facts(order, agent='Claude', origin='human')['held'], 'person')  # Claude knows that a person sent it
        self.assertEqual(self.facts('Kapıyı düzelt', agent='Claude', origin='agent_task')['held'], 'program')
        self.assertEqual(links.facts(conversation('Codex', 'x', [turn('assistant', 'Merhaba')], 'x'), [turn('assistant', 'Merhaba')], 0)['held'], '')

    def test_antigravity_knows_who_wrote_a_message(self):
        base, (a, b, c, d, e) = Path(self.temp.name), [f'{n}0000000-0000-4000-8000-000000000000' for n in range(5)]
        for app, rows in (('antigravity', [(d, '', a), (e, '', '')]), ('antigravity-cli', [(b, 'Büyük kapı', ''), (c, '', '')])):
            (base / app).mkdir()
            with closing(sqlite3.connect(base / app / 'conversation_summaries.db')) as db:
                db.execute('create table conversation_summaries(conversation_id,title,parent_conversation_id,workspace_uris,app_data_dir,last_user_input_time)')
                db.executemany('insert into conversation_summaries values(?,?,?,?,?,?)', [(*row, '["file:///C:/Work/My%20Game"]', app, '2026-07-10 18:33:20.1234567+00:00') for row in rows])
                db.commit()
        history = base / 'antigravity-cli' / 'history.jsonl'
        history.write_text('\n'.join(json.dumps({'display': text, 'timestamp': str(1783707600000 + int(1000 * at)), **({'conversationId': where} if where else {})}) for at, text, where in (
            (0, '/model', ''), (60.4, 'Oyunun  kapısını çiz', ''), (90, 'daha büyük', b), (95, '', b), (300.6, '/model X Kapıyı boya', b), (360, '/plan', b), (420, 'Kapı ' * 900 + 'son', b))), encoding='utf-8')

        def who(app, id, *messages):
            log = base / app / 'brain' / id / 'transcript.jsonl'
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text('\n'.join(json.dumps({'step_index': step, 'source': 'USER_EXPLICIT', 'type': 'USER_INPUT', 'content': f'<USER_REQUEST>\n{text}\n</USER_REQUEST>',
                'created_at': datetime.fromtimestamp(1783707600 + at, timezone.utc).isoformat()}) for step, at, text in messages), encoding='utf-8')
            found = sources.read_agy_jsonl(log)[0]
            return [(t.get('source_origin') or {}).get('kind') for t in found['turns']], links.facts(found, found['turns'], 0)['held'], found['title'], found['cwd']

        with patch.object(sources, 'home', lambda *parts: str(base.joinpath(*parts[1:]))), patch.dict(sources._AGY_METADATA, seen=None, of={}, typed=None):
            # Typed first; typed while the agent was busy, the second time behind a command; a command that stands for other words; a long one,
            # whose middle Antigravity leaves out; and one from a script.
            typed = who('antigravity-cli', b, (0, 60, 'Oyunun kapısını çiz'), (9, 200, 'daha büyük'), (12, 340, 'Kapıyı boya'), (13, 361, 'Make a plan'),
                        (15, 700, 'Kapı ' * 400 + '<truncated 2503 bytes> son'), (19, 800, 'Devam et'))
            self.assertEqual(typed, (['human'] * 5 + ['agent_task'], 'person', 'Büyük kapı', 'C:\\Work\\My Game'))
            # At the same moment the person wrote in another conversation. What is older than the history nobody knows.
            self.assertEqual(who('antigravity-cli', c, (0, 300, '/plan Look at the door'))[:2], (['agent_task'], 'program'))
            self.assertEqual(who('antigravity-cli', a, (0, -500, 'Selam'))[:2], ([None], 'person'))
            # In the app an agent gives the first order to the one that it starts; what comes later the person wrote there.
            self.assertEqual(who('antigravity', d, (0, 60, 'Read the door'), (42, 900, 'Kapı ne oldu'))[:2], (['agent_task', None], 'program'))
            self.assertEqual(who('antigravity', d, (42, 900, 'Kapı ne oldu'))[0], [None])
            self.assertEqual(who('antigravity', e, (0, 60, 'Read the door'))[0], [None])
            self.assertEqual({id: known['program'] for id, known in sources.agy_metadata().items()}, {b: False, c: True, d: None, e: None})
            history.unlink()
            self.assertEqual(who('antigravity-cli', c, (0, 300, 'Look at the door'))[0], [None])

    def test_what_the_person_said_inside_an_agents_wrapper(self):
        thread = ('<wake reason="mention">\n<thread>\n<message from="human" id="1">Codex&#39;ten görsel iste</message>\n'
                  '<message from="agent" id="2">Tamam</message>\n</thread>\n</wake>')
        self.assertEqual(said(thread), "Codex'ten görsel iste")
        self.assertEqual(said('<realtime_delegation><input>Kamerayı aç</input><transcript_delta>user: x</transcript_delta></realtime_delegation>'), 'Kamerayı aç')
        self.assertEqual(said('<send_user_message_question_reply>[{"question":"Süre?","answer":"\\"15\\" dakika"}]</send_user_message_question_reply>'), '"15" dakika')
        self.assertEqual(unwrapped('<heartbeat>x</heartbeat>'), '')
        self.assertEqual(self.facts(thread, agent='Claude', origin='human')['said'], 1)

    def test_what_an_agent_puts_in_front_of_a_message_says_nothing(self):
        page = '<external_codex_apps_open_page>{"page_id":null}</external_codex_apps_open_page>'
        turns = [turn('user', text) for text in (RULES, page, '[$draw](C:\\skills\\draw\\SKILL.md) Kediler uçabilseydi?')]
        self.assertEqual(title_of(turns), '$draw Kediler uçabilseydi?')
        self.assertEqual(title_of(turns[:2]), 'Konuşma')
        self.assertEqual(title_of([turn('user', '# Files mentioned by the user:\n\n## a.md: C:/a.md\n\n## My request for Codex:\nBu dosyayı oku')]), 'Bu dosyayı oku')
        self.assertEqual(title_of([turn('user', '<pasted_content id="1">\nHata: dosya yok\n</pasted_content>')]), 'Hata: dosya yok')
        self.assertEqual(links.facts(conversation('Codex', 'x', turns, 'x'), turns, 0)['named'], '')

    def test_the_folders_around_a_conversation(self):
        ws = WS.lower().replace('/', '\\')
        self.assertEqual(links.around(links.clean(WS + r'\Sites/Drafts\\Base ')), [ws + r'\sites\drafts\base', ws + r'\sites\drafts', ws + r'\sites'])
        for everywhere in (WS, str(links.HOME), TEMP + r'\tmp12', r'C:\Windows\System32', r'C:\Program Files (x86)\Tool', ''):
            self.assertEqual(links.around(links.clean(everywhere)), [], everywhere)
        slug = links.dashed(WS) + '-My-Game'
        self.assertEqual(links.around(links.clean(rf'{TEMP}\claude\{slug}\abc')), ['~my-game', '~my'])
        own = str(links.HOME / 'AppData' / 'Roaming' / 'Claude' / 'scratch-workspaces' / 'a' / 'b' / 'scratch-2026-01-02-abc123').lower().replace('/', '\\')
        self.assertEqual(links.around(own + '\\images'), [own])

    def test_what_was_started_belongs_where_its_starter_belongs(self):
        session = '11111111-2222-4333-8444-555555555555'
        self.talk(session, judged='My Game', agent='Claude')
        order = 'You are the reviewer of the door. ' * 20
        self.assertEqual(self.talk('child', order, parent=session), 'My Game')
        self.assertEqual(self.talk('named', order, cwd=rf'{TEMP}\claude\0f1e\{session}\scratchpad'), 'My Game')
        self.assertEqual(self.talk('numbered', order, cwd=rf'{TEMP}\claude\s\{links.scratch(session)}\scratchpad'), 'My Game')
        self.assertEqual(self.talk('stranger', 'Another order. ' + order, cwd=rf'{TEMP}\claude\s\000000000001\scratchpad'), '')

    def test_a_folder_says_what_was_worked_on_in_it_at_that_time(self):
        self.assertEqual(self.talk('first', cwd=WS + r'\Stuff'), '')  # a folder's name makes no project
        self.talk('early', cwd=WS + r'\Stuff', judged='Notebook', at=100)
        for n in range(5):
            self.talk(f'late{n}', cwd=WS + r'\Stuff', judged='My Game', at=1000 + n)
        self.assertEqual(self.project('first'), 'My Game')
        self.assertEqual(self.talk('below', cwd=WS + r'\Stuff\art\v2', at=1010), 'My Game')
        self.assertEqual(self.talk('elsewhere', cwd=WS + r'\Other', at=1011), '')
        self.assertEqual(self.talk('called like a project', cwd=WS + r'\Shelf\old_name', at=1012), 'My Game')
        # A test of the connection in one of its folders does not take the folder out of the project.
        self.talk('ping', 'Sadece EVET yaz', cwd=WS + r'\Stuff\videos', judged='', at=1013)
        self.assertEqual(self.talk('after', cwd=WS + r'\Stuff\videos', at=1014), 'My Game')

    def test_the_folders_it_talks_about_place_a_conversation(self):
        self.talk('known', cwd=WS + r'\Game Folder', judged='My Game')
        self.talk('other', cwd=WS + r'\Notes', judged='Notebook')
        file, home = WS + r'\Game Folder\a.gd', {'cwd': str(links.HOME)}
        self.assertEqual(self.talk('one', 'Selam', f'Bak: {file}', WS + r'\Game Folder klasöründe çalış', f'`{file}` tamam', **home), 'My Game')
        self.assertEqual(self.link('one')['rule'], 'named')
        self.assertEqual(self.talk('once', 'Selam', f'Bak: {file}', **home), '')
        self.assertEqual(self.talk('two', file, file, WS + r'\Notes\b', WS + r'\Notes\c', **home), '')
        self.assertEqual(self.talk('rules', RULES, 'Tamam', **home), '')
        # Without a folder of its own a conversation was held where the first file is that the person names.
        if links.WINDOWS:  # elsewhere a path ends at the first space
            self.assertEqual(self.talk('no folder', f'{file} dosyasına bak'), 'My Game')

    def test_the_same_order_goes_where_it_went_before(self):
        order = 'Create exactly one image of the garden, number {}. ' + 'Do not edit any file. ' * 30
        for n in range(3):
            self.talk(f'given{n}', order.format(n), cwd=rf'{TEMP}\tmp{n}', judged='My Game')
        self.assertEqual(self.talk('again', order.format(77), cwd=TEMP + r'\tmp9'), 'My Game')
        self.assertEqual(self.link('again')['rule'], 'order')
        self.assertEqual(self.talk('Selam kanka'), '')

    def test_a_question_that_comes_again_in_the_same_words_goes_where_it_was_read(self):
        question = 'Bu hafta menü için kaç ayrı simge çizdin ve hangileri hazır'
        self.talk('first', question)
        self.talk('read', question, judged='My Game')
        self.assertEqual((self.project('first'), self.talk('again', question)), ('My Game', 'My Game'))
        # What fits every project says nothing.
        self.talk('short', 'kaldığımız yerden devam et', judged='My Game')
        self.assertEqual(self.talk('short again', 'kaldığımız yerden devam et'), '')

    def test_what_somebody_said_stays(self):
        self.talk('known', cwd=WS + r'\Stuff', judged='My Game')
        self.assertEqual(self.talk('declared', cwd=WS + r'\Stuff', project='Notebook'), 'Notebook')
        self.talk('chosen', cwd=WS + r'\Stuff', judged='Sites', rule='user')
        self.assertEqual(self.talk('chosen', 'Selam', 'Selam', 'Bir de şu', cwd=WS + r'\Stuff', project='Notebook'), 'Sites')
        self.talk('none', cwd=WS + r'\Stuff', judged='')
        self.assertEqual(self.talk('none', 'Selam', 'Selam', 'Devam', 'Tamam', cwd=WS + r'\Stuff'), '')

    def test_a_copy_that_knows_less_takes_nothing_away(self):
        self.talk('known', cwd=WS + r'\Stuff', judged='My Game')
        self.talk('twice', 'Selam', 'Selam', 'Kapıyı düzelt', 'Oldu', cwd=WS + r'\Stuff')
        before = self.link('twice')
        self.assertEqual(self.talk('twice', 'Selam'), 'My Game')
        self.assertEqual({**self.link('twice'), 'at': 0}, {**before, 'at': 0})

    def test_a_new_name_reaches_conversations_and_records(self):
        self.talk('known', cwd=WS + r'\Stuff', judged='My Game')
        self.talk('order', cwd=WS + r'\Stuff')
        record = self.store.put_note({'title': 'Karar', 'body': 'x', 'project': 'Old Name'})
        self.assertEqual(record['project'], 'My Game')
        card = next(n for n in self.store.all_notes() if n['title'] == 'My Game')
        self.store.put_note({'id': card['id'], 'title': 'Your Game!', 'project': 'Your Game!', 'properties': {**card['properties'], 'aliases': ['My Game', 'Old Name']}})
        links.settle(self.store)
        self.assertEqual([self.project('known'), self.project('order'), self.store.note(record['id'])['project']], ['Your Game!'] * 3)

    def test_a_project_answers_to_its_names_and_to_its_folder(self):
        self.talk('known', cwd=WS + r'\Stuff', judged='My Game')
        for name in ('my game', 'MyGame!', 'old_name', 'Old Name'):
            self.assertEqual(self.store.project_name(name), 'My Game')
        self.assertIsNone(self.store.project_name('Stuff'))
        self.assertEqual([self.store.project_called(name) for name in ('stuff', 'Genel', 'Tümü', 'Unknown')], ['My Game', 'Genel', 'Tümü', 'Unknown'])
        self.assertEqual(self.store.context('kapı', 'Stuff')['project'], 'My Game')

    def test_the_folders_of_a_project(self):
        self.talk('a', cwd=WS + r'\Studio\Notebook', judged='My Game')  # called after one project, used once for another
        self.talk('b', cwd=WS + r'\Studio\Doors\Art', judged='My Game')
        self.talk('c', cwd=WS + r'\Studio\Doors', judged='My Game')
        self.talk('d', cwd=WS + r'\Gone', judged='Sites')
        with patch.object(links.os.path, 'isdir', lambda folder: 'gone' not in folder):
            used = links.used_folders(self.store)
        self.assertEqual({name: [folder.replace('/', '\\').rpartition('\\')[2].lower() for folder in found] for name, found in used.items()}, {'Notebook': ['notebook'], 'My Game': ['doors']})

    def test_a_shelf_is_no_folder_of_a_project(self):
        home = links.HOME_
        for shelf in (r'\desktop', r'\onedrive\masaüstü', r'\onedrive - acme\documents', r'\documents\codex', r'\documents\codex\2026-01-02'):
            self.assertEqual(links.around(home + shelf), [], shelf)
        self.assertEqual(links.around(home + r'\documents\codex\2026-01-02\lamp'), [home + r'\documents\codex\2026-01-02\lamp'])
        self.assertEqual(links.around(home + r'\onedrive\desktop\game'), [home + r'\onedrive\desktop\game'])

    def test_records_go_where_their_conversation_belongs(self):
        rule = 'Bundan sonra her zaman özgün dosyaları koru ve hiçbirini silme.'
        self.talk('s', rule)
        read = next(n for n in self.store.all_notes() if n.get('origin') == 'history_candidate')
        self.assertEqual(read['project'], 'Genel')
        source = {**read['sources'][0], 'quote': 'özgün dosyaları koru'}
        self.store.put_note({'id': read['id'], 'status': 'Geçerli'}, expected=read['revision'])
        agents = [self.store.put_note({'title': 'Ajanın kaydı', 'body': project, 'project': project, 'status': 'İncelemede', 'origin': 'agent_record', 'sources': [source]}, actor='Codex')
                  for project in ('Notebook', 'Genel', 'Bir klasör')]
        self.talk('s', rule, judged='My Game')
        self.assertEqual((self.store.note(read['id'])['project'], self.store.note(read['id'])['status']), ('My Game', 'Geçerli'))
        # An agent filed these; the last under a name that is no project.
        self.assertEqual([self.store.note(n['id'])['project'] for n in agents], ['Notebook', 'Genel', 'My Game'])
        # Filed under the name of a folder in which a project is worked on, by nobody who was asked and with no conversation to show for it.
        self.talk('held', cwd=WS + r'\Stuff', judged='Sites')
        old = self.store.put_note({'title': 'Eski kayıt', 'body': 'x', 'project': 'Genel'})
        with self.store.lock:
            self.store._index_note({**self.store.note(old['id']), 'project': 'Stuff', 'scope': 'Stuff'})
            self.store.db.commit()
        links.settle(self.store)
        self.assertEqual((self.store.note(old['id'])['project'], self.store.note(old['id'])['scope']), ('Sites', 'Sites'))
        # What the person moved stays where they put it.
        self.store.put_note({'id': read['id'], 'project': 'Genel'})
        links.settle(self.store)
        self.assertEqual((self.store.note(read['id'])['project'], self.store.note(read['id'])['scope']), ('Genel', 'Genel'))
        # A conversation that has no project takes back what was only read out of it.
        self.store.put_note({'id': agents[2]['id'], 'project': 'My Game', 'project_by': None}, actor='Codex')
        self.talk('s', rule, judged='')
        self.assertEqual(self.store.note(agents[0]['id'])['project'], 'Notebook')


if __name__ == '__main__':
    unittest.main()
