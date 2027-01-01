"""What reaches an agent unasked: a record that clearly fits, once, and nothing in every other case."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from backend import options, relevance, steward
from tests.test_meaning import Case

HOOK = Path(__file__).resolve().parents[1] / 'scripts' / 'recall_hook.py'


class RecallTests(Case):
    def setUp(self):
        super().setUp()
        for id, title, body in (('kira', 'Atölye kirası her ayın beşinde ödenir', 'Ev sahibiyle konuşuldu, kira 12.400 lira ve her ayın beşinde yatıyor.'),
                                ('renk', 'Vagon rengi koyu yeşil', 'Kapakta ve afişte koyu yeşil kullanılır.'),
                                ('yedek', 'Yedekler cuma gecesi alınır', 'Harici diske, otomatik.'),
                                ('ses', 'Anlatıcı sesi kadın olacak', 'Bölümlerin hepsinde aynı ses.')):
            self.add(id, title, body=body)
        self.add('kural', 'Her zaman Türkçe konuş', 'Genel', 'Açıklama.', 'Kural')

    def told(self, prompt, **more):
        return self.store.recall(prompt, **{'agent': 'test', 'session': 's', **more})

    def test_what_clearly_fits_comes_once_in_a_session(self):
        text = self.told('atölye kirasını ayın kaçında ödüyorduk')
        self.assertIn('kira 12.400', text)
        self.assertNotIn('Vagon', text)
        self.assertTrue(text.startswith('<recollie-memory>') and text.endswith('</recollie-memory>'))
        self.assertEqual(self.told('atölye kirasını ayın kaçında ödüyorduk'), '')
        self.assertIn('12.400', self.told('atölye kirasını ayın kaçında ödüyorduk', session='another'))
        self.store.welcome(agent='test', session='s')  # the session was summed up
        self.assertIn('12.400', self.told('atölye kirasını ayın kaçında ödüyorduk'))
        self.assertEqual([r[0] for r in self.store.db.execute('select agent from usage')], ['test'] * 3)

    def test_it_says_nothing_when_nothing_fits(self):
        for prompt in ('teşekkürler', 'tamam devam et', 'hepsini sırayla yap kanka', 'bu fonksiyonu sadeleştir ve testini yaz', 'bugün hava nasıl', '', '   ', '/clear',
                       '<task-notification>atölye kirası ayın beşinde</task-notification>', '[Recollie background task] atölye kirası ayın kaçında ödenir'):
            self.assertEqual(self.told(prompt), '', prompt)

    def test_the_person_can_switch_it_off_and_leave_a_folder_out(self):
        ask = 'atölye kirasını ayın kaçında ödüyorduk'
        with patch.object(options, 'load', return_value={'unasked': False}):
            self.assertEqual((self.told(ask), self.store.welcome()), ('', ''))
        with patch.object(options, 'load', return_value={'unread': [str(Path('C:/gizli'))]}):
            self.assertEqual((self.told(ask, cwd=str(Path('C:/gizli/alt'))), self.store.welcome(str(Path('C:/gizli')))), ('', ''))
            self.assertTrue(self.told(ask, cwd=str(Path('C:/gizlice'))))

    def test_a_session_begins_with_the_rules_for_every_project(self):
        self.assertIn('- Her zaman Türkçe konuş', self.store.welcome())
        self.assertNotIn('Vagon', self.store.welcome())

    def test_what_was_told_never_counts_as_the_words_of_the_person(self):
        from backend.sources import turn
        self.assertEqual(turn('user', self.store.welcome() + '\nkirayı öde')['text'], 'kirayı öde')
        self.assertIsNone(turn('user', self.store.welcome()))

    def test_an_old_decision_brings_the_newer_one_along(self):
        from backend.meaning import Meaning
        self.add('eski', 'Depozito tutarı 5.000 lira', body='Kiracıyla depozito tutarı için anlaşıldı.', date='2026-01-10')
        self.add('yeni', 'Teminat 8.000 oldu', body='Kiracının depozitosu artırıldı.', date='2026-09-01')
        self.add('uzak', 'Depozito kutusu mavi', body='Mutfakta duruyor.', date='2026-10-01')
        near = {'eski': [1, 0, 0], 'yeni': [.8, .6, 0], 'uzak': [.3, .95, 0]}
        self.store.meaning = Meaning(self.store, ask=lambda texts, timeout: [[0, 0, 1]] * len(texts))
        self.store.meaning.vectors = {id: ('', vector) for id, vector in near.items()}
        ask = 'kiracıyla anlaşılan depozito tutarı ne kadardı'
        found = [(self.store.note(id), ['depozito'], False, behind) for id, behind in (('eski', 0), ('uzak', .3), ('yeni', .4))]
        with patch.object(self.store, 'ranked', return_value=(found, .5)), patch.object(self.store, 'project_here', return_value='Gece Treni'):
            text = self.told(ask)
            self.assertEqual([id for id in near if f'id {id}]' in text], ['eski', 'yeni'])
            self.assertLess(text.index('id eski]'), text.index('id yeni]'))
            found[2] = (self.store.note('yeni'), ['depozito'], False, .6)  # too far behind to belong to the question
            self.assertNotIn('id yeni]', self.told(ask, session='other'))

    def test_forms_of_a_word(self):
        for one, other in (('kiram', 'kira'), ('sozlesmesini', 'sozlesme'), ('renk', 'renkleri'), ('kapagi', 'kapaktan')):
            self.assertGreaterEqual(relevance.alike(one, other), .5, (one, other))
        for one, other in (('2025', '2026'), ('kart', 'karar'), ('at', 'ata'), ('tasarim', 'tasit')):
            self.assertEqual(relevance.alike(one, other), 0, (one, other))


class HookTests(unittest.TestCase):
    def run_hook(self, event, port, agent='claude'):
        done = subprocess.run([sys.executable, '-I', str(HOOK), agent], input=event if isinstance(event, bytes) else json.dumps(event, ensure_ascii=False).encode('utf-8'), capture_output=True, timeout=30,
                              env={**os.environ, 'RECOLLIE_PORT': str(port)})
        self.assertEqual((done.returncode, done.stderr), (0, b''))
        return json.loads(done.stdout) if done.stdout.strip() else None

    def service(self):
        """Stands in for Recollie: (its port, what it was asked)."""
        if not (HOOK.parents[1] / 'data' / 'api-token.txt').exists():
            self.skipTest('this copy has never run')
        seen = []

        class Service(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                body = json.dumps({'text': 'Çiçek' if 'ş' in seen[-1]['prompt'] else ''}).encode()
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass
        server = HTTPServer(('127.0.0.1', 0), Service)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_port, seen

    def test_it_hands_over_what_the_service_says_and_is_quiet_otherwise(self):
        port, seen = self.service()
        event = {'hook_event_name': 'UserPromptSubmit', 'prompt': 'iş', 'cwd': 'C:\\x', 'session_id': '1'}
        self.assertEqual(self.run_hook(event, port), {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': 'Çiçek'}})
        self.assertEqual((seen[0]['agent'], seen[0]['session'], seen[0]['cwd']), ('Claude Code', '1', 'C:\\x'))
        self.assertIsNone(self.run_hook({**event, 'prompt': 'x'}, port, 'codex'))
        self.assertIsNone(self.run_hook({**event, 'hook_event_name': 'Stop'}, port))
        self.assertEqual(len(seen), 2)

    def test_every_agent_is_answered_in_its_own_form(self):
        port, seen = self.service()
        for agent, event, name, form in (
                ('cursor', {'hook_event_name': 'beforeSubmitPrompt', 'prompt': 'iş', 'workspace_roots': ['C:\\x'], 'conversation_id': '1'}, 'Cursor', {'additional_context': 'Çiçek'}),
                ('copilot', {'hookEventName': 'userPromptSubmitted', 'prompt': 'iş', 'cwd': 'C:\\x', 'sessionId': '1'}, 'Copilot', {'additionalContext': 'Çiçek'}),
                ('antigravity', {'hookEventName': 'PreInvocation', 'lastUserInput': 'iş', 'workspacePaths': ['C:\\x'], 'conversationId': '1'}, 'Antigravity',
                 {'injectSteps': [{'systemMessage': {'systemMessage': 'Çiçek'}}]}),
                ('hermes', {'hook_event_name': 'pre_llm_call', 'session_id': '1', 'cwd': 'C:\\x', 'extra': {'user_message': 'iş'}}, 'Hermes', {'context': 'Çiçek'})):
            self.assertEqual(self.run_hook(event, port, agent), form, agent)
            self.assertEqual({key: seen[-1][key] for key in ('event', 'agent', 'session', 'cwd')}, {'event': 'UserPromptSubmit', 'agent': name, 'session': '1', 'cwd': 'C:\\x'})
        self.run_hook({'hook_event_name': 'pre_llm_call', 'session_id': '2', 'extra': {'user_message': 'iş', 'is_first_turn': True}}, port, 'hermes')
        self.assertEqual([one['event'] for one in seen[-2:]], ['SessionStart', 'UserPromptSubmit'])

    def test_the_plugin_for_opencode(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node is not installed')
        port, seen = self.service()
        with tempfile.TemporaryDirectory() as folder:
            plugin, play = Path(folder) / 'recollie.mjs', Path(folder) / 'play.mjs'
            plugin.write_text((HOOK.parent / 'opencode_plugin.js').read_text(encoding='utf-8').replace("'@PAGE@'", json.dumps(f'http://127.0.0.1:{port}'))
                              .replace("'@TOKEN@'", json.dumps(str(HOOK.parents[1] / 'data' / 'api-token.txt'))), encoding='utf-8')
            play.write_text('''import { Recollie } from './recollie.mjs';
const hooks = await Recollie({ directory: 'C:/x' }), made = [];
for (const text of ['iş', 'x', 'iş']) {
  const parts = [{ id: 'prt_1', sessionID: 's', messageID: 'm', type: 'text', text }, { type: 'text', text: 'a file', synthetic: true }];
  await hooks['chat.message']({ sessionID: 's' }, { message: {}, parts });
  made.push(parts.slice(2));
}
console.log(JSON.stringify(made));''', encoding='utf-8')
            done = subprocess.run([node, str(play)], capture_output=True, encoding='utf-8', timeout=60)
            self.assertEqual(done.stderr, '')
            part = {'id': 'prt_1r', 'sessionID': 's', 'messageID': 'm', 'type': 'text', 'text': 'Çiçek', 'synthetic': True}
            self.assertEqual(json.loads(done.stdout), [[part], [], [part]])
            self.assertEqual([(one['event'], one['prompt'], one['agent'], one['cwd']) for one in seen], [('SessionStart', '', 'OpenCode', 'C:/x')] + [('UserPromptSubmit', text, 'OpenCode', 'C:/x') for text in ('iş', 'x', 'iş')])
            plugin.write_text(plugin.read_text(encoding='utf-8').replace(f':{port}', ':9'), encoding='utf-8')
            done = subprocess.run([node, str(play)], capture_output=True, encoding='utf-8', timeout=60)
            self.assertEqual((done.stderr, json.loads(done.stdout)), ('', [[], [], []]))  # nobody there: the message goes its way

    def test_nothing_it_meets_stops_a_message(self):
        for event in (b'', b'no json', b'[]', {'hook_event_name': 'UserPromptSubmit', 'prompt': 'x'}):
            self.assertIsNone(self.run_hook(event, 9))


class HowOftenTests(Case):
    def setUp(self):
        super().setUp()
        for name, value in (('STORE', self.store), ('STATE', {**steward.STATE, 'last_run': None, 'next_run': None, 'projects_pending': 0})):
            kept = patch.object(steward, name, value)
            kept.start()
            self.addCleanup(kept.stop)
        with patch.object(threading, 'Thread'):  # the tables, without the worker
            steward.setup(self.store)
        ready = patch.object(steward.ai, 'available', return_value=True)
        ready.start()
        self.addCleanup(ready.stop)

    def test_the_choices(self):
        self.assertEqual({k: steward.settings()[k] for k in ('auto', 'hours', 'at')}, {'auto': True, 'hours': 3, 'at': None})
        last = datetime(2027, 3, 1, 10, 30, tzinfo=timezone.utc)
        for hours in steward.EVERY:
            steward.update({'hours': hours})
            self.assertEqual(steward.due(last), last + timedelta(hours=hours))
        steward.update({'hours': 24, 'at': 3})
        at = steward.due(last).astimezone(steward.TZ)
        self.assertEqual((at.hour, at.minute, (at.date() - last.astimezone(steward.TZ).date()).days), (3, 0, 1))
        steward.update({'hours': 6})
        self.assertEqual(steward.due(last), last + timedelta(hours=6))  # the hour of the day is for once a day and less often
        for wrong in ({'hours': 5}, {'hours': True}, {'hours': '3'}, {'at': 24}, {'at': 'x'}, {'at': True}):
            with self.assertRaises(steward.HTTPException, msg=wrong):
                steward.update(wrong)

    def test_when_it_works_next(self):
        ago = lambda **t: (datetime.now(timezone.utc) - timedelta(**t)).isoformat()
        self.assertLessEqual(steward.turn_of_work(), 0)  # never done
        steward.STATE['last_run'] = ago(hours=2)
        self.assertAlmostEqual(steward.turn_of_work(), 3600, delta=5)
        steward.STATE['projects_pending'] = 2
        self.assertLessEqual(steward.turn_of_work(), 0)
        steward.STATE['projects_pending'] = 0
        self.assertGreater(steward.turn_of_work(datetime.now(timezone.utc)), 3 * 3600 - 5)  # it failed just now
        steward.update({'auto': False})
        self.assertEqual((steward.turn_of_work(), steward.STATE['next_run']), (900, None))

    def test_the_reading_of_new_conversations_follows(self):
        from backend import project_reader as reader
        with patch.object(reader, 'STORE', self.store):
            tried = datetime.now(timezone.utc).isoformat()
            self.assertTrue(reader.turn_of_reading(tried))
            steward.update({'hours': 24})
            self.assertFalse(reader.turn_of_reading(tried))
            self.assertTrue(reader.turn_of_reading((datetime.now(timezone.utc) - timedelta(days=2)).isoformat()))


if __name__ == '__main__':
    unittest.main()
