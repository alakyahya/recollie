"""What Recollie does by itself beside the work: two decisions that do not go together, what was put off, whether a reminder helped, where a
project stands, the week on one page and the copy of every day. No model is asked: each answer is given here. Isolated storage only."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import ai, api_v3, atlas, board, calendar_index, contradict, copies, day_art, day_summary, domain_v2, memory_v2, options, own_picture, project_covers, project_reader, standing, steward, told, week, yours
from backend.core import TZ, Store
from backend.sources import conversation, turn

NOW = datetime.now(timezone.utc)


def ago(**span):
    return (NOW - timedelta(**span)).isoformat()


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        for started in (patch.object(options, 'FILE', self.base / 'settings.json'), patch.dict(options._kept, mark=None, value={})):
            started.start()
            self.addCleanup(started.stop)
        self.s = Store(self.base / 'db')
        self.addCleanup(self.s.close)
        app = FastAPI()
        with patch('threading.Thread.start'):  # the tables, without the workers
            for part in (memory_v2, domain_v2, steward, contradict, board, atlas, project_covers, told, week, copies, day_art, yours):
                if hasattr(part, 'setup'):
                    part.setup(self.s)
                if hasattr(part, 'router'):
                    app.include_router(part.router)
            for part in (api_v3, calendar_index, day_summary, project_reader):
                if hasattr(part, 'setup'):
                    part.setup(self.s)
        calendar_index.prepare_index(self.s.base / 'calendar.sqlite')
        self.api = TestClient(app)

    def add(self, id, title, project='Gece Treni', body='Açıklama.', kind='Karar', at=None, **more):
        self.s._index_note({'id': id, 'title': title, 'body': body, 'project': project, 'kind': kind, 'status': 'Geçerli', 'revision': 1, 'createdAt': at or ago(days=1),
                            'tags': [], 'history': [], 'sources': [], **more})
        self.s.db.commit()

    def project(self, title='Gece Treni', **properties):
        self.add('card-' + title, title, title, kind='Not', entity_type='project', properties={'aliases': [], **properties})

    def talk(self, id, *turns, project='Gece Treni', title='Konuşma', agent='Claude'):
        """(role, text, when)"""
        c = conversation(agent, id, [{**turn(role, text), 'time': at} for role, text, at in turns], str(self.base / f'{id}.jsonl'))
        c['title'] = title
        self.s.capture(c)
        self.s.db.execute('insert or replace into conversation_links(agent,session_id,held,project) values(?,?,?,?)', (agent, id, 'person', project))
        self.s.db.execute('update conversations set project=? where session_id=?', (project, id))
        self.s.db.commit()

    def answers(self, value):
        asked = patch.object(ai, 'ask_json', return_value=(value, 0.0))
        found = asked.start()
        self.addCleanup(asked.stop)
        return found


class ContradictionTests(Case):
    def setUp(self):
        super().setUp()
        self.add('old', 'Vagon rengi koyu yeşil', body='Vagonun rengi koyu yeşil olacak.', at=ago(days=20))
        self.add('new', 'Vagon rengi kırmızı', body='Vagonun rengi artık kırmızı.', at=ago(days=2))

    def pair(self, sure):
        # The records are numbered as they were sent; which number is which stands in the question.
        def answer(provider, prompt, system):
            numbers = {r['title']: r['number'] for r in json.loads(prompt)['records']}
            return {'pairs': [{'a': numbers['Vagon rengi kırmızı'], 'b': numbers['Vagon rengi koyu yeşil'], 'sure': sure, 'why': 'Renk değişti.'}]}, 0.0
        return patch.object(ai, 'ask_json', side_effect=answer)

    def test_a_newer_decision_takes_the_place_and_can_give_it_back(self):
        with self.pair(True) as ask:
            self.assertEqual(contradict.job(), 1)
            self.assertEqual(contradict.job(), 0)  # nothing changed since
            self.assertEqual(ask.call_count, 1)
        self.assertEqual((self.s.note('old')['superseded_by'], self.s.note('new').get('superseded_by')), ('new', None))
        self.assertEqual([n['id'] for n in self.s.current_notes()], ['new'])
        action = steward.overview()['actions'][0]
        steward.undo(action['id'])
        self.assertEqual({n['id'] for n in self.s.current_notes()}, {'old', 'new'})
        self.assertEqual(contradict.contradictions()['items'], [])
        with self.pair(True):
            self.assertEqual(contradict.job(), 0)  # the person's word is the last one
        self.assertIsNone(self.s.note('old').get('superseded_by'))

    def test_an_unsure_one_becomes_one_question_with_the_newer_first(self):
        with self.pair(False):
            self.assertEqual(contradict.job(), 1)
        item, = self.api.get('/api/v3/contradictions').json()['items']
        self.assertEqual((item['newer']['id'], item['older']['id'], item['why']), ('new', 'old', 'Renk değişti.'))
        self.assertEqual([n['id'] for n in self.s.context('vagon rengi', 'Gece Treni', 1800, 't')['notes']][:2], ['new', 'old'])
        self.assertEqual(self.api.post(f"/api/v3/contradictions/{item['id']}", json={'holds': 'x'}).status_code, 422)
        self.assertEqual(self.api.post(f"/api/v3/contradictions/{item['id']}", json={'holds': 'new'}).json(), {'holds': 'new', 'gone': 'old'})
        self.assertEqual(self.s.note('old')['superseded_by'], 'new')
        self.assertEqual(self.api.get('/api/v3/contradictions').json()['items'], [])
        self.assertEqual(self.api.post(f"/api/v3/contradictions/{item['id']}", json={'holds': 'new'}).status_code, 404)

    def test_both_can_hold_and_nobody_asks_again(self):
        with self.pair(False):
            contradict.job()
            item, = contradict.contradictions()['items']
            self.api.post(f"/api/v3/contradictions/{item['id']}", json={'holds': 'both'})
            self.s.put_note({'id': 'new', 'body': 'Vagonun rengi kırmızı, kapılar da.'}, expected=1)
            self.assertEqual(contradict.job(), 0)
        self.assertEqual((contradict.contradictions()['items'], len(self.s.current_notes())), ([], 2))

    def test_a_rule_for_every_project_is_never_pushed_aside_by_itself(self):
        for id in ('old', 'new'):
            self.s._index_note({**self.s.note(id), 'project': 'Genel'})
        self.s.db.commit()
        with self.pair(True):
            contradict.job()
        self.assertEqual((len(self.s.current_notes()), len(contradict.contradictions()['items'])), (2, 1))

    def test_an_answer_about_records_that_were_not_compared_is_ignored(self):
        self.answers({'pairs': [{'a': 0, 'b': 1, 'sure': True}, {'a': 1, 'b': 1, 'sure': True}, {'a': 9, 'b': 1}, 'x', {}]})
        self.assertEqual((contradict.job(), len(self.s.current_notes())), (0, 2))


class BoardTests(Case):
    def setUp(self):
        super().setUp()
        self.project()
        self.talk('s1', ('user', 'Afişi bitirelim.', ago(days=3)), ('assistant', 'Afiş bitti.', ago(days=3)), ('user', 'Kapağı sonra yaparız, şimdi sese geçelim.', ago(days=3)), ('assistant', 'Sese başladım.', ago(days=3)))

    def board(self):
        return {t['title']: t['status'] for t in domain_v2.entities(self.s, 'task')}

    def task(self, title):
        return self.s.note(next(t['id'] for t in domain_v2.entities(self.s, 'task', True) if t['title'] == title))

    def test_the_board_fills_itself_and_says_where_each_task_comes_from(self):
        ask = self.answers({'add': [{'title': 'Afişi bitir', 'status': 'done', 'conversation': 1, 'message': 1}, {'title': 'Kapağı hazırla', 'status': 'todo', 'conversation': 1, 'message': 2, 'why': 'Sonraya bırakıldı'},
                                    {'title': 'kapağı  hazırla', 'status': 'doing', 'conversation': 1}, {'title': 'Başka', 'status': 'doing', 'conversation': 7}, {'title': 'Yanlış', 'status': 'x', 'conversation': 1}, 'x']})
        self.assertEqual(board.job(), 2)
        self.assertEqual(self.board(), {'Afişi bitir': 'done', 'Kapağı hazırla': 'todo'})
        sent = json.loads(ask.call_args[0][1])
        self.assertEqual([m['text'] for m in sent['conversations'][0]['person']], ['Afişi bitirelim.', 'Kapağı sonra yaparız, şimdi sese geçelim.'])
        found = next(t for t in domain_v2.entities(self.s, 'task') if t['title'] == 'Kapağı hazırla')
        self.assertEqual((found['kept_by'], found['said_turn'], bool(found['said_in']), found['project']), ('Kâhya', 2, True, 'Gece Treni'))
        self.assertIn('Kapağı sonra yaparız', found['body'])
        self.assertEqual([n['title'] for n in standing.tasks(self.s, 'Gece Treni')], ['Kapağı hazırla'])
        self.assertEqual((board.job(), ask.call_count), (0, 1))  # nothing new was said, so nobody is asked

    def test_a_task_moves_on_with_the_next_conversation_and_undo_is_the_last_word(self):
        self.answers({'add': [{'title': 'Sesi yap', 'status': 'doing', 'conversation': 1, 'message': 2}]})
        board.job()
        self.talk('s2', ('user', 'Ses nasıl oldu?', ago(days=1)), ('assistant', 'Ses bitti, dinleyebilirsin.', ago(days=1)))
        self.answers({'change': [{'task': 1, 'status': 'done', 'conversation': 1, 'why': 'Ses bitti'}, {'task': 1, 'status': 'todo', 'conversation': 1}, {'task': 9, 'status': 'done', 'conversation': 1}]})
        self.assertEqual((board.job(), self.board()), (1, {'Sesi yap': 'done'}))
        action = steward.overview()['actions'][0]
        self.assertEqual((action['action'], action['reason']), ('task_move', 'Ses bitti'))
        steward.undo(action['id'])
        self.assertEqual(self.board(), {'Sesi yap': 'doing'})
        self.s.meta('board:card-Gece Treni', '0')
        self.assertEqual((board.job(), self.board()), (0, {'Sesi yap': 'doing'}))

    def test_what_the_person_moved_or_put_away_stays_as_they_left_it(self):
        self.answers({'add': [{'title': 'Sesi yap', 'status': 'doing', 'conversation': 1}, {'title': 'Kapağı hazırla', 'status': 'todo', 'conversation': 1}]})
        board.job()
        one, other = self.task('Sesi yap'), self.task('Kapağı hazırla')
        domain_v2.mutate(self.s, 'task', {'properties': {'status': 'blocked'}, 'expectedRevision': one['revision']}, one['id'])
        domain_v2.mutate(self.s, 'task', {'archived': True, 'expectedRevision': other['revision']}, other['id'])
        self.s.meta('board:card-Gece Treni', '0')
        ask = self.answers({'change': [{'task': n, 'status': 'done', 'conversation': 1} for n in (1, 2)], 'add': [{'title': 'Kapağı hazırla', 'status': 'todo', 'conversation': 1}]})
        self.assertEqual((board.job(), self.board()), (0, {'Sesi yap': 'blocked'}))
        self.assertIn('put_away', [t['status'] for t in json.loads(ask.call_args[0][1])['board']])

    def test_undoing_a_new_task_takes_it_off_the_board(self):
        self.answers({'add': [{'title': 'Sesi yap', 'status': 'doing', 'conversation': 1}]})
        board.job()
        steward.undo(steward.overview()['actions'][0]['id'])
        self.assertEqual(self.board(), {})

    def test_work_nobody_speaks_of_goes_back_to_the_list(self):
        self.answers({'add': [{'title': 'Sesi yap', 'status': 'doing', 'conversation': 1}]})
        board.job()
        self.assertEqual(board.rest(), 0)
        with patch.object(board, 'QUIET', 2 * 24 * 3600):  # it was spoken of three days ago, although it was written down just now
            self.assertEqual((board.rest(), self.board()), (1, {'Sesi yap': 'todo'}))

    def test_a_task_shows_when_it_was_spoken_of_until_the_person_touches_it(self):
        self.answers({'add': [{'title': 'Sesi yap', 'status': 'doing', 'conversation': 1}]})
        board.job()
        [task] = domain_v2.entities(self.s, 'task')
        self.assertEqual((task['at'][:10], task['updatedAt'][:10]), (ago(days=3)[:10], ago()[:10]))
        task = domain_v2.mutate(self.s, 'task', {'properties': {'priority': 'high'}, 'expectedRevision': task['revision']}, task['id'])
        self.assertEqual(task['at'], task['updatedAt'])

    def test_a_script_is_not_the_person(self):
        self.s.db.execute("update conversation_links set held='program'")
        self.s.db.commit()
        ask = self.answers({})
        self.assertEqual((board.job(), ask.call_count), (0, 0))


class AtlasTests(Case):
    def setUp(self):
        super().setUp()
        for place, (id, title, project) in enumerate((('a', 'Mektupta reklam olmaz asla', 'Ekmek'), ('b', 'Oyunda reklam olmaz asla', 'Fener'), ('c', 'Çatı penceresi kuzeye bakar', 'Çatı'), ('d', 'Fener gece yanar', 'Ekmek'))):
            self.add(id, title, project, body='', at=ago(days=place + 1))
            self.project(project)
        near = patch.object(atlas, 'candidates', return_value=([(.9, 'a', 'b'), (.5, 'a', 'c')], True))
        near.start()
        self.addCleanup(near.stop)

    def links(self):
        return {(l['a'], l['b']): l['type'] for l in self.api.get('/api/v3/atlas').json()['links']}

    def judge(self, *pairs):
        """(a, b, what) with the titles the question shows."""
        def answer(job, prompt, system):
            sent = json.loads(prompt)
            ids = {r['number']: r['title'] for r in sent['records']}
            said = []
            for one in sent['pairs']:
                both = (self.title[ids[one['a']]], one.get('project') or self.title[ids[one['b']]])
                said += [{'pair': one['pair'], 'is': what, 'why': 'Reklam yasağı'} for a, b, what in pairs if (a, b) == both]
            return {'pairs': [*said, {'pair': 99, 'is': 'same'}, {'pair': 0, 'is': 'same'}, 'x']}, 0.0
        self.title = {n['title']: n['id'] for n in self.s.records()}
        return patch.object(ai, 'ask_json', side_effect=answer)

    def test_only_what_is_very_near_is_drawn_before_it_was_judged(self):
        self.assertEqual(self.links(), {('a', 'b'): 'guess'})

    def test_what_was_judged_is_drawn_with_its_reason_and_the_rest_is_not(self):
        with self.judge(('a', 'b', 'same'), ('d', 'Fener', 'concerns')) as ask:
            self.assertEqual(atlas.job(), 2)
            self.assertEqual(atlas.job(), 0)
            self.assertEqual(ask.call_count, 1)
        self.assertEqual(self.links(), {('a', 'b'): 'same', ('d', 'project Fener'): 'concerns'})
        self.assertEqual({l['why'] for l in atlas.atlas()['links']}, {'Reklam yasağı'})
        self.s.put_note({'id': 'a', 'body': 'Artık başka bir şey.'}, expected=1)  # the judgement was about other words
        self.assertEqual(self.links(), {('d', 'project Fener'): 'concerns'})
        with self.judge():
            atlas.job()
        self.assertEqual(self.links(), {('d', 'project Fener'): 'concerns'})

    def test_a_connection_the_person_took_out_stays_out_and_can_come_back(self):
        with self.judge(('a', 'b', 'same')):
            atlas.job()
            self.assertEqual(self.api.post('/api/v3/atlas/ties', json={'a': 'b', 'b': 'a', 'wrong': True}).status_code, 200)
            self.assertEqual(self.links(), {})
            self.s.put_note({'id': 'a', 'body': 'Yeni açıklama.'}, expected=1)
            atlas.job()
            self.assertEqual(self.links(), {})
        self.api.post('/api/v3/atlas/ties', json={'a': 'a', 'b': 'b', 'wrong': False})
        with self.judge(('a', 'b', 'same')):
            atlas.job()
        self.assertEqual(self.links(), {('a', 'b'): 'same'})
        for wrong in ({'a': 'a', 'b': 'zz', 'wrong': True}, {'a': 'a', 'b': 'b'}, {'a': 1, 'b': 'b', 'wrong': True}):
            self.assertIn(self.api.post('/api/v3/atlas/ties', json=wrong).status_code, (404, 422))

    def test_no_record_gets_more_guesses_than_a_few(self):
        kept = atlas.thin([(.9 - n / 100, 'x', f'y{n}') for n in range(20)], 50)
        self.assertEqual([one['b'] for one in kept], ['y0', 'y1', 'y2', 'y3'])


class OwnPictureTests(Case):
    def picture(self, path, size=(1200, 630), colour='#208040'):
        from PIL import Image, ImageDraw
        path = self.base / 'work' / path
        path.parent.mkdir(parents=True, exist_ok=True)
        image = Image.effect_noise(size, 60).convert('RGB')
        ImageDraw.Draw(image).rectangle((0, 0, size[0], 40), fill=colour)
        image.save(path)
        return path

    def find(self):
        with patch.object(own_picture, 'home_of', return_value=True):
            return own_picture.find([str(self.base / 'work')])

    def test_the_picture_for_social_networks_comes_before_a_logo_and_tests_do_not_count(self):
        (self.base / 'work').mkdir()
        self.assertIsNone(self.find())
        self.picture('node_modules/x/cover.png')
        self.picture('assets/test-cover.png')
        self.picture('src/photo.png')
        self.assertIsNone(self.find())
        logo = self.picture('assets/logo.png', (400, 400))
        self.assertEqual(self.find(), logo)
        cover = self.picture('public/og-image.png')
        self.assertEqual(self.find(), cover)

    def test_works_that_stand_side_by_side_do_not_speak_for_their_folder(self):
        for name in ('Bir', 'İki'):
            self.picture(f'{name}/public/hero.png')
            (self.base / 'work' / name / 'package.json').write_text('{}')
        self.assertIsNone(self.find())

    def test_the_folder_with_the_name_of_the_project_comes_first_and_the_newer_logo_wins(self):
        import os
        self.picture('Demolar/public/og-image.png')
        old, new = self.picture('Gece Treni/logo/logo-a.png', (500, 500)), self.picture('Gece Treni/logo/logo-yeni.png', (500, 500))
        self.picture('Gece Treni/logo/onizleme-karsilastirma.png')
        os.utime(old, (1e9, 1e9))
        work = self.base / 'work'
        with patch.object(own_picture, 'home_of', return_value=True):
            self.assertEqual(own_picture.find([str(work / 'Demolar'), str(work / 'Gece Treni')], 'GeceTreni'), new)

    def test_a_throw_away_folder_is_not_searched(self):
        self.assertFalse(own_picture.home_of(str(self.base)))  # it stands in the folder for temporary files

    def test_the_steward_gives_a_cover_and_what_the_person_chose_is_left_alone(self):
        self.project()
        self.project('Seçilmiş')
        self.talk('s1', ('user', 'Afiş', ago(days=1)))
        self.talk('s2', ('user', 'Afiş', ago(days=1)), project='Seçilmiş')
        self.api.post('/api/v3/project-covers/card-Seçilmiş', json={'kind': 'usual'})
        self.picture('kapak.png')
        folders = {name: [str(self.base / 'work')] for name in ('Gece Treni', 'Seçilmiş')}
        with patch.object(own_picture, 'home_of', return_value=True), patch.object(project_covers.links, 'folders', return_value=folders), patch.object(ai, 'available', return_value=False):
            self.assertEqual(project_covers.job(), 1)
            self.assertEqual(project_covers.job(), 0)
            covers = project_covers.covers()['covers']
            self.assertEqual((covers['card-Gece Treni']['kind'], covers['card-Seçilmiş']['kind']), ('picture', 'usual'))
            self.assertEqual(self.api.get(covers['card-Gece Treni']['url']).status_code, 200)
            steward.undo(steward.overview()['actions'][0]['id'])
            self.assertEqual(project_covers.covers()['covers']['card-Gece Treni']['kind'], 'usual')
            self.assertEqual(project_covers.job(), 0)  # undone is the person's word


class ToldTests(Case):
    def setUp(self):
        super().setUp()
        for id, title, body in (('kira', 'Atölye kirası her ayın beşinde ödenir', 'Ev sahibiyle konuşuldu, kira 12.400 lira ve her ayın beşinde yatıyor.'),
                                ('renk', 'Vagon rengi koyu yeşil', 'Kapakta ve afişte koyu yeşil kullanılır.'), ('ses', 'Anlatıcı sesi kadın olacak', 'Bölümlerin hepsinde aynı ses.')):
            self.add(id, title, body=body)
        self.ask = 'atölye kirasını ayın kaçında ödüyorduk'

    def rows(self):
        return [dict(r) for r in self.s.db.execute('select * from told order by id')]

    def test_a_message_that_is_asked_about_again_is_answered_once(self):
        self.assertIn('12.400', self.s.recall(self.ask, agent='Antigravity', session='s'))
        self.assertEqual(self.s.recall(self.ask, agent='Antigravity', session='s'), '')
        self.assertEqual([(r['agent'], r['session_id'], r['note_id'], r['trace']) for r in self.rows()], [('Antigravity', 's', 'kira', None)])

    def test_a_trace_is_what_only_the_record_brought_in(self):
        note = self.s.note('kira')
        self.assertEqual(told.trace(note, self.ask, 'Kira 12.400 lira, beşinde yatıyor.'), 1)
        self.assertEqual(told.trace(note, self.ask, 'Atölye kirası için bir kayıt bulamadım.'), 0)
        self.assertEqual(told.trace({'title': 'Atölye kirası', 'body': ''}, 'atölye kirası', 'Atölye kirası.'), -1)

    def test_it_is_judged_when_the_answer_stands_in_the_conversation(self):
        self.s.recall(self.ask, agent='Claude Code', session='s')
        self.assertEqual(told.look(), 0)  # too early
        self.s.db.execute('update told set at=?', (ago(hours=2),))
        self.talk('s', ('user', self.ask, ago(hours=2)), ('assistant', 'Kira 12.400 lira, her ayın beşinde yatıyor.', ago(hours=1, minutes=59)), ('user', 'Sağ ol.', ago(hours=1)))
        self.assertEqual((told.look(), self.rows()[0]['trace']), (1, 1))
        found = self.api.get('/api/v3/told').json()
        self.assertEqual((found['times'], found['helped'], found['last'][0]['record']['title']), (1, 1, 'Atölye kirası her ayın beşinde ödenir'))
        self.s.db.execute("insert into told(at,agent,session_id,note_id) values(?,'x','nobody','renk')", (ago(days=5),))
        self.s.db.commit()
        told.look()
        self.assertEqual(len(self.rows()), 1)  # nobody will ever know about that one

    def test_what_did_not_fit_has_to_be_surer_next_time_and_can_be_taken_back(self):
        self.s.recall(self.ask, agent='a', session='1')
        row = self.rows()[0]['id']
        self.assertEqual(self.api.post(f'/api/v3/told/{row}', json={'wrong': True}).json(), {'id': row, 'wrong': True})
        self.assertAlmostEqual(told.hold('kira'), .2)
        self.assertEqual(told.hold('renk'), 0)  # one mistake says nothing about the others
        self.assertEqual([one['id'] for one in told.week()['useless']], ['kira'])
        for _ in range(2):
            self.s.db.execute("insert into told(at,note_id,wrong) values(?,'kira',1)", (ago(),))
        self.s.db.commit()
        self.assertAlmostEqual(told.hold('kira'), .56)
        self.assertEqual(self.s.recall(self.ask, agent='a', session='2'), '')
        self.assertIn('kira', [n['id'] for n in self.s.context(self.ask, 'Gece Treni', 1800, 't')['notes']])  # who asks still finds it
        self.s.db.execute('update told set wrong=0')
        self.s.db.commit()
        self.assertIn('12.400', self.s.recall(self.ask, agent='a', session='3'))
        self.assertEqual(self.api.post('/api/v3/told/999', json={'wrong': True}).status_code, 404)

    def test_a_record_that_never_left_a_trace_is_held_back(self):
        self.s.db.executemany("insert into told(at,note_id,trace) values(?,'renk',0)", [(ago(days=40),)] * told.OFTEN)
        self.s.db.commit()
        self.assertAlmostEqual(told.hold('renk'), .15)


class StandingTests(Case):
    def test_a_session_hears_where_its_project_stands(self):
        self.project(purpose='Gece trenleri için bir oyun', next_step='Kapağı bitir')
        self.add('t1', 'Bilet sesi', kind='Görev', entity_type='task', properties={'status': 'blocked', 'project_id': 'card-Gece Treni'})
        self.add('t2', 'Bitmiş iş', kind='Görev', entity_type='task', properties={'status': 'done', 'project_id': 'card-Gece Treni'})
        self.add('renk', 'Vagon rengi yeşil')
        self.talk('s1', ('user', 'Afişe başlayalım.', ago(days=1)), ('assistant', 'Afişin taslağı hazır.', ago(days=1)), title='Afiş')
        text = self.s.welcome(session='s1')
        for part in ('Where the project “Gece Treni” stands', 'What it is: Gece trenleri', 'Next step: Kapağı bitir', 'Open tasks: Bilet sesi', 'Vagon rengi yeşil'):
            self.assertIn(part, text)
        self.assertNotIn('Bitmiş iş', text)
        self.assertNotIn('Afişe başlayalım', text)  # the session itself knows what was said in it
        told_ = '\n'.join(standing.lines(self.s, 'Gece Treni'))
        self.assertIn('Afişe başlayalım', told_)
        self.assertIn('Afişin taslağı hazır', told_)

    def test_nothing_is_said_where_the_project_is_not_known(self):
        self.assertEqual(self.s.welcome(cwd=str(self.base / 'nowhere'), session='new'), '')


class WeekTests(Case):
    def setUp(self):
        super().setUp()
        self.start = week.monday(datetime.now(TZ).date()) - timedelta(days=7)
        at = (week.bounds(self.start)[0] + timedelta(days=1, hours=10)).isoformat()
        self.project(next_step='Kapağı bitir')
        self.talk('s1', ('user', 'Afişi bitirelim.', at), ('assistant', 'Bitti.', at), title='Afiş')
        calendar_index.update_index(self.s, self.s.base / 'calendar.sqlite', {})
        self.s.changed('calendar')

    def test_the_page_counts_and_the_sentences_come_once(self):
        found = self.api.get(f'/api/v3/week/{self.start + timedelta(days=3)}').json()
        self.assertEqual((found['start'], len(found['days']), found['conversations'], found['current'], found['text']), (self.start.isoformat(), 7, 1, False, ''))
        self.assertEqual([(p['project'], p['next'], p['talks'][0]['title']) for p in found['projects']], [('Gece Treni', 'Kapağı bitir', 'Afişi bitirelim.')])
        ask = self.answers({'week': 'Afiş haftası.', 'projects': [{'project': 'Gece Treni', 'done': 'Afiş bitti.', 'open': ''}, {'project': 'Uydurma', 'done': 'x'}, 'x']})
        self.assertEqual([week.job(), week.job()], [1, 0])
        self.assertEqual(ask.call_count, 1)
        found = self.api.get(f'/api/v3/week/{self.start}').json()
        self.assertEqual((found['text'], [p['done'] for p in found['projects']]), ('Afiş haftası.', ['Afiş bitti.']))

    def test_a_day_that_is_none(self):
        for day in ('2026-13-01', 'x', '20260101'):
            self.assertEqual(self.api.get(f'/api/v3/week/{day}').status_code, 400, day)

    def test_nobody_to_write_it(self):
        with patch.object(ai, 'available', return_value=False):
            self.assertEqual(self.api.post(f'/api/v3/week/{self.start}').status_code, 503)


class CopyTests(Case):
    def setUp(self):
        super().setUp()
        self.add('renk', 'Vagon rengi yeşil')

    def test_a_copy_a_day_and_only_the_last_ones_stay(self):
        folder = copies.place()
        folder.mkdir(parents=True)
        for day in range(1, 9):
            (folder / f'recollie-2026-01-0{day}.sqlite').write_bytes(b'x')
        (folder / 'mine.sqlite').write_bytes(b'mine')
        self.assertTrue(copies.due())
        made = self.api.post('/api/v3/copies/make').json()
        self.assertEqual((len(made['made']), made['made'][0]['day'], made['error']), (5, datetime.now(TZ).date().isoformat(), ''))
        self.assertFalse(copies.due())
        self.assertEqual((folder / 'mine.sqlite').read_bytes(), b'mine')
        with closing(sqlite3.connect(folder / made['made'][0]['name'])) as db:
            self.assertEqual(db.execute('select count(*) from notes').fetchone()[0], 1)
        self.assertEqual([path.name for path in folder.iterdir() if path.suffix == '.part'], [])

    def test_the_choices(self):
        other = self.base / 'elsewhere'
        other.mkdir()
        for wrong in ({'keep': 4}, {'keep': True}, {'folder': 'relative'}, {'folder': str(self.base / 'missing')}):
            self.assertEqual(self.api.post('/api/v3/copies', json=wrong).status_code, 422, wrong)
        self.assertEqual(self.api.post('/api/v3/copies', json={'keep': 3, 'folder': str(other)}).json()['place'], str(other))
        self.api.post('/api/v3/copies/make')
        self.assertEqual(len(list(other.glob('recollie-*.sqlite'))), 1)
        self.assertFalse(self.api.post('/api/v3/copies', json={'on': False}).json()['on'])
        self.assertFalse(copies.due())

    def test_no_room_is_said_and_the_old_ones_stay(self):
        self.assertEqual(self.api.post('/api/v3/copies/make').status_code, 200)
        with patch.object(copies.shutil, 'disk_usage', return_value=type('Disk', (), {'free': 1})):
            self.assertEqual(self.api.post('/api/v3/copies/make').status_code, 409)
        self.assertEqual(len(copies.kept()), 1)
        self.assertTrue(copies.state()['error'])

    def test_going_back_puts_the_copy_where_the_next_start_takes_it(self):
        name = self.api.post('/api/v3/copies/make').json()['made'][0]['name']
        self.add('spaeter', 'Sonradan gelen')
        with patch.object(copies.threading, 'Timer') as timer:
            self.assertTrue(self.api.post('/api/v3/copies/back', json={'name': name}).json()['restarting'])
            self.assertTrue(timer.called)
        with closing(sqlite3.connect(self.s.base / 'restore' / copies.DATABASE)) as db:
            self.assertEqual([r[0] for r in db.execute('select id from notes')], ['renk'])
        self.assertEqual(self.api.post('/api/v3/copies/back', json={'name': '../settings.json'}).status_code, 404)

    def test_a_damaged_copy_changes_nothing(self):
        folder = copies.place()
        folder.mkdir(parents=True)
        (folder / 'recollie-2026-01-01.sqlite').write_bytes(b'no database')
        self.assertEqual(self.api.post('/api/v3/copies/back', json={'name': 'recollie-2026-01-01.sqlite'}).status_code, 422)
        self.assertFalse((self.s.base / 'restore').exists())

    def test_what_is_forgotten_leaves_the_copies_too(self):
        folder = copies.place()
        folder.mkdir(parents=True)
        (folder / 'recollie-2026-01-01.sqlite').write_bytes(b'from before')
        copies.renew()
        self.assertEqual([path.name for path in copies.kept()], [f'recollie-{datetime.now(TZ).date().isoformat()}.sqlite'])


if __name__ == '__main__':
    unittest.main()
