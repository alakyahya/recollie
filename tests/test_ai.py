"""Who does the background work, and that nobody else ever gets it."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import ai, api_v3, options
from backend.core import MARK, Store
from backend.sources import conversation, turn


class AssistantTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for started in (patch.object(options, 'FILE', self.root / 'settings.json'), patch.dict(options._kept, mark=None, value={}),
                        patch.dict(ai.STATE, clear=True), patch.dict(ai._seen, clear=True), patch.object(ai.claude_client, 'on_change', lambda: None)):
            started.start()
            self.addCleanup(started.stop)

    def answers(self, **who):
        """The named assistants answer with their name; everybody else fails the test."""
        def refuse(*_):
            raise AssertionError('somebody was asked who was not chosen')
        return patch.multiple(ai, PROVIDERS={key: {**entry, 'ask': who.get(key, refuse)} for key, entry in ai.PROVIDERS.items()})

    def test_an_older_install_goes_on_with_claude(self):
        self.assertEqual([ai.choice(job) for job in ai.JOBS], [('claude', '')] * 3)

    def test_each_work_goes_to_the_one_who_was_chosen(self):
        ai.choose({'projects': {'provider': 'codex'}, 'drawing': {'provider': 'ollama', 'model': 'qwen3:8b'}, 'steward': {'provider': 'none'}})
        asked = []
        with self.answers(codex=lambda *a: asked.append(('codex', a[2])) or ('{"a": 1}', 0.0), ollama=lambda *a: asked.append(('ollama', a[2])) or ('ok', 0.0)):
            self.assertEqual(ai.ask_json('projects', 'p', 's'), ({'a': 1}, 0.0))
            ai.ask('drawing', 'p', 's')
            with self.assertRaises(ai.AIError):
                ai.ask('steward', 'p', 's')
        self.assertEqual(asked, [('codex', ''), ('ollama', 'qwen3:8b')])
        self.assertFalse(ai.available('steward'))

    def test_nobody_steps_in_when_the_chosen_one_fails(self):
        ai.choose({job: {'provider': 'codex'} for job in ai.JOBS})

        def signed_out(*_):
            raise ai.trouble('codex', 'Your refresh token was revoked. Please log out and sign in again.')
        with self.answers(codex=signed_out), self.assertRaises(ai.AIError) as caught:
            ai.ask('projects', 'p', 's')
        self.assertIn('oturumu kapalı', str(caught.exception))
        self.assertTrue(ai.STATE['codex']['signed_out'])

    def test_unknown_names_change_nothing(self):
        for wrong in ({'projects': {'provider': 'somebody'}}, {'cooking': {'provider': 'claude'}}, {'drawing': {'provider': 'claude', 'model': 'a b; c'}}):
            with self.assertRaises(ValueError):
                ai.choose(wrong)
        self.assertFalse(options.FILE.exists())

    def test_its_own_questions_do_not_become_conversations(self):
        store = Store(self.root / 'data')
        self.addCleanup(store.close) if hasattr(store, 'close') else None
        own = conversation('Codex', 'own', [turn('user', MARK + '\nSort these. Always answer with JSON.'), turn('assistant', '{}')], 'own.jsonl')
        real = conversation('Codex', 'real', [turn('user', 'Merhaba, bir oyun yapalım'), turn('assistant', 'Olur')], 'real.jsonl')
        for one in (own, real):
            store.capture(one)
        self.assertEqual([row['session_id'] for row in store.sessions()], ['real'])

    def test_the_questions_name_the_language(self):
        from backend import project_reader
        source = Path(project_reader.__file__).read_text(encoding='utf-8')
        for name in ('READ', 'TIDY'):
            self.assertIn('LANGUAGE', getattr(project_reader, name))
            self.assertIn(f"{name}.replace('LANGUAGE', spoken())", source)

    def test_settings_over_the_interface(self):
        store = Store(self.root / 'data')
        with patch.object(api_v3, 'STORE', store), patch.object(api_v3.threading, 'Timer') as timer:
            app = FastAPI()
            app.include_router(api_v3.router)
            page = TestClient(app)
            self.assertEqual(page.post('/api/v3/settings', json={'agents': ['claude', 'ollama'], 'folders': []}).json()['restarting'], True)
            self.assertEqual(timer.call_count, 1)
            self.assertEqual((options.agents(), options.folders()), (['claude', 'ollama'], []))
            self.assertFalse(page.post('/api/v3/settings', json={'agents': ['ollama', 'claude']}).json()['restarting'])
            for wrong in ({'language': 'xx'}, {'agents': ['nobody']}, {'folders': ['C:\\']}, {'folders': [str(self.root / 'missing')]}, {'folders': ['relative']}):
                self.assertEqual(page.post('/api/v3/settings', json=wrong).status_code, 422, wrong)
            self.assertEqual(json.loads(options.FILE.read_text(encoding='utf-8')), {'agents': ['claude', 'ollama'], 'folders': []})


if __name__ == '__main__':
    unittest.main()
