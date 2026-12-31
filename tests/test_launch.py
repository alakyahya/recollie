"""Starting and stopping: no window, nobody it belongs to, back again after a death, ended when that was asked.

The real scripts/launch.py is never loaded here: its folder and its port are those of the service that may be running on this computer.
Every test works with a copy in a folder of its own, on a free port."""
import contextlib
import ctypes
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import Mock, patch

if os.name != 'nt':
    raise unittest.SkipTest('test_posix.py is for macOS and Linux')

import win32api
import win32event
import win32job
import win32process

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
SERVICE = '''
import __main__, _winapi, ctypes, json, os, threading


def follow():
    """A test that is cut off leaves nothing behind."""
    try:
        _winapi.WaitForSingleObject(_winapi.OpenProcess(0x100000, False, int(os.environ['RECOLLIE_TEST'])), _winapi.INFINITE)
    finally:
        __main__.stop()


async def app(scope, receive, send):
    assert scope['type'] == 'http'
    me = {'pid': os.getpid(), 'console': ctypes.windll.kernel32.GetConsoleCP(), 'test': os.environ['RECOLLIE_TEST']}
    await send({'type': 'http.response.start', 'status': 200, 'headers': []})
    await send({'type': 'http.response.body', 'body': json.dumps(me).encode()})


threading.Thread(target=follow, daemon=True).start()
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


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='Recollie dene ığüşöç '))
        self.addCleanup(until, lambda: shutil.rmtree(self.root, ignore_errors=True) or not self.root.exists())
        for folder in ('scripts', 'backend', 'data'):
            (self.root / folder).mkdir()
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0))
            port = str(free.getsockname()[1])
        for name in ('launch.py', 'compact_storage.py'):
            text = (SCRIPTS / name).read_text(encoding='utf-8').replace('8790', port)
            text = text.replace('ctypes.windll.user32.MessageBoxW', 'print')  # a test that fails puts no message on the desktop
            (self.root / 'scripts' / name).write_text(text, encoding='utf-8')
        (self.root / 'backend' / 'server.py').write_text(SERVICE, encoding='utf-8')
        for name in ('paths.py', 'options.py', 'lang.py'):  # the language of the messages, and the wish for a new start
            shutil.copy(SCRIPTS.parent / 'backend' / name, self.root / 'backend' / name)
        self.script = str(self.root / 'scripts' / 'launch.py')
        spec = importlib.util.spec_from_file_location('launch_copy', self.script)
        self.launch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.launch)
        self.assertEqual((self.launch.ROOT, self.launch.PORT), (self.root.resolve(), int(port)))

    def log(self):
        return (self.root / 'data' / 'service.log').read_text(encoding='utf-8')

    def run_script(self, name, *arguments):
        """How it ended, and what it said."""
        done = subprocess.run([sys.executable, str(self.root / 'scripts' / name), *arguments], capture_output=True, encoding='utf-8',
                              stdin=subprocess.DEVNULL, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}, creationflags=subprocess.CREATE_NO_WINDOW)
        return done.returncode, done.stdout + done.stderr

    def say(self, act):
        """The same for a function of the copy."""
        with contextlib.redirect_stdout(io.StringIO()) as said:
            return act(), said.getvalue()

    def guard(self, service, **settings):
        """Runs a guard to its end, over a service that is only these lines. How often that was started, and which messages came up."""
        started, told = [], []

        def start(mode, **options):
            self.assertLess(len(started), 9)  # it has to give up some time
            started.append(subprocess.Popen([sys._base_executable, '-I', '-S', '-c', service], creationflags=subprocess.CREATE_NO_WINDOW, **options))
            return started[-1]
        with patch.multiple(self.launch, tell=lambda text: told.append((text, self.launch.ending())), **{'start': start, **settings}), \
                patch.dict(os.environ, RECOLLIE_HANDED_OVER='1'):  # or Explorer would be asked for another one
            self.launch.guard()
        return started, told

    @unittest.skipUnless(ctypes.windll.user32.GetShellWindow(), 'needs a desktop')
    def test_it_belongs_to_nobody_and_comes_back_until_it_is_stopped(self):
        # An app keeps what its agents start in a job like this one: nothing gets out of it, and closing it ends everything inside.
        job = win32job.CreateJobObject(None, '')
        limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        limits['BasicLimitInformation']['LimitFlags'] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
        self.addCleanup(self.run_script, 'launch.py', '--stop')
        # This is also the command of the shortcut that version 2.0.0 put into the Startup folder.
        process, thread, *_ = win32process.CreateProcess(
            None, subprocess.list2cmdline([sys.executable, self.script, '--no-browser']), None, None, False,
            win32process.CREATE_SUSPENDED | win32process.CREATE_NO_WINDOW | win32process.CREATE_UNICODE_ENVIRONMENT,
            {**os.environ, 'RECOLLIE_TEST': str(os.getpid())}, None, win32process.STARTUPINFO())
        win32job.AssignProcessToJobObject(job, process)
        win32process.ResumeThread(thread)
        win32event.WaitForSingleObject(process, 90_000)
        self.assertEqual(win32process.GetExitCodeProcess(process), 0)  # it returns once the service answers
        win32job.TerminateJobObject(job, 1)
        until(lambda: not win32job.QueryInformationJobObject(job, win32job.JobObjectBasicAccountingInformation)['ActiveProcesses'])

        def health():
            with contextlib.suppress(OSError), urllib.request.urlopen(self.launch.PAGE + '/api/health', timeout=2) as answer:
                return json.load(answer)
        first = until(health)
        self.assertEqual((first['console'], first['test']), (0, str(os.getpid())))  # no console, so no window either; the RECOLLIE_ variables came along
        self.assertEqual(self.run_script('launch.py', '--no-browser')[0], 0)
        self.assertEqual(until(health), first)  # it was running already

        os.kill(first['pid'], signal.SIGTERM)
        self.assertIn('stop.bat', self.run_script('compact_storage.py')[1])  # it must not touch the data while the service is about to return
        again = until(health)
        self.assertNotEqual(again['pid'], first['pid'])
        self.assertRegex(self.log(), r'^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d,\d{3} ERROR Recollie ended unexpectedly after 0:\d\d:\d\d with exit code 15 \(0x0000000F\); '
                                     r'it starts again in 2 s\n')

        self.assertEqual(self.run_script('launch.py', '--stop')[0], 0)
        self.assertIsNone(self.launch.ending())  # neither service nor guard lives, so nothing can bring it back
        self.assertIsNone(health())
        self.assertTrue(self.log().endswith('INFO Recollie stopped, as it was asked to\n'))

    def test_a_service_that_keeps_dying_is_left_alone(self):
        started, told = self.guard('import sys; sys.exit("Bağlantı noktası dolu")', PAUSES=(0, 0.01))
        self.assertEqual(len(started), 3)
        self.assertEqual(re.findall(r' ERROR Recollie ended unexpectedly after 0:00:\d\d with (.+)', self.log()), [
            'exit code 1 (0x00000001); it starts again in 0 s',
            'exit code 1 (0x00000001); it starts again in 0.01 s',
            'exit code 1 (0x00000001); that was 3 times in a row, it is left alone'])
        self.assertEqual(self.log().count('dolu'), 3)  # what it said last stands below each
        (text, ending), = told  # one message, and start.bat works while it is open
        self.assertIsNone(ending)
        self.assertIn(str(self.root.resolve() / 'data' / 'service.log'), text)

    def test_a_start_that_fails_counts_as_a_death(self):
        started, told = self.guard('', PAUSES=(0,), start=Mock(side_effect=[OSError(22, 'no memory left')] * 2))
        self.assertEqual(len(told), 1)
        self.assertIn('ERROR Recollie could not be started: [Errno 22] no memory left; it starts again in 0 s\n', self.log())

    def test_a_long_life_begins_with_the_first_pause_again(self):
        lives = self.root / 'lives'
        # The fifth life sees that it was enough, and asks for the end the way stop.bat does.
        service = f'''
import ctypes, time
with open({str(lives)!r}, "a+") as lives:
    lives.write("I"); lives.seek(0); enough = len(lives.read()) == 5
if enough:
    open_event = ctypes.WinDLL("kernel32").OpenEventW; open_event.restype = ctypes.c_void_p
    ctypes.WinDLL("kernel32").SetEvent(ctypes.c_void_p(open_event(2, False, {self.launch.EVENT!r}))); time.sleep(60)
'''
        started, told = self.guard(service, PAUSES=(0.01, 60), STEADY=-1, PATIENCE=0.1)
        self.assertEqual((len(started), told), (5, []))
        self.assertEqual(self.log().count('it starts again in 0.01 s'), 4)
        self.assertEqual(started[-1].wait(5), 1)  # it went on sleeping, and did not end within its time

    def test_a_stop_ends_the_pause_too(self):
        said = []
        stopping = threading.Thread(target=lambda: (until(lambda: 'starts again' in self.log()), said.append(self.say(self.launch.stop))))
        (self.root / 'data' / 'service.log').touch()
        stopping.start()
        began = time.monotonic()
        started, told = self.guard('', PAUSES=(60,))
        stopping.join()
        self.assertLess(time.monotonic() - began, 30)
        self.assertEqual((len(started), told, said[0][0]), (1, [], 0))
        self.assertTrue(self.log().endswith('INFO Recollie stopped, as it was asked to\n'))

    def test_one_guard_is_enough(self):
        handle, there = self.launch.event()
        self.addCleanup(win32api.CloseHandle, handle)
        self.assertEqual((there, self.launch.ending()), (False, False))
        self.assertEqual(self.guard(''), ([], []))

    def test_start_and_stop_say_where_things_stand(self):
        self.assertEqual(self.say(self.launch.stop), (0, 'Recollie kapalı. Yeniden açmak için start.bat dosyasını çalıştır.\n'))
        with patch.object(self.launch, 'answers', lambda: True), patch.object(self.launch, 'start') as start, patch('webbrowser.open') as browser:
            code, text = self.say(self.launch.stop)  # a service of version 2.0.0 knows no other way than its window
            self.assertEqual(code, 1)
            self.assertIn('penceresini kapat', text)
            code, text = self.say(self.launch.launch)
            self.assertEqual(code, 0)
            self.assertIn('stop.bat', text)
        start.assert_not_called()
        browser.assert_called_once_with(self.launch.PAGE)


if __name__ == '__main__':
    unittest.main()
