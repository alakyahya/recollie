"""Starts and stops the Recollie service.

    launch.py [--no-browser]   has the service running, and returns when it answers
    launch.py --stop           ends it; it stays ended until the next start

The service has no window that somebody could close, and it belongs neither to a console nor to the agent that started it. A guard next
to it starts it again when it dies, and writes into data/service.log when that was and how it ended. One thing ties the two together: it
exists as long as one of them lives, and once it is set both of them end. On Windows that is a named event. On macOS and Linux it is a lock
on data/guard.lock, which the service inherits from its guard; the file data/guard.stop asks them to end.
"""
import ctypes
import os
import re
import subprocess
import sys
import time
import traceback
from contextlib import suppress
from datetime import datetime, timedelta
from pathlib import Path

WINDOWS = os.name == 'nt'
if WINDOWS:
    import _winapi
    from ctypes import wintypes
else:
    import fcntl

if __name__ == '__main__':  # what hand_over() passed on; the port below may be among it
    os.environ.update(argument.split('=', 1) for argument in sys.argv if argument.startswith(('RECOLLIE_', 'GABIOS_')))
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
PORT = int(os.environ.get('RECOLLIE_PORT') or os.environ.get('GABIOS_PORT') or next(iter(re.findall(r'"port":\s*(\d+)', (DATA / 'paths.json').read_text(encoding='utf-8') if (DATA / 'paths.json').is_file() else '')), 8790))
PAGE = f'http://127.0.0.1:{PORT}'
# Another copy of Recollie in another folder has its own. The name is from before version 3: whoever updates can still stop what is running.
EVENT = 'Global\\GabiOS ' + str(ROOT).lower().replace('\\', '/')
PAUSES = (2, 5, 15, 30, 60)  # seconds before each new start; a service that dies once more after the last one is left alone
STEADY = 600  # a service that lived this long begins with the first pause again
PATIENCE = 20  # seconds the service has for ending when it is asked to
AGAIN = 75  # how the service ends when it is to be started again at once
READY = 120  # seconds a start may take

if WINDOWS:
    _api = ctypes.WinDLL('kernel32', use_last_error=True)
    _api.CreateEventW.restype = _api.OpenEventW.restype = wintypes.HANDLE
    _api.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    _api.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    _api.SetEvent.argtypes = [wintypes.HANDLE]
    _api.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, wintypes.LPBOOL]
LOCK, STOP = DATA / 'guard.lock', DATA / 'guard.stop'


def answers():
    import socket  # the guard never asks, and stays small without these
    import urllib.request
    try:
        socket.create_connection(('127.0.0.1', PORT), 0.3).close()  # where nobody listens, Windows would go on trying for two seconds
        with urllib.request.urlopen(PAGE + '/api/health', timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def locked(file):
    try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def event():
    """The event for a guard or a service, and whether it was there before."""
    if not WINDOWS:
        inherited = os.environ.pop('RECOLLIE_LOCK', None)
        if inherited:  # the service of a guard: the lock is theirs together
            return os.fdopen(int(inherited), 'a'), True
        file = open(LOCK, 'a')
        for _ in range(10):  # somebody who only looks (ending) has it for an instant
            if locked(file):
                STOP.unlink(missing_ok=True)
                return file, False
            time.sleep(0.1)
        return file, True
    handle = _api.CreateEventW(None, True, False, EVENT)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    return handle, ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def say(text, **values):
    """In the language of the person; in English when the program itself is what is broken."""
    try:
        sys.path.insert(0, str(ROOT))
        from backend.lang import say as said
        return said(text, **values)
    except Exception:
        return text.format(**values)
    finally:
        sys.path.remove(str(ROOT))


def asked_to_end(asked, seconds=0):
    """Waits so long for the wish that guard and service end; whether it came."""
    if WINDOWS:
        return _winapi.WaitForSingleObject(asked, round(seconds * 1000)) == 0
    until = time.monotonic() + seconds
    while not STOP.exists():
        if time.monotonic() >= until:
            return False
        time.sleep(0.3)
    return True


def let_go(asked):
    _winapi.CloseHandle(asked) if WINDOWS else asked.close()


def ending():
    """Whether guard and service were asked to end; None when neither of them lives."""
    if not WINDOWS:
        with open(LOCK, 'a') as file:
            return None if locked(file) else STOP.exists()
    handle = _api.OpenEventW(0x100000, False, EVENT)  # SYNCHRONIZE
    if not handle:
        return None
    try:
        return asked_to_end(handle)
    finally:
        _winapi.CloseHandle(handle)


def note(level, text):
    """A line in the service's own log. The file is open only for the moment: the service renames it when it is full."""
    try:
        with open(DATA / 'service.log', 'a', encoding='utf-8') as log:
            log.write(f"{datetime.now().isoformat(' ', 'milliseconds').replace('.', ',')} {level} {text}\n")
    except OSError:
        pass  # a full disk must not end the guard


def start(mode, **options):
    """This script once more, without a window. It runs in the base interpreter; the pythonw.exe of a virtual environment is only a second
    process in front of that one, and takes it along when it ends."""
    if not WINDOWS:  # a session of its own: closing the terminal does not reach it
        return subprocess.Popen([sys.executable, str(ROOT / 'scripts' / 'launch.py'), mode], cwd=ROOT, stdin=subprocess.DEVNULL, start_new_session=True, **options)
    return subprocess.Popen([str(Path(sys._base_executable).with_name('pythonw.exe')), str(ROOT / 'scripts' / 'launch.py'), mode], cwd=ROOT,
                            env={**os.environ, '__PYVENV_LAUNCHER__': str(Path(sys.executable).with_name('python.exe'))}, stdin=subprocess.DEVNULL, **options)


def launch():
    """What start.bat and the shortcut in the Startup folder do."""
    until = time.monotonic() + READY
    while ending() and time.monotonic() < until:  # an end that is under way comes first
        time.sleep(0.3)
    if not answers():
        print(say('Recollie is starting. The service works in the background and does not stop when this window closes.'), flush=True)
        if ending() is None:
            quiet = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
            try:
                start('--guard', **({'creationflags': subprocess.CREATE_BREAKAWAY_FROM_JOB} if WINDOWS else {}), **quiet)
            except PermissionError:  # the job of whoever runs this lets nobody go; the guard finds its own way out
                start('--guard', **quiet)
        while not answers():
            if time.monotonic() > until:
                print(say('Recollie did not open within {seconds} seconds. If something is wrong, the reason is at the end of this file: {file}\nThe first start of a new version can take longer while data is moved; then waiting is enough.', seconds=READY, file=DATA / 'service.log'))
                return 1
            time.sleep(0.3)
    if '--no-browser' not in sys.argv:
        import webbrowser
        webbrowser.open(PAGE)
    print(say('Recollie is running: {page}\nRun {stop} to stop it.', page=PAGE, stop='stop.bat' if WINDOWS else './stop.sh'))
    return 0


def stop():
    """What stop.bat does."""
    handle = _api.OpenEventW(2, False, EVENT) if WINDOWS else ending() is not None  # 2: EVENT_MODIFY_STATE
    if handle:
        print(say('Stopping Recollie...'), flush=True)
        if WINDOWS:
            _api.SetEvent(handle)
            _winapi.CloseHandle(handle)
        else:
            STOP.touch()
        until = time.monotonic() + 2 * PATIENCE
        while ending() is not None:
            if time.monotonic() > until:
                print(say('Recollie did not stop within {seconds} seconds.', seconds=2 * PATIENCE))
                return 1
            time.sleep(0.2)
    elif answers():
        print(say('Recollie is running but cannot be stopped from here. If an earlier version opened it, close its own window;\nif it was opened as administrator, run stop.bat as administrator, too.'))
        return 1
    print(say('Recollie is closed. Run {start} to open it again.', start='start.bat' if WINDOWS else './start.sh'))
    return 0


def hand_over():
    """Has Explorer run the command of the startup shortcut. What the desktop starts belongs to nobody else, and has the environment of the
    person instead of that of an agent. Only the folders that were set for Recollie go along."""
    import pythoncom
    from win32com.client import VARIANT, dynamic
    windows = dynamic.Dispatch('Shell.Application').Windows()
    desktop = windows.FindWindowSW(0, 0, 8, VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0), 1)  # 8: the desktop, 1: as an object
    own = [f'{name}={value}' for name, value in {**os.environ, 'RECOLLIE_HANDED_OVER': '1'}.items() if name.startswith(('RECOLLIE_', 'GABIOS_'))]
    desktop.Document.Application.ShellExecute(str(Path(sys.executable).with_name('pythonw.exe')),
                                              subprocess.list2cmdline([str(ROOT / 'scripts' / 'launch.py'), '--no-browser', *own]), str(ROOT), 'open', 0)


def guard():
    """Starts the service and stays with it. An app like Claude keeps whatever its agents start in a job that ends with the app; a guard
    that finds itself in one has Explorer start another in its place."""
    held = False
    if WINDOWS:
        held = wintypes.BOOL()
        _api.IsProcessInJob(-1, None, ctypes.byref(held))
    if held and 'RECOLLIE_HANDED_OVER' not in os.environ:
        try:
            return hand_over()
        except Exception as error:  # nobody is there to ask; held is still better than not running
            note('WARNING', f'Recollie could not leave the program that started it, and will end with it: {error}')
    asked, taken = event()
    try:
        left_alone = not taken and watch(asked)  # another guard may have been faster
    finally:
        let_go(asked)  # start.bat can start another guard while the message below is still open
    if left_alone:
        tell(say('The memory service of Recollie stopped again and again and could not be started. Agents cannot reach the memory now.\n\nThe reason is at the end of this file:\n{file}\n\nRun {start} to try again.', file=DATA / 'service.log', start='start.bat' if WINDOWS else './start.sh'))


def wished(asked, service):
    """Waits until the end is asked for (True) or the service ends by itself (False)."""
    if WINDOWS:
        return _winapi.WaitForMultipleObjects([asked, int(service._handle)], False, _winapi.INFINITE) == 0
    while service.poll() is None:
        if asked_to_end(asked, 1):
            return True
    return False


def watch(asked):
    """Starts the service again and again until it is asked to end. True when it died too often in a row and is left alone."""
    died = 0
    while True:
        born, said = time.monotonic(), ''
        try:
            with open(DATA / 'native-fault.log', 'a+b') as words:  # what the service cannot write into its log itself
                before = words.tell()
                more = {} if WINDOWS else {'pass_fds': (asked.fileno(),), 'env': {**os.environ, 'RECOLLIE_LOCK': str(asked.fileno())}}
                service = start('--serve', stdout=words, stderr=words, **more)
                if wished(asked, service):
                    try:
                        service.wait(PATIENCE)
                    except subprocess.TimeoutExpired:
                        service.kill()
                    break
                words.seek(before)
                said = words.read().decode('utf-8', 'replace').strip()[-4000:]
            lived, code = time.monotonic() - born, service.wait()
            if code == AGAIN:  # the person chose something that it reads only when it starts
                note('INFO', 'Recollie starts again with other settings')
                continue
            how = f'ended unexpectedly after {timedelta(seconds=round(lived))} with exit code {code}' + (f' (0x{code:08X})' if WINDOWS else '')
        except OSError as error:  # there may be no memory left for another process
            lived, how = 0, f'could not be started: {error}'
        died = 1 if lived > STEADY else died + 1
        again = died <= len(PAUSES)
        note('ERROR', f'Recollie {how}; ' + (f'it starts again in {PAUSES[died - 1]} s' if again else f'that was {died} times in a row, it is left alone')
             + (said and '\n' + said))
        if not again:
            return True
        if asked_to_end(asked, PAUSES[died - 1]):
            break
    note('INFO', 'Recollie stopped, as it was asked to')


def tell(text):
    if WINDOWS:
        ctypes.windll.user32.MessageBoxW(None, text, 'Recollie', 0x30)  # with a warning sign
        return
    for command in (['osascript', '-e', 'on run words', '-e', 'display dialog (item 1 of words) with title "Recollie" buttons {"OK"} with icon caution', '-e', 'end run', text],
                    ['notify-send', '-u', 'critical', 'Recollie', text]):
        with suppress(OSError):  # each system has only one of them
            subprocess.run(command, capture_output=True, timeout=600)
            return


def serve():
    """The service itself."""
    import asyncio
    import faulthandler
    import uvicorn
    sys.stderr.reconfigure(encoding='utf-8')
    faulthandler.enable()
    sys.path.insert(0, str(ROOT))
    asked, _ = event()
    if WINDOWS:  # the IOCP accept loop can stop after WinError 64; the selector loop does not
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    from backend import options
    options.live = True
    restart = options.restart

    class Server(uvicorn.Server):
        async def main_loop(self):
            while not restart.is_set() and not asked_to_end(asked) and not await self.on_tick(0):
                await asyncio.sleep(1)  # by itself it asks ten times a second whether it should stop

        async def shutdown(self, sockets=None):
            # Answers that are under way get their time. An open page listens for ever, and is hung up on.
            asyncio.get_running_loop().call_later(2, lambda: [c.transport.close() for c in list(self.server_state.connections)])
            await super().shutdown(sockets)

    Server(uvicorn.Config('backend.server:app', host='127.0.0.1', port=PORT, log_config=None, access_log=False, loop='none')).run()
    return AGAIN if restart.is_set() else 0


if __name__ == '__main__':
    if sys.stdout is not None:  # pythonw.exe has none, and print() then says nothing
        sys.stdout.reconfigure(encoding='utf-8')
    DATA.mkdir(exist_ok=True)
    act = next((act for name, act in (('--stop', stop), ('--guard', guard), ('--serve', serve)) if name in sys.argv), launch)
    if act is guard and WINDOWS:
        _api.SetErrorMode(3)  # a library that is missing for a moment ends the service at once, instead of behind a message that waits for a click
        _api.SetProcessShutdownParameters(0x3FF, 0)  # when Windows shuts down the guard goes first, and does not take the end of the service for a death
    try:
        sys.exit(act())
    except Exception:
        if act is not serve:  # what the service says last, the guard writes down
            note('ERROR', 'launch.py failed\n' + traceback.format_exc())
        raise
