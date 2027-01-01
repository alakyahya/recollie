"""The version, the way back to the one from before, and the offer of the small model. Nothing here reaches the internet or Ollama."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import options, program
from scripts import setup
from tests.test_meaning import Case

ROOT = Path(__file__).resolve().parents[1]


class VersionTests(Case):
    def setUp(self):
        super().setUp()
        kept = patch.object(program, 'STORE', self.store)
        kept.start()
        self.addCleanup(kept.stop)

    def hear(self, name):
        with patch.object(program.urllib.request, 'urlopen', return_value=io.BytesIO(json.dumps({'tag_name': name}).encode())) as asked:
            program.look()
        return asked.call_args[0][0]

    def test_a_newer_one_is_told(self):
        for name, newer in (('v99.0.0', '99.0.0'), ('v0.9.9', None), ('v' + program.VERSION, None)):
            self.hear(name)
            self.assertEqual(program.newer(), newer, name)
        self.assertGreater(program.parts('3.10.0'), program.parts('v3.9.1'))
        self.hear('v99.0.0')
        with patch.object(options, 'load', return_value={'updates': False}):
            self.assertIsNone(program.newer())
        self.assertRaises(ValueError, self.hear, 'nightly')
        self.assertEqual(program.newer(), '99.0.0')

    def test_nothing_of_the_person_goes_along(self):
        request = self.hear('v1.0.0')
        self.assertEqual((request.data, request.get_header('User-agent'), request.full_url), (None, 'Recollie', program.NEWEST))


class ModelTests(unittest.TestCase):
    def offer(self, given, quiet, has, chosen=None, program_there=True, says=True):
        saved, started = {}, []
        entry = {**setup.ai.PROVIDERS['ollama'], 'find': lambda: 'ollama' if program_there else None}
        with patch.dict(setup.ai.PROVIDERS, ollama=entry), patch.object(program, 'model', return_value=has), patch.object(options, 'load', return_value=chosen or {}), \
                patch.object(options, 'save', side_effect=lambda **more: saved.update(more)), patch.object(setup, 'yes', return_value=says), \
                patch.object(setup.subprocess, 'run', side_effect=lambda words, **_: started.append(words) or subprocess.CompletedProcess(words, 0)), patch('builtins.print'):
            setup.search_by_meaning(given, quiet)
        return saved, [words[1:] for words in started]

    def test_who_has_ollama_is_asked_once_and_nobody_else(self):
        fetched = [['pull', 'embeddinggemma']]
        self.assertEqual(self.offer(None, False, 'missing'), ({'meaning': True}, fetched))
        self.assertEqual(self.offer(None, False, 'missing', says=False), ({'meaning': False}, []))
        self.assertEqual(self.offer(None, False, 'missing', {'meaning': False}), ({}, []))  # no was the answer before
        self.assertEqual(self.offer(None, False, 'there'), ({}, []))
        self.assertEqual(self.offer(None, False, 'none', program_there=False), ({}, []))
        self.assertEqual(self.offer(None, True, 'missing'), ({}, []))  # nobody can be asked, so nothing is fetched
        self.assertEqual(self.offer('yes', True, 'missing'), ({'meaning': True}, fetched))
        self.assertEqual(self.offer('no', True, 'missing'), ({'meaning': False}, []))


class BackTests(unittest.TestCase):
    """In a small install made for the test, whose programs say nothing but their version."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='Recollie ığü ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / 'Recollie'
        self.fill(self.root, '3.2.0')
        (self.root / 'scripts' / 'only_new.py').write_text('')
        (self.root / 'data').mkdir()
        (self.root / 'data' / 'mine.txt').write_text('stays')

    def fill(self, place, version):
        for name in ('backend/server.py', 'scripts/launch.py', 'requirements.lock.txt'):
            (place / name).parent.mkdir(parents=True, exist_ok=True)
            (place / name).write_text('')
        (place / 'package.json').write_text(json.dumps({'version': version}))

    def go_back(self):
        ran = []
        import connect
        with patch.object(setup, 'ROOT', self.root), patch.object(program, 'ROOT', self.root), patch.object(setup, 'run', side_effect=lambda *words, **_: ran.append(words) or 0), \
                patch.object(setup.paths, 'HOME', self.root.parent / 'home'), patch.object(connect, 'installed', return_value=[]), patch('builtins.print'):
            self.assertEqual(setup.back(), 0)
        return ran

    def version(self):
        return json.loads((self.root / 'package.json').read_text())['version']

    def test_there_and_back(self):
        self.fill(self.root / 'backups' / 'program-20260101-000000', '3.0.0')
        self.fill(self.root / 'backups' / 'program-20260601-000000', '3.1.0')
        self.assertEqual(self.go_back(), [('launch.py', '--stop'), ('launch.py', '--no-browser')])
        self.assertEqual((self.version(), (self.root / 'scripts' / 'only_new.py').exists(), (self.root / 'data' / 'mine.txt').read_text()), ('3.1.0', False, 'stays'))
        self.go_back()
        self.assertEqual((self.version(), (self.root / 'scripts' / 'only_new.py').exists()), ('3.2.0', True))

    def test_without_an_earlier_one_nothing_is_touched(self):
        with self.assertRaises(SystemExit):
            self.go_back()
        self.assertEqual(self.version(), '3.2.0')


class SafeHookTests(unittest.TestCase):
    def test_a_hook_that_is_left_over_refuses_no_message(self):
        import connect
        done = subprocess.run([sys.executable, '-I', '-c', connect.SAFE, str(ROOT / 'scripts' / 'gone.py'), 'claude'], input=b'{}', capture_output=True, timeout=30)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b'', b''))

    @unittest.skipUnless(os.name == 'nt', 'the line for cmd')
    def test_the_line_for_codex_runs_in_cmd_and_powershell(self):
        import connect
        from tests.test_recall import HOOK
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / 'hooks.json'
            connect.hooks(path, 'codex')
            line = json.loads(path.read_text(encoding='utf-8'))['hooks']['UserPromptSubmit'][0]['hooks'][0]['command']
        self.assertIn(str(HOOK), line)
        for shell in (['cmd', '/c'], ['powershell', '-NoProfile', '-Command']):
            ready = ' '.join([*shell, line]) if shell[0] == 'cmd' else [*shell, line]
            done = subprocess.run(ready, input=b'{"hook_event_name":"Other"}', capture_output=True, timeout=60)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b'', b''), shell)


if __name__ == '__main__':
    unittest.main()
