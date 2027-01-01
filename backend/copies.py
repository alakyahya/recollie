"""A copy of the memory every day, by itself. The last few are kept, each of them a whole database that was looked at before it counts.

They lie in data/automatic-backups, or in the folder the person named: only another disk helps when this one breaks. They are not locked with
a password, like the memory itself; the file for another computer is (yours.py). Going back puts the present memory aside first.
"""
import logging
import os
import re
import shutil
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Body, HTTPException

from . import options, told
from .core import TZ, now
from .lang import say
from .readcache import fresh
from .yours import DATABASE, PICTURES

router = APIRouter(prefix='/api/v3/copies')
STORE = None
LOG = logging.getLogger('recollie')
NAME = re.compile(r'recollie-(\d{4}-\d{2}-\d{2})\.sqlite')
KEEPS = (3, 5, 7, 14, 30)
USUAL = 5
STATE = {'running': False, 'error': ''}
_one = threading.Lock()


def setup(store):
    global STORE
    STORE = store


def start(stop):
    threading.Thread(target=worker, args=(stop,), name='daily-copy', daemon=True).start()


def settings():
    chosen = options.load().get('copies')
    chosen = chosen if isinstance(chosen, dict) else {}
    return {'on': chosen.get('on') is not False, 'keep': chosen['keep'] if chosen.get('keep') in KEEPS else USUAL, 'folder': str(chosen.get('folder') or '')}


def place():
    return Path(settings()['folder'] or Path(STORE.base) / 'automatic-backups')


def kept():
    """The copies there are, the newest first. Nothing else in the folder is ever touched."""
    try:
        return sorted((path for path in place().iterdir() if NAME.fullmatch(path.name) and path.is_file()), key=lambda path: path.name, reverse=True)
    except OSError:
        return []


def due():
    made = kept()
    return settings()['on'] and (not made or NAME.fullmatch(made[0].name)[1] < datetime.now(TZ).date().isoformat())


def sound(path):
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        tables = {row[0] for row in db.execute("select name from sqlite_master where type='table'")}
        return {'notes', 'conversations', 'meta'} <= tables and db.execute('pragma quick_check').fetchone()[0] == 'ok'


def make():
    """Today's copy; one from earlier today is replaced. The older ones go only after the new one is there and whole."""
    with _one:
        folder, source = place(), Path(STORE.base) / DATABASE
        folder.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(folder).free < 3 * source.stat().st_size + 200_000_000:
            raise OSError(say('There is not enough room on the disk for a copy.'))
        part, target = folder / 'recollie-copy.part', folder / f'recollie-{datetime.now(TZ).date().isoformat()}.sqlite'
        part.unlink(missing_ok=True)
        try:
            with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True, timeout=30)) as db:
                db.execute('vacuum into ?', (str(part),))
            if not sound(part):
                raise OSError(say('The copy was not whole and was thrown away.'))
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
        for name in PICTURES:  # they never change under the same name, so each is copied once
            for picture in (Path(STORE.base) / name).glob('*.*'):
                if not (folder / name / picture.name).exists():
                    (folder / name).mkdir(exist_ok=True)
                    shutil.copy2(picture, folder / name / picture.name)
        for old in kept()[settings()['keep']:]:
            old.unlink(missing_ok=True)
        return target


def attempt():
    """Whether it worked; what went wrong can be read in the settings."""
    STATE['running'] = True
    STORE.changed('settings')
    try:
        make()
        STATE['error'] = ''
    except (OSError, sqlite3.Error) as error:
        LOG.warning('no copy was made: %s', error)
        STATE['error'] = str(error)[:300]
    finally:
        STATE['running'] = False
        STORE.changed('settings')
    return not STATE['error']


def worker(stop):
    """Also looks whether what the agents were told left a trace: both are small and need nobody."""
    stop.wait(240)
    rest = datetime.min.replace(tzinfo=timezone.utc)
    while not stop.is_set():
        try:
            if due() and datetime.now(timezone.utc) >= rest and not attempt():
                rest = datetime.now(timezone.utc) + timedelta(hours=1)
            told.look()
        except Exception:  # noqa: BLE001 - tomorrow is another day
            LOG.exception('the daily work failed')
        stop.wait(600)


def state():
    made = [{'name': path.name, 'day': NAME.fullmatch(path.name)[1], 'at': datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(), 'size': path.stat().st_size} for path in kept()]
    return {**settings(), 'place': str(place()), 'keeps': KEEPS, 'made': made, **STATE}


@router.get('')
def state_answer():
    return fresh(STORE, ('settings',), state)


@router.post('')
def change(data: dict = Body(...)):
    chosen = settings()
    if 'on' in data:
        chosen['on'] = bool(data['on'])
    if 'keep' in data:
        if data['keep'] not in KEEPS or isinstance(data['keep'], bool):
            raise HTTPException(422, say('This choice is not known.'))
        chosen['keep'] = data['keep']
    if 'folder' in data:
        folder = str(data['folder'] or '').strip().strip('"')
        if folder and not (os.path.isabs(folder) and os.path.isdir(folder)):
            raise HTTPException(422, say('The folder was not found.'))
        chosen['folder'] = os.path.normpath(folder) if folder else ''
    options.save(copies=chosen)
    STORE.changed('settings')
    return state()


@router.post('/make')
def make_now():
    if STATE['running']:
        raise HTTPException(409, say('A copy is being made already.'))
    if not attempt():
        raise HTTPException(409, STATE['error'])
    return state()


@router.post('/back')
def go_back(data: dict = Body(...)):
    """The memory of that day takes the place of the present one at the next start, which follows at once. The present one is put aside."""
    source = next((path for path in kept() if path.name == data.get('name')), None)
    if not source:
        raise HTTPException(404, say('This copy is not there any more.'))
    into = Path(STORE.base) / 'restore'
    shutil.rmtree(into, ignore_errors=True)
    into.mkdir()
    shutil.copy2(source, into / 'part')
    try:
        whole = sound(into / 'part')
    except sqlite3.Error:
        whole = False
    if not whole:
        shutil.rmtree(into, ignore_errors=True)
        raise HTTPException(422, say('This file is no backup of Recollie, or it is damaged. Nothing was changed.'))
    for name in PICTURES:
        if (source.parent / name).is_dir():
            shutil.copytree(source.parent / name, into / name)
    os.replace(into / 'part', into / DATABASE)
    STORE.event('memory_taken_back', {'copy': source.name, 'at': now()})
    threading.Timer(1, options.restart.set).start()
    return {'day': NAME.fullmatch(source.name)[1], 'restarting': True}


def renew():
    """After something was taken out for good: a new copy without it, and the ones from before go."""
    target = make()
    for path in kept():
        if path != target:
            path.unlink(missing_ok=True)
    STORE.changed('settings')
