"""The language of the interface and of what the background work writes.

The words in the code are English, and they are their own keys: say('Saved') looks for "Saved" in the chosen language file and says it in
English when it is not there. A language is one file, lang/<code>.json; one in data/lang stands before it and survives an update.
scripts/language.py makes a file for a new language and checks it. Values that are stored (such as "Geçerli") are no words of the
interface and are never translated here; the interface has names for them.
"""
import ctypes
import json
import os
import re
import subprocess
import time
from functools import lru_cache

from .options import load
from .paths import MAC, ROOT, WINDOWS

PLACES = (ROOT / 'data' / 'lang', ROOT / 'lang')
BASE = 'en'
PLACE = re.compile(r'\{(\w+)\}')
NUMBER = re.compile(r'\[(?:([^\[\]|]*)\|)?([^\[\]|]*)\]')


def available():
    """{'en': 'English', 'tr': 'Türkçe', ...}"""
    codes = {path.stem for place in PLACES if place.is_dir() for path in place.glob('*.json')}
    return {code: words(code).get('@name') or code for code in sorted(codes)}


@lru_cache(16)
def _read(path, mark):
    with open(path, encoding='utf-8-sig') as file:
        found = json.load(file)
    return found if isinstance(found, dict) else {}


def words(code):
    """Everything a language file says; {} when there is none or it cannot be read."""
    for place in PLACES if re.fullmatch(r'[a-z]{2,3}(-[a-z0-9]{2,8})*', code) else ():
        path = place / (code + '.json')
        try:
            return _read(str(path), path.stat().st_mtime_ns)
        except (OSError, ValueError):
            continue
    return {}


@lru_cache(1)
def computer():
    """The language this computer speaks, as a code."""
    import locale
    if WINDOWS:
        name = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), BASE)
    else:
        name = next((value for value in map(os.environ.get, ('LC_ALL', 'LC_MESSAGES', 'LANG')) if value and value not in ('C', 'POSIX', 'C.UTF-8')), '')
        if MAC:  # what is started at the sign-in there has no such variable
            said = subprocess.run(['defaults', 'read', '-g', 'AppleLanguages'], capture_output=True, text=True).stdout
            name = next(iter(re.findall(r'[a-zA-Z]{2,3}(?:-\w+)*', said)), name)
    code = re.split(r'[_.@-]', name or BASE)[0].lower()
    return code if re.fullmatch('[a-z]{2,3}', code) else BASE


def current():
    chosen = load().get('language')
    if chosen:
        return chosen
    code = computer()
    return code if words(code) else BASE


_heard = {}


def _spoken():
    """What the language of now says. One answer can hold hundreds of sentences: the disk is asked for a newer file once a second."""
    code, now = current(), time.monotonic()
    kept = _heard.get((PLACES, code))
    if not kept or not 0 <= now - kept[0] < 1:
        kept = _heard[PLACES, code] = now, words(code)
    return kept[1]


def say(text, **values):
    said = _spoken().get(text) or text
    if not values:
        return said
    parts, one = PLACE.split(said), False
    for i, part in enumerate(parts):
        if i % 2:
            parts[i] = str(values.get(part, '{' + part + '}'))
            one = parts[i] == '1'
        else:  # "{n} message[s]", "{n} entr[y|ies]": what stands in brackets follows the number before it
            parts[i] = NUMBER.sub(lambda m: (m[1] or '') if one else m[2], part)
    return ''.join(parts)


def for_page(timezone):
    """The language as the first script of a page: src/lib/lang.js reads it."""
    code, said = current(), words(current())
    page = {'code': code, 'locale': said.get('@locale') or (code if said else 'en-GB'), 'timezone': timezone,
            'words': {key: value for key, value in said.items() if not key.startswith('@')} if code != BASE else {}}
    return 'window.LANGUAGE=' + json.dumps(page, ensure_ascii=False).replace('</', '<\\/')


def spoken():
    """The English name of the language, for what is asked of a model."""
    return words(current()).get('@language') or 'English'


def wording(name):
    """The wording that some rule looks for, as the text of a regular expression: that of the person's language, English and Turkish."""
    parts = []
    for code in dict.fromkeys((current(), 'en', 'tr')):
        part = (words(code).get('@patterns') or {}).get(name)
        try:
            re.compile(part or '')
        except re.error:  # one that was made by hand can be wrong
            part = None
        if part:
            parts.append(f'(?:{part})')
    return '(?:' + ('|'.join(parts) or '(?!)') + ')'


def pattern(name):
    return re.compile(wording(name), re.I)
