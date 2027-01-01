"""The program itself: which version this is, whether there is a newer one, and the small model that finds records by their meaning.

Once a day the page of the releases is asked for its newest version. Nothing about the person or this computer goes with it, and
"updates": false in data/settings.json (Settings, This program) ends it. Nothing is ever downloaded or installed by itself.
"""
import json
import logging
import re
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Body, HTTPException

from . import meaning, options
from .lang import say
from .paths import PYTHON, ROOT, WINDOWS
from .readcache import fresh

router = APIRouter(prefix='/api/v3/program')
STORE = None
LOG = logging.getLogger('recollie')
RELEASES = 'https://github.com/alakyahya/recollie/releases'
NEWEST = 'https://api.github.com/repos/alakyahya/recollie/releases/latest'
DAY = timedelta(days=1)
GETTING = {'part': None, 'error': ''}  # how much of the model is here, from 0 to 1, while it is being fetched
VERSION = json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))['version']


def setup(store, stop):
    global STORE
    STORE = store
    threading.Thread(target=worker, args=(stop,), name='newest-version', daemon=True).start()


def parts(version):
    found = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)', str(version or ''))
    return tuple(map(int, found.groups())) if found else None


def asked():
    """What was heard last: {'at': ..., 'version': '3.2.0'}"""
    try:
        return json.loads(STORE.meta('newest_version') or '{}')
    except ValueError:
        return {}


def look():
    """Ask for the newest version. Without the internet it stays as it was, and the next hour is time enough."""
    request = urllib.request.Request(NEWEST, headers={'User-Agent': 'Recollie', 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(request, timeout=10) as answer:
        name = json.load(answer).get('tag_name')
    if not parts(name):
        raise ValueError(f'no version: {name!r}')
    STORE.meta('newest_version', json.dumps({'at': datetime.now(timezone.utc).isoformat(), 'version': name.lstrip('v')}))
    STORE.changed('settings')


def worker(stop):
    stop.wait(120)
    while not stop.is_set():
        try:
            last = asked().get('at')
            if options.load().get('updates') is not False and (not last or datetime.fromisoformat(last) + DAY < datetime.now(timezone.utc)):
                look()
        except Exception as error:  # noqa: BLE001 - no internet, or an answer nobody expected
            LOG.info('the newest version is not known: %s', error)
        stop.wait(3600)


def before():
    """The program from before the last update, as the installers put it away."""
    kept = [path for path in (ROOT / 'backups').glob('program-*') if (path / 'backend' / 'server.py').is_file()]
    return max(kept, key=lambda path: path.name, default=None)


def commands():
    """What the person types to update, and to go back to the version from before; None where it is not that simple."""
    python, script = str(PYTHON), str(ROOT / 'scripts' / 'setup.py')
    if (ROOT / '.git').exists():
        return None, None
    if WINDOWS:
        update, back = f'powershell -ExecutionPolicy Bypass -File "{ROOT / "install.ps1"}" -Dir "{ROOT}" -Yes', f'& "{python}" "{script}" --back'
    else:
        update, back = f'sh "{ROOT / "install.sh"}" --dir "{ROOT}" --yes', f'"{python}" "{script}" --back'
    return update, back if before() else None


def model():
    """'there', 'missing', 'away' (Ollama is not running) or 'none' (no Ollama on this computer)."""
    from .ai import OLLAMA, find_ollama
    try:
        with urllib.request.urlopen(OLLAMA + '/api/tags', timeout=1) as answer:
            names = [one.get('name', '') for one in json.load(answer).get('models') or []]
        return 'there' if any(name.split(':')[0] == meaning.MODEL for name in names) else 'missing'
    except (OSError, ValueError, AttributeError):
        return 'away' if find_ollama() else 'none'


def newer():
    """The newer version somebody should hear of, or None."""
    newest = STORE and asked().get('version')
    return newest if newest and options.load().get('updates') is not False and (parts(newest) or (0,)) > (parts(VERSION) or (0,)) else None


def state():
    newest, chosen = asked().get('version'), options.load()
    update, back = commands()
    return {'version': VERSION, 'newest': newest, 'newer': bool(newer()), 'updates': chosen.get('updates') is not False,
            'update': update, 'back': back, 'page': RELEASES + '/latest', 'meaning': chosen.get('meaning') is not False, 'model': model(), 'getting': GETTING['part'], 'error': GETTING['error']}


@router.get('')
def state_answer():
    return fresh(STORE, ('settings',), state)


@router.post('')
def change(data: dict = Body(...)):
    options.save(**{key: bool(data[key]) for key in ('updates', 'meaning') if key in data})
    STORE.changed('settings')
    return state()


@router.post('/model')
def get_model():
    """Fetches the model with Ollama; the page sees how far it is."""
    if GETTING['part'] is not None:
        return state()
    if model() == 'none':
        raise HTTPException(409, say('Ollama is not on this computer.'))
    GETTING.update(part=0, error='')
    threading.Thread(target=fetch, name='model', daemon=True).start()
    return state()


def fetch():
    from .ai import OLLAMA
    try:
        options.save(meaning=True)  # whoever fetches it wants it, so Ollama is started for it from now on
        if model() == 'away' and STORE.meaning:
            STORE.meaning.started = 0
            STORE.meaning.start_ollama()
            for _ in range(30):
                if model() != 'away':
                    break
                time.sleep(1)
        request = urllib.request.Request(OLLAMA + '/api/pull', json.dumps({'model': meaning.MODEL}).encode(), {'Content-Type': 'application/json'})
        told = 0
        with urllib.request.urlopen(request, timeout=120) as answer:
            for line in answer:
                step = json.loads(line)
                if step.get('error'):
                    raise OSError(step['error'])
                if step.get('total', 0) > 1e7:
                    GETTING['part'] = round(step.get('completed', 0) / step['total'], 2)
                if time.monotonic() - told > 1:
                    told = time.monotonic()
                    STORE.changed('settings')
        if STORE.meaning:
            STORE.meaning.away, STORE.meaning.quiet_until = True, 0  # it is looked for at once
        GETTING['error'] = ''
    except (OSError, ValueError) as error:
        GETTING['error'] = str(error)[:200]
    finally:
        GETTING['part'] = None
        STORE.changed('settings')
