"""The two agents of the README: what was told to Codex reaches Claude Code. Writes demo/agents.json, from which readme.mjs films the picture.

    python demo/agents.py        needs Claude Code, signed in, and Ollama with embeddinggemma; it asks it the same question with and without the memory

The person is invented. The answers are what Claude really said, and the line in between is what Recollie really handed over: the
records of the story are put into a memory made for this, and Store.recall() decides by itself what fits, as it does for the hook.
"""
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'demo')]
import story as english  # noqa: E402
import story_tr as turkish  # noqa: E402
from backend import ai, options  # noqa: E402
from backend.core import Store  # noqa: E402
from backend.meaning import Meaning  # noqa: E402
from backend.sources import conversation, turn  # noqa: E402

ASKED = {'en': 'Build the form for correcting a moth name. Should volunteers create an account first?',
         'tr': 'Güve adını düzeltme formunu yapalım. Gönüllülerden üyelik isteyelim mi?'}
SYSTEM = {'en': 'You are the coding agent of this person. Answer in one or two short sentences, 30 words at most, in English. No lists.',
          'tr': 'Bu kişinin kodlama ajanısın. Bir iki kısa cümleyle, en fazla 30 kelimeyle, Türkçe cevap ver. Liste yapma.'}


def remembered(story, asked):
    """What the hook hands to Claude Code for this message, in a folder where conversations about the project were held before."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        store = Store(Path(folder))
        for title, card in story.PROJECTS.items():
            store.put_note({'title': title, 'body': card['purpose'], 'project': title, 'entity_type': 'project', 'kind': 'Proje', 'status': 'Geçerli', 'properties': card}, actor='user')
        for n, (days, hour, agent, project, title, words) in enumerate(story.TALKS):
            agent = agent if n else 'Codex'  # this is the conversation the picture shows
            at = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
            turns = [turn('user' if i % 2 == 0 else 'assistant', text, at) for i, text in enumerate(words)]
            store.capture({**conversation(agent, f's{n}', turns, f'{n}.jsonl', title=title, cwd=story.HOME + project.replace(' ', ''), created=at), 'project': project})
        for n, (project, kind, title, quote, status) in enumerate(story.RECORDS):
            store.put_note({'title': title, 'body': quote, 'project': project, 'kind': kind, 'status': status, 'quote': quote, 'source': 'Codex'}, actor='Codex')
        store.db.commit()
        store.changed('conversations', 'projects', 'notes')
        store.meaning = Meaning(store)
        store.meaning.tend()
        told = store.recall(asked, story.HOME + story.TALKS[0][3].replace(' ', ''), 'Claude Code', 'new')
        store.close()
    return told


def main():
    options.load = lambda: {}  # the answers must not depend on the choices of whoever runs this
    made = {}
    if '--memory' in sys.argv:  # only what the memory says, without asking anybody
        print(remembered(english, ASKED['en']), remembered(turkish, ASKED['tr']), sep='\n')
        return
    for language, story in (('en', english), ('tr', turkish)):
        first, asked, system = story.TALKS[0][5][0], ASKED[language], SYSTEM[language]
        told = remembered(story, asked)
        if not told:
            sys.exit(f'{language}: the memory says nothing to this')
        line = next(line for line in told.splitlines() if line.startswith('- '))
        made[language] = {'first': first, 'asked': asked, 'record': line[2:line.index(' [')],
                          'without': ai.ask_claude(asked, system, None, 'low', 180, 2000)[0].strip(), 'with': ai.ask_claude(f'{told}\n\n{asked}', system, None, 'low', 180, 2000)[0].strip()}
        print(told, json.dumps(made[language], ensure_ascii=False, indent=1), sep='\n', flush=True)
    (ROOT / 'demo' / 'agents.json').write_text(json.dumps(made, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
