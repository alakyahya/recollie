"""The installer's answers: read as they were given, and a second run changes only what was named."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import ai, options
from scripts import setup


class SetupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        for started in (patch.object(options, 'FILE', Path(folder.name) / 'settings.json'), patch.dict(options._kept, mark=None, value={})):
            started.start()
            self.addCleanup(started.stop)

    def test_workers(self):
        self.assertEqual(setup.workers('antigravity:some-model', True, True), {job: {'provider': 'antigravity', 'model': 'some-model'} for job in ai.JOBS})
        self.assertEqual(setup.workers('projects=claude, drawing=none', True, False), {'projects': {'provider': 'claude', 'model': ''}, 'drawing': {'provider': 'none', 'model': ''}})
        self.assertEqual({who['provider'] for who in setup.workers(None, True, True).values()}, {'none'})  # nobody without being asked
        self.assertIsNone(setup.workers(None, True, False))

    def test_a_second_run_keeps_the_answers(self):
        options.save(language='en', agents=['codex'])
        setup.language(None, True)
        self.assertEqual((options.load()['language'], setup.read_agents(None, True)), ('en', ['codex']))

    def test_agents_and_languages(self):
        self.assertEqual(setup.read_agents('claude,gemini', True), ['claude', 'antigravity'])
        self.assertEqual(setup.read_agents('none', True), [])
        self.assertIsNone(setup.read_agents('all', True))
        for wrong in (lambda: setup.read_agents('somebody', True), lambda: setup.language('xx', True)):
            with self.assertRaises(SystemExit):
                wrong()


if __name__ == '__main__':
    unittest.main()
