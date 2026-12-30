"""Makes and checks a language of Recollie. docs/LANGUAGES.md says how a translation should sound.

    language.py make de        writes data/lang/de.json with every text; what is translated already stays
    language.py check de       says what is missing or broken; the exit code is 0 when nothing is
    language.py collect        (for the project itself) reads the texts out of the code into lang/en.json and completes lang/tr.json

A file is a JSON object: the English text and its translation. {name} stands for a value and stays as it is. "[s]" or "[y|ies]" follows the
number before it: the first part for one, the second for more. Keys with @ describe the language.
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend import lang  # noqa: E402

PLACE = re.compile(r'\{\w+\}')
SAID = re.compile(r"\bsay\(\s*('(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\")")
ABOUT = {'@name': 'the language in its own words, as it stands in the list of languages', '@language': 'its English name', '@locale': 'its code for dates and numbers, such as de-DE',
         '@patterns': 'regular expressions, each with how the language says these things; see docs/LANGUAGES.md'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def spoken_in(path):
    text = path.read_text(encoding='utf-8')
    if path.suffix != '.py':
        return [ast.literal_eval(found) for found in SAID.findall(text)]
    calls = [node for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', '')) == 'say' and node.args]
    return [node.args[0].value for node in sorted(calls, key=lambda node: (node.lineno, node.col_offset)) if isinstance(node.args[0], ast.Constant)]


def texts():
    """Every text of the code, in the order of the files."""
    files = [path for pattern in ('src/**/*.js', 'src/**/*.jsx', 'backend/*.py', 'scripts/*.py') for path in ROOT.glob(pattern)]
    return list(dict.fromkeys(text for path in sorted(files) if path.name not in ('lang.js', 'lang.py', 'language.py') for text in spoken_in(path)))


def collect():
    english, turkish = read(ROOT / 'lang' / 'en.json'), read(ROOT / 'lang' / 'tr.json')
    keys = texts()
    write(ROOT / 'lang' / 'en.json', {**{key: value for key, value in english.items() if key[0] == '@'}, **{key: key for key in keys}})
    write(ROOT / 'lang' / 'tr.json', {**{key: value for key, value in turkish.items() if key[0] == '@'}, **{key: turkish.get(key, '') for key in keys}})
    print(f'{len(keys)} texts. No longer used: {len([key for key in turkish if key[0] != "@" and key not in keys])}')
    return check('tr')


def make(code):
    path = ROOT / 'data' / 'lang' / (code + '.json')
    base, before = read(ROOT / 'lang' / 'en.json'), {**lang.words(code), **read(path)}
    write(path, {**{key: before.get(key, {name: '' for name in base[key]} if key == '@patterns' else '') for key in ABOUT},
                 **{key: before.get(key, '') for key in base if key[0] != '@'}})
    print(f'{path}\nTranslate every text whose value is empty. Then run: language.py check {code}')
    for key, about in ABOUT.items():
        print(f'  {key}: {about}')
    return 0


def check(code):
    base, said = read(ROOT / 'lang' / 'en.json'), lang.words(code)
    if not said:
        print(f'There is no language file for "{code}", or it is no valid JSON. language.py make {code} makes one.')
        return 1
    problems = [f'{key} is missing: {about}' for key, about in ABOUT.items() if not said.get(key)]
    empty = [key for key in base if key[0] != '@' and not said.get(key)]
    for key, value in said.items():
        if key[0] != '@' and value and sorted(set(PLACE.findall(key))) != sorted(set(PLACE.findall(value))):
            problems.append(f'The places in braces differ: {key!r} -> {value!r}')
    for name in base['@patterns']:
        part = (said.get('@patterns') or {}).get(name)
        if not part:
            problems.append(f'@patterns.{name} is empty. English: {base["@patterns"][name]}')
            continue
        try:
            re.compile(part)
        except re.error as error:
            problems.append(f'@patterns.{name} is no regular expression: {error}')
    problems += [f'Not translated: {key!r}' for key in empty[:20]] + ([f'... and {len(empty) - 20} more'] if len(empty) > 20 else [])
    print('\n'.join(problems) or f'{said["@name"]}: complete, {len(base) - len(ABOUT)} texts.')
    return int(bool(problems))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    known = {'make': make, 'check': check, 'collect': collect}
    if len(sys.argv) < 2 or sys.argv[1] not in known or (sys.argv[1] == 'collect') != (len(sys.argv) == 2) or len(sys.argv) == 3 and not re.fullmatch(r'[a-z]{2,3}(-[a-z0-9]{2,8})*', sys.argv[2]):
        raise SystemExit(__doc__)
    sys.exit(known[sys.argv[1]](*sys.argv[2:]))
