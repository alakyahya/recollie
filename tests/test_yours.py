"""Taking conversations out, keeping folders out, going on in an agent, and the way to another computer. Isolated storage only."""
import json
import os
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import agent_protocol_v2, ai, core, options, yours
from backend.core import Store
from backend.sources import conversation, turn, unwrapped


class YoursTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        for started in (patch.object(options, 'FILE', self.base / 'settings.json'), patch.dict(options._kept, mark=None, value={})):
            started.start()
            self.addCleanup(started.stop)
        self.s = Store(self.base / 'db')
        self.addCleanup(self.s.close)
        yours.setup(self.s)
        agent_protocol_v2.setup(self.s)
        app = FastAPI()
        app.include_router(yours.router)
        self.api = TestClient(app)

    def say(self, id, *texts, cwd='', parent=''):
        c = conversation('Claude', id, [turn('user', text) for text in texts], str(self.base / f'{id}.jsonl'), cwd=cwd, parent=parent)
        result = self.s.capture(c)
        row = self.s.db.execute('select hash from conversations where session_id=?', (id,)).fetchone()
        return result, row and row[0]

    def rule(self, title, *shas, **more):
        return self.s.put_note({'title': title, 'body': title, 'kind': 'Kural', 'status': 'Geçerli', 'project': 'Genel',
                                'sources': [{'conversation': sha, 'turn': 0, 'quote': title} for sha in shas], **more})

    def test_forgetting_takes_out_the_conversation_and_what_rests_on_it_alone(self):
        _, one = self.say('one', 'Her zaman zürafa mavisi kullan.')
        _, grown = self.say('one', 'Her zaman zürafa mavisi kullan.', 'Devam et.')
        _, two = self.say('two', 'Başka bir konu konuşuyoruz.')
        _, helper = self.say('kid', 'zürafa mavisi ile ilgili yardımcı', parent='one')
        only, both = self.rule('Zürafa mavisi', one), self.rule('İkisinde de', grown, two)
        self.assertEqual(self.api.get(f'/api/v3/conversations/{grown}/records').json()['items'][0]['places'][0]['turn'], 0)
        self.assertEqual(self.api.get('/api/v3/learned').json()['learned'], {grown: 2, two: 1})
        self.assertEqual(self.api.get(f'/api/v3/conversations/{grown}/forget').json(), {'conversations': 2, 'records': 1, 'copies': 0})
        self.assertEqual(self.api.post(f'/api/v3/conversations/{one}/forget').json(), {'conversations': 2, 'records': 1})
        self.assertEqual([r[0] for r in self.s.db.execute('select session_id from conversations')], ['two'])
        self.assertRaises(KeyError, self.s.note, only['id'])
        self.assertEqual([s['conversation'] for s in self.s.note(both['id'])['sources']], [two])
        self.assertEqual(self.s.search_history('zürafa')['matches'], [])
        self.assertEqual(self.say('one', 'Her zaman zürafa mavisi kullan.', 'Yeni söz.'), ('empty', None))
        self.assertEqual({r['session_id'] for r in self.api.get('/api/v3/forgotten').json()['items']}, {'one', 'kid'})
        self.api.post('/api/v3/forgotten/undo', json={'agent': 'Claude', 'session_id': 'one'})
        self.assertEqual(self.say('one', 'Her zaman zürafa mavisi kullan.')[0], 'captured')

    def test_a_folder_that_is_not_read(self):
        private = str(self.base / 'private')
        self.say('before', 'Eskiden okunan söz burada.', cwd=private + '\\deep')
        self.say('beside', 'Benzer adlı klasördeki söz.', cwd=private + ' not')
        self.assertEqual(self.api.post('/api/v3/unread', json={'folder': private}).json()['before'], 1)
        self.assertEqual(self.say('after', 'Yeni gizli söz.', cwd=private)[0], 'empty')
        self.assertEqual(self.api.post('/api/v3/unread', json={'folder': private, 'forget': True}).json()['before'], 0)
        self.assertEqual([r[0] for r in self.s.db.execute('select session_id from conversations')], ['beside'])
        self.assertEqual(self.api.post('/api/v3/unread', json={'folder': 'yok'}).status_code, 422)
        self.assertEqual(self.api.post('/api/v3/unread', json={'folder': private.upper(), 'remove': True}).json()['unread'], [])
        self.assertEqual(self.say('after', 'Yeni gizli söz.', cwd=private)[0], 'captured')

    def test_readers(self):
        rule = self.rule('Türkçe konuş')
        self.s.context('merhaba', 'Tümü', 2000, 'claude-code')
        self.s.context('merhaba', 'Tümü', 2000, 'some script')
        self.assertEqual(list(self.api.get('/api/v3/readers').json()['readers'][rule['id']]), ['Claude'])

    def test_what_did_not_fit_was_not_read(self):
        notes = [self.rule(f'{n}. kural: kapaklar için uzun bir başlık') for n in range(40)]
        app = FastAPI()
        app.include_router(agent_protocol_v2.router)
        told = TestClient(app).post('/api/v2/agent-sessions/open', json={'agent': 'Codex', 'session_id': 's' * 200, 'project': 'p' * 120, 'query': 'uzun soru ' * 80, 'budget': 600}).json()['context']
        read = json.loads(self.s.db.execute('select note_ids from usage').fetchone()[0])
        titles = {n['id']: n['title'] for n in notes}
        self.assertEqual({titles[id] for id in read}, set(told['general_rules']) | {n['title'] for n in told['notes']})

    def test_going_on(self):
        project = self.s.put_note({'title': 'Mossy "x" & calc', 'project': 'Mossy "x" & calc', 'body': '', 'kind': 'Proje', 'entity_type': 'project',
                                   'properties': {'purpose': 'Bitki bakımı', 'next_step': 'Bildirimleri dene'}})
        text = self.api.get(f"/api/v3/projects/{project['id']}/handoff").json()['text']
        self.assertIn('Bildirimleri dene', text)
        self.assertEqual(unwrapped(yours.command('claude', 'claude.exe', 'C:\\', text)[1]), '')
        script = yours.command('codex', 'codex.cmd', 'C:\\', text)[-1]
        if os.name == 'nt':  # there it goes through cmd.exe
            self.assertFalse(set('"%^!&|<>\n') & set(script))
        started = []
        with patch.dict(ai.PROVIDERS['claude'], find=lambda: 'claude.exe'), patch.object(ai, 'which', lambda name: name), \
                patch.object(ai.subprocess, 'Popen', lambda arguments, **o: started.append(arguments)):
            self.assertEqual(self.api.post(f"/api/v3/projects/{project['id']}/continue", json={'agent': 'claude'}).status_code, 200)
        self.assertIn('claude.exe', started[0][0] if os.name == 'nt' else started[0][-1])  # elsewhere a terminal gets the whole line
        self.assertEqual(self.api.post(f"/api/v3/projects/{project['id']}/continue", json={'agent': 'nobody'}).status_code, 409)

    def test_backup_and_back(self):
        self.say('one', 'Yedekteki söz.')
        (self.base / 'db' / 'day-covers').mkdir()
        (self.base / 'db' / 'day-covers' / 'abc.webp').write_bytes(b'picture')
        self.assertEqual(self.api.post('/api/v3/backup', json={'password': 'kısa'}).status_code, 422)
        made = self.api.post('/api/v3/backup', json={'password': 'şifreli yedek'}).json()
        file = self.api.get('/api/v3/backup/' + made['ticket']).content
        self.assertEqual(len(file), made['size'])
        self.assertEqual(self.api.get('/api/v3/backup/' + made['ticket']).status_code, 404)
        self.assertFalse(b'SQLite' in file or b'PK' == file[:2])
        self.say('two', 'Yedekten sonraki söz.')
        back = lambda content, password='şifreli yedek': self.api.post('/api/v3/restore', content=content, headers={'X-Recollie-Password': quote(password)})
        with patch.object(yours.threading, 'Timer'):
            for wrong in (b'no backup', file[:-1], file[:200] + b'x' + file[201:]):
                self.assertEqual(back(wrong).status_code, 422)
            self.assertIn('Parola', back(file, 'başka bir şey').json()['detail'])
            self.assertIsNone(yours.put_in_place(self.base / 'db'))
            (self.base / 'db' / 'day-covers' / 'abc.webp').unlink()
            self.assertEqual(back(file).json()['conversations'], 1)
        self.s.close()
        aside = yours.put_in_place(self.base / 'db')
        self.assertTrue((aside / 'gabios.sqlite').is_file())
        self.assertEqual((self.base / 'db' / 'day-covers' / 'abc.webp').read_bytes(), b'picture')
        again = Store(self.base / 'db')
        self.addCleanup(again.close)
        self.assertEqual([r[0] for r in again.db.execute('select session_id from conversations')], ['one'])

    def test_a_backup_of_many_pieces(self):
        plain, sealed, opened = (self.base / name for name in ('plain', 'sealed', 'opened'))
        for size in (0, 63, 64, 65, 200):
            with patch.object(yours, 'PIECE', 64):
                plain.write_bytes(bytes(range(256))[:size])
                yours.lock(plain, sealed, 'parola parola')
                yours.unlock(sealed, opened, 'parola parola')
                self.assertEqual(opened.read_bytes(), plain.read_bytes())
        whole = sealed.read_bytes()
        head = len(yours.MAGIC) + 23
        pieces = [whole[head:][i:i + 80] for i in range(0, len(whole) - head, 80)]
        for changed in (pieces[:-1], [pieces[1], pieces[0], *pieces[2:]], pieces[1:]):  # cut off at the end of a piece, in another order, without the first
            sealed.write_bytes(whole[:head] + b''.join(changed))
            with patch.object(yours, 'PIECE', 64), self.assertRaises((ValueError, PermissionError)):
                yours.unlock(sealed, opened, 'parola parola')

    def test_keys_and_passwords(self):
        key = 'sk-ant-' + 'a1B2' * 8
        said = lambda sha: core.unpack(self.s.db.execute('select messages from conversations where hash=?', (sha,)).fetchone()[0])[0]['text']
        _, hidden = self.say('one', f'Bu anahtar: {key} olsun.')
        self.assertNotIn(key, said(hidden))
        options.save(secrets='keep')
        _, kept = self.say('two', f'Bu anahtar: {key} olsun, password: "zürafa-12345" ve devam.')
        self.assertIn(key, said(kept))
        self.assertTrue(self.s.search_history('zürafa')['matches'])
        rule = self.rule(f'Anahtar {key}', kept)
        self.assertIn(key, self.s.note(rule['id'])['title'])
        with patch.dict(ai.PROVIDERS['claude'], ask=lambda prompt, *_: (prompt, 0)):
            options.save(ai={'steward': {'provider': 'claude', 'model': ''}})
            self.assertNotIn(key, ai.ask('steward', f'Anahtar {key}', '')[0])  # never sent away
        options.save(secrets='hide')
        self.assertEqual(self.s.hide_secrets(), [1, 1])
        self.assertNotIn(key, said(kept))
        self.assertEqual(self.s.search_history('zürafa')['matches'], [])
        self.s.db.commit()
        self.assertNotIn(key, json.dumps(self.s.note(rule['id']), ensure_ascii=False))
        for row in self.s.db.execute('select data from note_revisions'):
            self.assertNotIn(key, zlib.decompress(row[0]).decode())
        self.assertEqual(self.s.hide_secrets(), [0, 0])


if __name__ == '__main__':
    unittest.main()
