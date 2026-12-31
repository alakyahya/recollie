"""What works in another way on macOS and Linux: starting, coming back and stopping, and the listing of folders. test_launch.py is for Windows."""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from contextlib import suppress
from pathlib import Path

if os.name == 'nt':
    raise unittest.SkipTest('for macOS and Linux')

ROOT = Path(__file__).resolve().parents[1]
SERVICE = '''
import json, os


async def app(scope, receive, send):
    assert scope['type'] == 'http'
    await send({'type': 'http.response.start', 'status': 200, 'headers': []})
    await send({'type': 'http.response.body', 'body': json.dumps({'pid': os.getpid(), 'session': os.getsid(0)}).encode()})
'''


def until(what, seconds=60):
    """What it gives, as soon as it gives something."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = what()
        if found:
            return found
        time.sleep(0.05)
    raise AssertionError(f'nothing in {seconds} seconds')


class PosixTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='Recollie dene ığüşöç ')).resolve()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def test_it_comes_back_until_it_is_stopped(self):
        for folder in ('scripts', 'backend', 'data'):
            (self.root / folder).mkdir()
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0))
            port = str(free.getsockname()[1])
        (self.root / 'scripts' / 'launch.py').write_text((ROOT / 'scripts' / 'launch.py').read_text(encoding='utf-8').replace('8790', port), encoding='utf-8')
        (self.root / 'backend' / 'server.py').write_text(SERVICE, encoding='utf-8')
        for name in ('paths.py', 'options.py', 'lang.py'):
            shutil.copy(ROOT / 'backend' / name, self.root / 'backend' / name)

        def run(*arguments):
            done = subprocess.run([sys.executable, str(self.root / 'scripts' / 'launch.py'), *arguments], capture_output=True, encoding='utf-8', stdin=subprocess.DEVNULL, timeout=150)
            return done.returncode, done.stdout + done.stderr

        def health():
            with suppress(OSError), urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=2) as answer:
                return json.load(answer)
        self.addCleanup(run, '--stop')
        code, said = run('--no-browser')
        self.assertEqual(code, 0, said)
        first = until(health)
        self.assertNotEqual(first['session'], os.getsid(0))  # closing the terminal does not reach it
        self.assertEqual(run('--no-browser')[0], 0)
        self.assertEqual(until(health), first)  # it was running already

        os.kill(first['pid'], signal.SIGKILL)
        again = until(health)
        self.assertNotEqual(again['pid'], first['pid'])
        log = self.root / 'data' / 'service.log'
        self.assertIn('it starts again in 2 s', log.read_text(encoding='utf-8'))

        code, said = run('--stop')
        self.assertEqual(code, 0, said)
        self.assertIsNone(health())
        self.assertTrue(log.read_text(encoding='utf-8').endswith('INFO Recollie stopped, as it was asked to\n'))
        self.assertEqual(run('--stop')[0], 0)  # nothing runs any more, and that is fine

    def test_a_folder_is_listed_with_its_links(self):
        from backend.file_catalog import listing
        (self.root / 'folder').mkdir()
        (self.root / 'note.md').write_text('four', encoding='utf-8')
        (self.root / 'to-folder').symlink_to(self.root / 'folder')
        (self.root / 'to-note.md').symlink_to(self.root / 'note.md')
        (self.root / 'to-nothing.md').symlink_to(self.root / 'missing.md')
        os.mkfifo(self.root / 'pipe.md')  # whoever opens it waits for ever
        files, folders = listing(str(self.root))
        self.assertEqual(sorted(folders), [('folder', False), ('to-folder', True)])
        self.assertEqual({(name, link) for name, _, _, link in files}, {('note.md', False), ('to-note.md', True), ('to-nothing.md', True)})
        self.assertEqual({size for name, size, _, _ in files if name != 'to-nothing.md'}, {4})


if __name__ == '__main__':
    unittest.main()
