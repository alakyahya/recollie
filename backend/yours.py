"""What the person does with their memory as a whole: see which agent has read what, go on with a project in an agent, keep something out
of the memory or take it out again, and carry everything to another computer."""
import json
import os
import re
import secrets
import shutil
import sqlite3
import tempfile
import threading
import unicodedata
import zipfile
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from . import ai, links, options, standing
from .agent_protocol_v2 import canonical_agent
from .core import MARK, now, source_time
from .lang import say
from .paths import HOME, WINDOWS
from .readcache import answer, fresh

router = APIRouter(prefix='/api/v3')
STORE = None
PICTURES = ('day-covers', 'project-covers')
DATABASE = 'gabios.sqlite'
LEFT = ('told', 'task_offers')  # the second one is of version 3.3; since then tasks are kept by board.py
KNOWN = {name for name, _ in options.AGENTS.values()}
# How each agent is opened with a first message, in a window of its own.
OPENS = {'claude': lambda program, folder, text: [program, text], 'codex': lambda program, folder, text: [program, '-C', folder, text],
         'antigravity': lambda program, folder, text: [program, '-i', text]}


def setup(store):
    global STORE
    STORE = store


# ---- who has read what --------------------------------------------------------------
@router.get('/readers')
def readers_answer():
    return answer(STORE, 'readers', ('usage',), readers)


def readers():
    """record -> agent -> when it was given that record last. It was given; nobody can say whether the model kept to it."""
    found = defaultdict(dict)
    for row in STORE.reader().execute('select agent,at,note_ids from usage order by id'):
        name = canonical_agent(row['agent'])
        if name in KNOWN:
            for key in json.loads(row['note_ids'] or '[]'):
                found[key][name] = row['at']
    return {'readers': found, 'agents': sorted({name for who in found.values() for name in who})}


# ---- conversations and what came out of them -------------------------------------------
CITED = '''select n.id,e.value->>'$.conversation' sha,e.value->>'$.turn' turn,e.value->>'$.quote' quote from notes n,json_each(n.data,'$.sources') e
 where e.value->>'$.conversation' is not null'''


def current():
    return {n['id']: n for n in STORE.records(archived=False) if not n.get('entity_type') and not n.get('archived')}


@router.get('/learned')
def learned_answer():
    return answer(STORE, 'learned', ('notes', 'conversations'), learned)


def learned():
    """conversation -> how many records of today's memory rest on it."""
    db, valid = STORE.reader(), {id for id, n in current().items() if n['status'] == 'Geçerli'}
    now_ = dict(db.execute('select hash,target from conversation_aliases').fetchall())
    return {'learned': Counter(sha for _, sha in {(row['id'], now_.get(row['sha'], row['sha'])) for row in db.execute(CITED) if row['id'] in valid})}


@router.get('/conversations/{sha}/records')
def came_of_answer(sha: str):
    return answer(STORE, ('came-of', sha), ('notes', 'conversations'), lambda: came_of(sha))


def came_of(sha):
    db, notes = STORE.reader(), current()
    names = hashes(db, sha)
    marks = ','.join('?' * len(names))
    items = {}
    for row in db.execute(f"{CITED} and e.value->>'$.conversation' in ({marks})", sorted(names)):
        n = notes.get(row['id'])
        if n:
            item = items.setdefault(n['id'], {**{key: n.get(key) for key in ('id', 'title', 'kind', 'status', 'project', 'revision')}, 'places': []})
            item['places'].append({'turn': row['turn'], 'quote': row['quote'] or ''})
    return {'items': list(items.values())}


def hashes(db, sha):
    """Every name this conversation had while it grew."""
    row = db.execute('select target from conversation_aliases where hash=?', (sha,)).fetchone()
    sha = row[0] if row else sha
    return {sha, *(r[0] for r in db.execute('select hash from conversation_aliases where target=?', (sha,)))}


# ---- keeping out and taking out ------------------------------------------------------
def with_helpers(db, rows):
    """These conversations and those that they started: a helper repeats what it was told."""
    found, waiting = {}, [(row['agent'], row['session_id']) for row in rows]
    while waiting:
        who = waiting.pop()
        if who in found:
            continue
        row = db.execute('select hash,agent,session_id,title,archive_path,created,last_at from conversations where agent=? and session_id=?', who).fetchone()
        if row:
            found[who] = row
        waiting += [tuple(r) for r in db.execute('select agent,session_id from conversation_links where agent=? and parent=?', who)]
    return list(found.values())


def drop_own():
    """What Recollie itself asked an agent is no conversation. A version from before that knew this may have kept some."""
    rows = STORE.reader().execute('select agent,session_id from conversations where title like ?', (MARK + '%',)).fetchall()
    if rows:
        forget(STORE, rows)
        with STORE.lock:  # the person did not take these out
            STORE.db.execute('delete from forgotten where title like ?', (MARK + '%',))
            STORE.db.commit()


def forget(store, rows):
    """Takes conversations out for good, with every record that rests on nothing else. What the agents keep themselves is not touched."""
    with store.lock:
        db = store.db
        rows = with_helpers(db, rows)
        db.execute('pragma secure_delete=on')
        gone, copies = set(), []
        for row in rows:
            names = hashes(db, row['hash'])
            gone |= names
            copies.append(store.archive / os.path.basename(row['archive_path'] or 'none'))
            store._index_turns(row['hash'], '', [])
            for name in names:
                db.execute('delete from captures where hash=?', (name,))
                db.execute('delete from conversation_aliases where hash=? or target=?', (name, name))
            db.execute('delete from conversations where hash=?', (row['hash'],))
            db.execute('delete from conversation_links where agent=? and session_id=?', (row['agent'], row['session_id']))
            for table in LEFT:  # what told.py quotes from it
                if db.execute("select 1 from sqlite_master where type='table' and name=?", (table,)).fetchone():
                    db.execute(f'delete from {table} where session_id=?', (row['session_id'],))
            for (week,) in db.execute("select key from meta where key like 'week:%'").fetchall():  # the sentences about its weeks may tell of it
                first = source_time(week[5:])
                if first < source_time(row['last_at']) + 86400 and first + 8 * 86400 > source_time(row['created']):
                    db.execute('delete from meta where key=?', (week,))
            db.execute('insert or replace into forgotten values(?,?,?,?)', (row['agent'], row['session_id'], now(), row['title'][:160]))
        records = 0
        cited = {row['id'] for row in db.execute(CITED) if row['sha'] in gone}
        for id in cited:
            n = store.note(id)
            left = [s for s in n.get('sources', []) if s.get('conversation') not in gone]
            if left or n.get('entity_type') == 'project':
                n.update(sources=left, revision=n.get('revision', 1) + 1)
                db.execute('update notes set data=? where id=?', (json.dumps(n, ensure_ascii=False, separators=(',', ':'), sort_keys=True), id))
            else:
                db.execute('delete from notes where id=?', (id,))
                db.execute('delete from relationships where from_id=? or to_id=?', (id, id))
                records += 1
            db.execute('delete from note_revisions where note_id=?', (id,))  # earlier states quote the conversation, too
        db.commit()
        db.execute('pragma secure_delete=off')
        store.candidate_map = store.evidence = None
    for copy in copies:
        copy.unlink(missing_ok=True)
    store.event('conversations_forgotten', {'conversations': len(rows), 'records': records})
    store.changed('projects', 'settings')
    store.refresh_stats()
    return {'conversations': len(rows), 'records': records}


@router.get('/conversations/{sha}/forget')
def forget_preview(sha: str):
    """What would go: asked before the person decides."""
    def look():
        db = STORE.reader()
        rows = with_helpers(db, db.execute('select agent,session_id from conversations where hash in (%s)' % ','.join('?' * len(names := hashes(db, sha))), sorted(names)).fetchall())
        gone = {name for row in rows for name in hashes(db, row['hash'])}
        cites = defaultdict(set)
        for row in db.execute(CITED):
            cites[row['id']].add(row['sha'])
        kept = {n['id'] for n in STORE.records() if n.get('entity_type') == 'project'}
        from . import copies
        return {'conversations': len(rows), 'records': sum(shas <= gone for id, shas in cites.items() if id not in kept), 'copies': len(copies.kept()) if copies.STORE else 0}
    return fresh(STORE, ('notes', 'conversations'), look)


@router.post('/conversations/{sha}/forget')
def forget_conversation(sha: str, data: dict = Body(default={})):
    """With `copies`, the automatic backups that still hold it make room for a new one."""
    rows = STORE.db.execute('select agent,session_id from conversations where hash=?', (STORE.resolve_conversation(sha),)).fetchall()
    if not rows:
        raise HTTPException(404, say('The conversation was not found.'))
    done = forget(STORE, rows)
    if data.get('copies'):
        from . import copies
        copies.renew()
    return done


@router.get('/forgotten')
def forgotten():
    return answer(STORE, 'forgotten', ('settings',), lambda: {'items': [dict(r) for r in STORE.reader().execute('select agent,session_id,at,title from forgotten order by at desc limit 500')]})


@router.post('/forgotten/undo')
def read_again(data: dict = Body(...)):
    """The conversation may be read once more. Only what its agent still has comes back."""
    with STORE.lock:
        STORE.db.execute('delete from forgotten where agent=? and session_id=?', (str(data.get('agent')), str(data.get('session_id'))))
        STORE.db.execute("update source_files set fingerprint='' where status<>'archived'")
        STORE.db.commit()
    STORE.changed('settings')
    return forgotten_now()


def forgotten_now():
    return {'left': STORE.db.execute('select count(*) from forgotten').fetchone()[0]}


def inside(folder):
    """The conversations that were held in this folder."""
    mark = options.place(folder)
    return [row for row in STORE.db.execute('select agent,session_id,cwd from conversations').fetchall() if (options.place(row['cwd']) + '\\').startswith(mark + '\\')]


@router.post('/unread')
def unread(data: dict = Body(...)):
    """A folder whose conversations are not read. With `forget`, what was read there before goes, too."""
    folder = str(data.get('folder') or '').strip().strip('"')
    known = options.unread()
    if data.get('remove'):
        options.save(unread=[one for one in known if options.place(one) != options.place(folder)])
        with STORE.lock:
            STORE.db.execute("update source_files set fingerprint='' where status<>'archived'")
            STORE.db.commit()
        STORE.changed('settings')
        return {'unread': options.unread(), 'before': 0}
    if not os.path.isabs(folder) or len(Path(folder).parts) < 2:
        raise HTTPException(422, say('The folder was not found.'))
    if options.place(folder) not in map(options.place, known):
        options.save(unread=[*known, os.path.normpath(folder)])
    found = inside(folder)
    if data.get('forget') and found:
        forget(STORE, found)
        with STORE.lock:  # the folder itself keeps them out, so nothing is left behind when it is read again
            STORE.db.executemany('delete from forgotten where agent=? and session_id=?', [(r['agent'], r['session_id']) for r in found])
            STORE.db.commit()
        found = []
    STORE.changed('settings')
    return {'unread': options.unread(), 'before': len(found)}


# ---- going on in an agent -------------------------------------------------------------
def found_agents():
    return [{'id': key, 'name': ai.PROVIDERS[key]['label']} for key in OPENS if key in options.agents() and ai.PROVIDERS[key]['find']()]


@router.get('/continue')
def continue_answer():
    return fresh(STORE, ('settings',), lambda: {'agents': ai.remembered('open', 60, found_agents)})


def card(identifier):
    n = next((n for n in STORE.records() if n['id'] == identifier and n.get('entity_type') == 'project'), None)
    if not n:
        raise HTTPException(404, say('The project was not found.'))
    return n


@router.get('/projects/{identifier}/handoff')
def handoff_answer(identifier: str):
    return answer(STORE, ('handoff', identifier), ('notes', 'projects', 'conversations'), lambda: {'text': handoff(card(identifier))})


def handoff(project):
    """What an agent should know before the first word: short, since the memory answers whatever it asks further."""
    title = project['title']
    notes = [n for n in current().values() if n['status'] == 'Geçerli' and n['project'] == title]
    rules = [n['title'] for n in sorted(notes, key=lambda n: (n.get('kind') not in ('Kural', 'Tercih', 'Karar'), not n.get('pinned')))][:12]
    parts = [say('We go on with the project “{title}”.', title=title), *standing.lines(STORE, title, english=False)]
    if rules:
        parts.append(say('What holds here') + ':\n' + '\n'.join('- ' + rule[:160] for rule in rules))
    parts.append(say('This comes from Recollie, the shared memory. If you have its tools, ask it for more (memory_context, project “{title}”). Say in one sentence where things stand, then wait for what I want.', title=title))
    return '\n\n'.join(parts)


def command(agent, program, folder, text):
    text = f'<recollie-handoff>\n{text}\n</recollie-handoff>'  # not the words of the person: sources.py leaves a wrapper like this out
    if WINDOWS and not program.lower().endswith('.exe'):  # a script goes through cmd.exe, which would run what stands in a title
        text = re.sub(r'["%^!&|<>`]', '', ' '.join(text.split())).replace('recollie-handoff', '').replace('/', ' ').strip()
    return OPENS[agent](program, folder, text)


@router.post('/projects/{identifier}/continue')
def go_on(identifier: str, data: dict = Body(...)):
    agent, project = data.get('agent'), card(identifier)
    program = agent in OPENS and ai.PROVIDERS[agent]['find']()
    if not program:
        raise HTTPException(409, say('{name} is not installed.', name=ai.PROVIDERS.get(agent, {}).get('label') or '?'))
    folder = next((path for path in links.folders(STORE).get(project['title'], []) if os.path.isdir(path)), str(HOME))
    try:
        ai.window(command(agent, program, folder, handoff(project)), folder)
    except ai.AIError as error:
        raise HTTPException(409, str(error))
    return {'agent': agent, 'folder': folder}


# ---- to another computer and back -------------------------------------------------------
# A backup is a zip file inside an encrypted one. Its form: MAGIC, 16 bytes of salt, 7 random bytes, then pieces of PIECE bytes, each with
# the 16 bytes that prove it. The key comes from the password with scrypt; a nonce is the random bytes, the number of the piece and
# whether it is the last, so no piece can be changed, left out or put in another place without being noticed.
MAGIC = b'RECOLLIE BACKUP 1\n'
PIECE = 1 << 20
SHORTEST = 8
_waiting = {}  # ticket -> file that is ready to be fetched


def cipher(password, salt):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return AESGCM(Scrypt(salt=salt, length=32, n=2 ** 17, r=8, p=1).derive(unicodedata.normalize('NFC', password).encode('utf-8')))


def nonce(start, number, last):
    return start + number.to_bytes(4, 'big') + bytes([last])


def lock(source, target, password):
    salt, start = os.urandom(16), os.urandom(7)
    key = cipher(password, salt)
    with open(source, 'rb') as plain, open(target, 'wb') as out:
        out.write(MAGIC + salt + start)
        piece, number = plain.read(PIECE), 0
        while True:
            after = plain.read(PIECE)
            out.write(key.encrypt(nonce(start, number, not after), piece, MAGIC))
            if not after:
                return
            piece, number = after, number + 1


def unlock(source, target, password):
    """Says no with a ValueError when the file is none of ours, and with a PermissionError when the password does not fit."""
    from cryptography.exceptions import InvalidTag
    with open(source, 'rb') as sealed, open(target, 'wb') as out:
        if sealed.read(len(MAGIC)) != MAGIC:
            raise ValueError
        key, start = cipher(password, sealed.read(16)), sealed.read(7)
        piece, number = sealed.read(PIECE + 16), 0
        while True:
            after = sealed.read(PIECE + 16)
            try:
                out.write(key.decrypt(nonce(start, number, not after), piece, MAGIC))
            except InvalidTag:
                raise ValueError if number else PermissionError
            if not after:
                return
            piece, number = after, number + 1


@router.post('/backup')
def backup(data: dict = Body(...)):
    """The whole memory in one file that opens only with the password. Keys and tokens of Recollie itself are not in it."""
    password = str(data.get('password') or '')
    if len(password) < SHORTEST:
        raise HTTPException(422, say('The password needs at least {n} characters.', n=SHORTEST))
    for ticket in list(_waiting):  # one that was never fetched
        shutil.rmtree(_waiting.pop(ticket).parent, ignore_errors=True)
    folder = Path(tempfile.mkdtemp(prefix='recollie-backup-', dir=STORE.base))
    try:
        copy, plain, made = folder / DATABASE, folder / 'plain.zip', folder / f'recollie-{datetime.now():%Y-%m-%d}.recollie'
        with closing(sqlite3.connect((Path(STORE.base) / DATABASE).as_uri() + '?mode=ro', uri=True)) as source:
            source.execute('vacuum into ?', (str(copy),))
        with zipfile.ZipFile(plain, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            z.write(copy, DATABASE)
            for picture in (path for folder in PICTURES for path in sorted((Path(STORE.base) / folder).glob('*.*'))):
                z.write(picture, f'{picture.parent.name}/{picture.name}', zipfile.ZIP_STORED)
            z.writestr('recollie.json', json.dumps({'form': 1, 'made': now(), **{key: options.load().get(key) for key in ('language', 'unread', 'secrets')}}, ensure_ascii=False))
        copy.unlink()
        lock(plain, made, password)
        plain.unlink()
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    ticket = secrets.token_urlsafe(24)
    _waiting[ticket] = made
    return {'ticket': ticket, 'name': made.name, 'size': made.stat().st_size}


@router.get('/backup/{ticket}')
def fetch_backup(ticket: str):
    made = _waiting.pop(ticket, None)
    if not made or not made.is_file():
        raise HTTPException(404, say('This backup was fetched already. Make another one.'))
    return FileResponse(made, media_type='application/octet-stream', filename=made.name, background=BackgroundTask(shutil.rmtree, made.parent, ignore_errors=True))


def unpack_backup(file, into, password):
    """Puts the memory of a backup next to the present one after a look at whether it is one."""
    into.mkdir(exist_ok=True)
    plain = into / 'plain.zip'
    try:
        unlock(file, plain, password)
        with zipfile.ZipFile(plain) as z:
            about = json.loads(z.read('recollie.json'))
            with z.open(DATABASE) as source, open(into / 'part', 'wb') as target:
                shutil.copyfileobj(source, target)
            for name in z.namelist():
                if re.fullmatch(rf'(?:{"|".join(PICTURES)})/[\w-]{{1,80}}\.(?:webp|svg)', name):
                    (into / name).parent.mkdir(exist_ok=True)
                    (into / name).write_bytes(z.read(name))
        plain.unlink()
        with closing(sqlite3.connect(into / 'part')) as db:
            tables = {row[0] for row in db.execute("select name from sqlite_master where type='table'")}
            if not {'notes', 'conversations', 'meta'} <= tables or db.execute('pragma quick_check').fetchone()[0] != 'ok':
                raise ValueError
            return about, db.execute('select count(*) from conversations').fetchone()[0], db.execute('select count(*) from notes').fetchone()[0]
    except PermissionError:
        shutil.rmtree(into, ignore_errors=True)
        raise HTTPException(422, say('The password does not fit this backup. Nothing was changed.'))
    except (KeyError, ValueError, OSError, sqlite3.Error, zipfile.BadZipFile):
        shutil.rmtree(into, ignore_errors=True)
        raise HTTPException(422, say('This file is no backup of Recollie, or it is damaged. Nothing was changed.'))


@router.post('/restore')
async def restore(request: Request):
    """The memory of the backup takes the place of the present one at the next start, which follows at once. The present one is put aside.
    The body is the file; the password stands in a header, written like a part of an address."""
    from starlette.concurrency import run_in_threadpool
    into = Path(STORE.base) / 'restore'
    shutil.rmtree(into, ignore_errors=True)
    file = Path(STORE.base) / 'restore.part'
    try:
        with open(file, 'wb') as target:
            async for piece in request.stream():
                target.write(piece)
        about, conversations, notes = await run_in_threadpool(unpack_backup, file, into, unquote(request.headers.get('x-recollie-password') or ''))
    finally:
        file.unlink(missing_ok=True)
    options.save(unread=list(dict.fromkeys([*options.unread(), *(about.get('unread') or [])])), welcomed=True)
    os.replace(into / 'part', into / DATABASE)
    threading.Timer(1, options.restart.set).start()
    return {'conversations': conversations, 'records': notes, 'restarting': True}


def put_in_place(base):
    """At the start, before the database is opened: takes over a backup that is waiting. Returns where the memory from before went."""
    base = Path(base)
    waiting = base / 'restore' / DATABASE
    if not waiting.is_file():
        return None
    aside = base / f'before-restore-{datetime.now():%Y%m%d-%H%M%S}'
    aside.mkdir()
    for name in (DATABASE, DATABASE + '-wal', DATABASE + '-shm', *(f'calendar.sqlite{end}' for end in ('', '-wal', '-shm'))):
        if (base / name).exists():
            os.replace(base / name, aside / name)
    os.replace(waiting, base / DATABASE)
    for picture in (path for folder in PICTURES for path in (base / 'restore' / folder).glob('*.*')):
        (base / picture.parent.name).mkdir(exist_ok=True)
        os.replace(picture, base / picture.parent.name / picture.name)
    shutil.rmtree(base / 'restore', ignore_errors=True)
    return aside
