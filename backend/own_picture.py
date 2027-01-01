"""Finds the picture a project already has for itself: a cover, a store picture, the picture for social networks, or its logo.

Only names and sizes are looked at, in the folders where the project is worked on. Nothing leaves the computer, and nothing there is changed.
"""
import os
import re
import tempfile
import time
import warnings
from pathlib import Path

from PIL import Image

from .paths import HOME, WORKSPACE

KINDS = {'.png', '.jpg', '.jpeg', '.webp'}
DEEP, MOST, SECONDS = 5, 30000, 6  # folders below the project, files, and time for one project
# What a name says about a picture, the best first. Turkish words stand here too, since folders are named in the language of the person.
WORDS = (
    (100, r'og|opengraph|social|paylasim|open graph'), (100, r'key ?art|capsule|header capsule|main capsule|hero'), (95, r'cover|kapak|afis|poster'),
    (85, r'banner|header|feature graphic|splash|title screen|ana menu|main menu'), (40, r'thumbnail|thumb|preview|onizleme'),
    (70, r'logo|wordmark|marka|brand'), (55, r'icon|ikon|app ?icon|apple touch'), (40, r'screenshot|ekran goruntusu|ekran'))
SAYS = [(worth, re.compile(rf'(?<![a-z])(?:{words})(?![a-z])')) for worth, words in WORDS]
# A picture of something else: of a test, a guest in the folder, a part of the work, or a state that is over.
NOT = re.compile(r'(?<![a-z])(?:test|old|eski|yedek|backup|draft|taslak|deneme|temp|tmp|sample|example|ornek|placeholder|sprite|texture|normal|mask|alpha|avatar|profile|frame|kare|comparison|karsilastirma|overview|before|after|diff|debug|mock|wireframe|email|badge|flag|arrow|button|cursor|loading|ref|reference|referans)s?(?![a-z])')
OWN = ('package.json', '.git', 'index.html')  # a folder with one of these is a work of its own
ONE_OF_MANY = re.compile(r' 0*\d{1,2}$')  # 'kapak 3'
SKIP = re.compile(r'^(?:\.|_|node_modules|venv|env|site-packages|vendor|third.?party|packages?|library|library-cache|temp|tmp|obj|cache|logs?|coverage|tests?|fixtures|backups?|yedek.*|old|eski.*|archive|arsiv|intermediate|saved|deriveddatacache|plugins|textures?|sprites?|scratch.*|qa|debug|references?|referans.*|data|reviews?|inceleme.*|incoming|inbox|reports?|rapor.*|\d+.*)$')
_plain = str.maketrans('çğıöşüâîû', 'cgiosuaiu')


def plain(name):
    """'KapakSon_v2' -> 'kapak son v2'"""
    name = re.sub(r'(?<=[a-zçğıöşü])(?=[A-ZÇĞİÖŞÜ])', ' ', name)
    return re.sub(r'[\W_]+', ' ', name.replace('İ', 'i').lower().translate(_plain)).strip()


def home_of(folder):
    """Whether pictures may be looked for there: a folder of its own, not the whole home or workspace, and no place for throw-away work."""
    path = Path(folder)
    places = {os.path.normcase(str(p)) for p in (HOME, WORKSPACE, Path(path.anchor)) if p}
    parts = {plain(part) for part in path.parts}
    thrown = Path(os.path.realpath(tempfile.gettempdir()))  # on a Mac its name says nothing, and it has two
    if Path(os.path.realpath(path)).is_relative_to(thrown):
        return False
    return path.is_dir() and os.path.normcase(str(path)) not in places and not parts & {'temp', 'tmp', 'scratchpad', 'scratch workspaces', 'downloads', 'appdata'}


def pictures(folder):
    """(worth, path) of every picture whose name says that it stands for the project."""
    until, seen, root = time.monotonic() + SECONDS, 0, Path(folder)
    left = [(root, 0)]
    for place, depth in left:  # the nearest folders first
        try:
            entries = list(os.scandir(place))
            own = {e.name for e in entries if e.is_dir(follow_symlinks=False) and any(os.path.exists(os.path.join(e.path, sign)) for sign in OWN)}
        except OSError:
            continue
        own = own if len(own) > 1 else set()  # several works side by side: none of them speaks for all
        for entry in entries:
            seen += 1
            if seen > MOST or time.monotonic() > until:
                return
            name = plain(entry.name.rpartition('.')[0] or entry.name)
            try:
                if entry.is_dir(follow_symlinks=False):
                    if depth < DEEP and entry.name not in own and not SKIP.match(entry.name.lower().translate(_plain)):
                        left.append((Path(entry.path), depth + 1))
                    continue
                if os.path.splitext(entry.name)[1].lower() not in KINDS or not 3000 < entry.stat().st_size < 30_000_000:
                    continue
            except OSError:
                continue
            worth = next((worth for worth, pattern in SAYS if pattern.search(name)), 0)
            if worth and not NOT.search(name):
                # Near the top it speaks for the whole project, far below for a part of it. A name of one word is meant; a long one is one of many.
                yield worth - 9 * depth - 3 * max(0, len(name.split()) - 2) - 15 * bool(ONE_OF_MANY.search(name)), Path(entry.path)


def fits(path):
    """How well its form suits a cover; None when it cannot be one."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            with Image.open(path) as image:
                width, height = image.size
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    wide = width / max(1, height)
    if min(width, height) < 120 or width * height < 40_000 or width * height > 80_000_000 or not .5 <= wide <= 4:
        return None
    return (18 if 1.2 <= wide <= 2.4 else 0 if wide >= .9 else -20) + (8 if width >= 900 else 0)


def same(name, folder):
    """Whether a folder is called like the project: 'Night Train' and 'NightTrain' are one name."""
    return plain(name).replace(' ', '') == plain(Path(folder).name).replace(' ', '')


def find(folders, name=''):
    """The picture that stands for a project, or None when none of them clearly does. A folder that bears its name says more about it than
    one in which it was only worked on. Of equally good pictures the newest is taken, and of those the one with the shortest name."""
    best = None
    places = sorted((f for f in folders if home_of(f)), key=lambda f: not same(name, f))[:3]
    named = bool(places) and same(name, places[0])
    for place, folder in enumerate(places):
        if place and named and best and best[0] >= 55:
            break
        less = 10 * place
        found = [(worth, int(path.stat().st_mtime // 86400), path) for worth, path in pictures(folder)]
        for worth, _, path in sorted(found, key=lambda one: (-one[0], -one[1], len(one[2].name), str(one[2])))[:60]:
            if best and worth + 26 - less <= best[0]:
                break
            form = fits(path)
            if form is not None and (best is None or worth + form - less > best[0]):
                best = worth + form - less, path
    return best[1] if best and best[0] >= 55 else None
