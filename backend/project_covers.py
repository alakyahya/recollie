"""The covers of the project cards. Every project has one without being asked: the page makes it of the name (src/screens/projects/Cover.jsx).
The steward looks for a picture the project already has (own_picture.py) and has one drawn where there is none, but only for projects whose cover
the person never touched. The person can write other words on it, have a picture drawn by whoever draws the days, or take a picture of their own.

A picture is made small before it is kept, and only the one in use stays. The name is never part of it: the page writes it on top when the
person wants it there, so it can be switched on and off later.
"""
import hashlib
import io
import time
import re
import threading
import warnings

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import FileResponse
from PIL import Image, ImageFilter, ImageOps
from starlette.concurrency import run_in_threadpool

from . import ai, day_art, domain_v2, links, own_picture
from .core import LOG, now, source_time
from .lang import say
from .readcache import answer

router = APIRouter(prefix='/api/v3/project-covers')
STORE = None
SIZE = (960, 600)
LARGEST, PIXELS = 30_000_000, 80_000_000
MOVING, FRAMES, SECONDS = (640, 400), 150, 20  # a GIF: smaller, and no more of it than this
DRAWINGS = 2  # covers drawn in one run of the steward: each takes a minute and some of the AI plan
SETTLED = 86400  # a project that was found today may be joined with another one tomorrow
TYPES = {'webp': 'image/webp', 'svg': 'image/svg+xml'}

# All covers stand beside each other, so they share one manner; what is in them is as different as the projects.
DRAW_SYSTEM = (
    'You draw covers for the project cards of one person. All covers belong to one series: flat poster illustration, one solid ground colour, '
    'one large subject built from few bold geometric shapes, at most five solid colours with strong contrast, no gradients, no outlines, '
    'no textures, no shadows. Choose a subject that only fits this project: think about what it is really about, not about computers or work in general. '
    'The subject stands in the upper right two thirds of the picture; the lower left quarter stays calm, because a title may be put there later. '
    'Return exactly one complete <svg> element and nothing else: no markdown fences, no commentary. Requirements: '
    'xmlns="http://www.w3.org/2000/svg", viewBox="0 0 960 600", no width/height attributes, no <script>, no <style>, no <image>, no <foreignObject>, no animation, '
    'no external references, no <text> and nothing that looks like letters, numbers or logos. Fill the whole canvas. 3 to 12 KB.'
)


def folder():
    return STORE.base / 'project-covers'


def setup(store):
    global STORE
    STORE = store
    with store.lock:
        store.db.execute('''CREATE TABLE IF NOT EXISTS project_covers(project TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'usual', words TEXT NOT NULL DEFAULT '',
            named INTEGER NOT NULL DEFAULT 1, file TEXT NOT NULL DEFAULT '', drawing INTEGER NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT '', at TEXT)''')
        store.db.execute('UPDATE project_covers SET drawing=0')  # a restart ends a drawing
        store.db.commit()
        store.watch('project_covers')


def project(id):
    try:
        note = STORE.note(id)
    except KeyError:
        note = {}
    if note.get('entity_type') != 'project':
        raise HTTPException(404, say('The project was not found.'))
    return note


def change(id, **values):
    """Writes what is new, and takes away a picture that is no longer used."""
    with STORE.lock:
        before = STORE.db.execute('SELECT file FROM project_covers WHERE project=?', (id,)).fetchone()
        STORE.db.execute('INSERT OR IGNORE INTO project_covers(project) VALUES(?)', (id,))
        values = {**values, 'at': now()}
        STORE.db.execute(f'UPDATE project_covers SET {",".join(key + "=?" for key in values)} WHERE project=?', (*values.values(), id))
        STORE.db.commit()
        old = before['file'] if before else ''
        if old and 'file' in values and not STORE.db.execute('SELECT 1 FROM project_covers WHERE file=?', (old,)).fetchone():
            (folder() / old).unlink(missing_ok=True)
            still_of(old).unlink(missing_ok=True)


def still_of(name):
    return folder() / (name.partition('.')[0] + '-still.webp')


def keep(data, kind):
    folder().mkdir(exist_ok=True)
    name = f'{hashlib.sha256(data).hexdigest()[:32]}.{kind}'
    if not (folder() / name).exists():
        (folder() / name).write_bytes(data)
    return name


def covers():
    rows = STORE.reader().execute('SELECT * FROM project_covers').fetchall()
    provider = ai.choice('drawing')[0]
    return {'covers': {r['project']: {'kind': r['kind'], 'words': r['words'], 'named': bool(r['named']), 'drawing': bool(r['drawing']), 'error': r['error'],
                                      'url': f'/api/v3/project-covers/media/{r["file"]}' if r['file'] else None,
                                      'still': f'/api/v3/project-covers/media/{still_of(r["file"]).name}' if r['file'].endswith('.webp') and still_of(r['file']).exists() else None} for r in rows},
            'artist': ai.PROVIDERS[provider]['label'] if provider in ai.PROVIDERS else None}


@router.get('')
def covers_answer():
    return answer(STORE, 'project-covers', ('project_covers', 'drawing'), covers)


@router.get('/media/{name}')
def media(name: str):
    path = folder() / name
    if not re.fullmatch(r'[0-9a-f]{32}(-still)?\.(webp|svg)', name) or not path.is_file():
        raise HTTPException(404, say('The cover was not found.'))
    return FileResponse(path, media_type=TYPES[path.suffix[1:]], headers={'Cache-Control': 'private, max-age=31536000, immutable',
                                                                          'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'"})


@router.post('/{id}')
def write(id: str, data: dict = Body(...)):
    """{words}: what stands on it instead of the name, '' for the name. {named}: whether anything stands on a picture. {kind: 'usual'}: without the picture."""
    project(id)
    values = {}
    if 'words' in data:
        words = data['words']
        if not isinstance(words, str) or len(words) > 60:
            raise HTTPException(422, say('At most 60 letters fit on a cover.'))
        values['words'] = '\n'.join(' '.join(line.split()) for line in words.strip().split('\n') if line.strip())
    if 'named' in data:
        values['named'] = int(bool(data['named']))
    if data.get('kind') == 'usual':
        values.update(kind='usual', file='', error='')
    if values:
        change(id, **values)
    return covers()


def fitted(image, size):
    if image.has_transparency_data:
        seen = image.convert('RGBA')
        image = Image.new('RGBA', seen.size, '#ffffff')
        image.alpha_composite(seen)
    return ImageOps.fit(image.convert('RGB'), size, Image.Resampling.LANCZOS)


def moving(image):
    """A GIF or a moving WebP as a smaller moving WebP; what is skipped goes into the time of the frame before it."""
    total = min(image.n_frames, 3000)
    every = -(-total // FRAMES)
    frames, times, left = [], [], SECONDS * 1000
    for index in range(total):
        image.seek(index)
        image.load()
        shown = image.info.get('duration') or 100
        if index % every == 0:
            if left <= 0:
                break
            frames.append(fitted(image, MOVING))
            times.append(0)
        times[-1] += max(20, int(shown))
        left -= shown
    made = io.BytesIO()
    frames[0].save(made, 'WEBP', save_all=True, append_images=frames[1:], duration=times, loop=0, quality=62, method=3, minimize_size=False)
    return made.getvalue()


def smaller(raw):
    """(picture, still picture or None). The middle of a picture in the size of a cover, as WebP: a photo of several megabytes becomes less than a hundred kilobytes."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                if image.format not in ('PNG', 'JPEG', 'WEBP', 'GIF') or image.width * image.height > PIXELS:
                    raise ValueError
                image.draft('RGB', (SIZE[0] * 2, SIZE[1] * 2))  # a JPEG is read in a smaller size at once
                made = io.BytesIO()
                fitted(ImageOps.exif_transpose(image), SIZE).save(made, 'WEBP', quality=80, method=6)
                if getattr(image, 'is_animated', False):
                    return moving(image), made.getvalue()
                return made.getvalue(), None
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, say('The picture could not be opened or is far too large.'))


@router.post('/{id}/picture')
async def take_picture(id: str, request: Request):
    raw = bytearray()
    async for part in request.stream():
        raw += part
        if len(raw) > LARGEST:
            raise HTTPException(413, say('A picture may have up to 30 MB.'))

    def work():
        project(id)
        data, still = smaller(bytes(raw))
        name = keep(data, 'webp')
        if still:
            still_of(name).write_bytes(still)
        change(id, kind='picture', file=name, error='')
        return {**covers(), 'before': len(raw), 'after': len(data)}
    return await run_in_threadpool(work)


def whole(path):
    """A logo or an icon is not cut: it stands in the middle, on the colour of its own edge."""
    with Image.open(path) as image:
        seen = ImageOps.exif_transpose(image).convert('RGBA')
    width, height = seen.size
    edge = [seen.getpixel(at) for at in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1))]
    if min(one[3] for one in edge) > 200:
        ground = tuple(sum(c) // 4 for c in zip(*edge, strict=True))[:3]
    else:  # a cut-out logo: a light one needs a dark ground, every other one a light one
        drawn = [p for p in seen.resize((40, 40)).getdata() if p[3] > 128]
        light = sum(.3 * r + .59 * g + .11 * b for r, g, b, _ in drawn) / max(1, len(drawn))
        ground = (22, 24, 29) if light > 150 else (246, 244, 238)
    made = Image.new('RGBA', SIZE, (*ground, 255))
    scale = min(SIZE[0] * .62 / width, SIZE[1] * .62 / height)
    small = seen.resize((max(1, round(width * scale)), max(1, round(height * scale))), Image.Resampling.LANCZOS)
    made.alpha_composite(small, ((SIZE[0] - small.width) // 2, (SIZE[1] - small.height) // 2))
    kept = io.BytesIO()
    made.convert('RGB').save(kept, 'WEBP', quality=84, method=6)
    return kept.getvalue()


def wide(path):
    """A picture for social networks is wider than a cover and has words up to its edges: all of it, on a soft copy of itself."""
    with Image.open(path) as image:
        seen = ImageOps.exif_transpose(image).convert('RGB')
    made = ImageOps.fit(seen, SIZE).resize((SIZE[0] // 8, SIZE[1] // 8)).filter(ImageFilter.GaussianBlur(9)).resize(SIZE, Image.Resampling.BICUBIC)
    small = seen.resize((SIZE[0], round(SIZE[0] * seen.height / seen.width)), Image.Resampling.LANCZOS)
    made.paste(small, (0, (SIZE[1] - small.height) // 2))
    kept = io.BytesIO()
    made.save(kept, 'WEBP', quality=82, method=6)
    return kept.getvalue()


def take_own(id, folders, name=''):
    """Puts the picture on the cover that the project has for itself. Returns where it was found."""
    path = own_picture.find(folders, name)
    if not path:
        return None
    with Image.open(path) as image:
        form = image.width / image.height
        cut_out = image.has_transparency_data and image.convert('RGBA').getchannel('A').getextrema()[0] < 40
    data = whole(path) if form < 1.2 or form > 2.6 or cut_out else wide(path) if form > 1.72 else smaller(path.read_bytes())[0]
    change(id, kind='picture', file=keep(data, 'webp'), error='')
    return path


def job():
    """A cover for the projects that have none. What the person chose, also the plain cover, is never touched."""
    touched = {r[0] for r in STORE.reader().execute('SELECT project FROM project_covers')}
    spoken_of = {}
    for s in STORE.sessions():
        if s['project']:
            spoken_of[s['project']] = max(spoken_of.get(s['project'], 0), source_time(s['last_at']))
    without = sorted((n for n in domain_v2.entities(STORE, 'project') if n['id'] not in touched and n['title'] in spoken_of), key=lambda n: -spoken_of[n['title']])
    from . import steward
    changed, drawn, folders = 0, 0, links.folders(STORE)
    for card in without:
        try:
            path = take_own(card['id'], folders.get(card['title'], []), card['title'])
        except (OSError, ValueError, HTTPException, Image.DecompressionBombError) as error:
            LOG.warning('the own picture of a project could not be used: %s', error)
            path = None
        if path:
            steward.log('covers', card, 'cover', say('Its own picture was found: {name}', name=path.name), {'cover': 'usual'}, {'cover': 'picture'})
            changed += 1
        elif drawn < DRAWINGS and ai.available('drawing') and card.get('purpose') and time.time() - source_time(card['createdAt']) > SETTLED:
            drawn += 1
            change(card['id'], drawing=1, error='')
            draw(card['id'], '')
            if (covers()['covers'].get(card['id']) or {}).get('kind') == 'drawn':
                steward.log('covers', card, 'cover', say('It had no picture of its own, so one was drawn.'), {'cover': 'usual'}, {'cover': 'drawn'})
                changed += 1
    return changed


def draw(id, wish):
    try:
        note = project(id)
        said = [row[0] for row in STORE.reader().execute('SELECT title FROM conversations WHERE project=? ORDER BY last_at DESC LIMIT 12', (note['title'],))]
        brief = f'Project: {note["title"]}\nWhat it is: {(note.get("properties") or {}).get("purpose") or "not written down"}\n'
        if said:
            brief += 'What was worked on lately:\n' + '\n'.join(f'- {title[:120]}' for title in said) + '\n'
        if wish:
            brief += f'What the person wants to see, which comes before everything else: {wish}\n'
        text, _ = ai.ask('drawing', brief + 'Draw the cover now.', DRAW_SYSTEM, effort='medium', timeout=900, max_tokens=24000)
        svg = day_art.still(day_art.sanitize(text))
        change(id, kind='drawn', file=keep(svg.encode('utf-8'), 'svg'), drawing=0, error='')
    except Exception as error:  # what was there before stays
        if not isinstance(error, (ai.AIError, HTTPException)):
            LOG.exception('a cover could not be drawn')
        change(id, drawing=0, error=str(getattr(error, 'detail', error))[:300] or type(error).__name__)


@router.post('/{id}/draw')
def ask_for_drawing(id: str, data: dict = Body(default={})):
    project(id)
    if ai.choice('drawing')[0] == 'none':
        raise HTTPException(409, ai.missing('drawing'))
    with STORE.lock:
        row = STORE.db.execute('SELECT drawing FROM project_covers WHERE project=?', (id,)).fetchone()
        if row and row['drawing']:
            raise HTTPException(409, say('It is being drawn already.'))
        change(id, drawing=1, error='', **({'named': int(bool(data['named']))} if 'named' in data else {}))
    threading.Thread(target=draw, args=(id, str(data.get('wish') or '').strip()[:500]), name='project-cover', daemon=True).start()
    return covers()
