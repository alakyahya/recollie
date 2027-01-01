# Languages

Recollie speaks English and Turkish. Every other language is one JSON file, which an agent can write during the installation. No code changes.

## For the agent that installs Recollie

Run these in the install folder; `de` stands for the code of the person's language.

1. `.\.venv\Scripts\python.exe scripts\setup.py --who` lists the languages that are there. If the person's language is one of them, stop here.
2. `.\.venv\Scripts\python.exe scripts\language.py make de` writes `data\lang\de.json` with every text and an empty value for each.
3. Fill in every value. There are about 1,500 short texts; do them in parts and save after each part. Then the four keys with `@`.
4. `.\.venv\Scripts\python.exe scripts\language.py check de` names what is missing or broken. Repeat until it says `complete`.
5. `.\.venv\Scripts\python.exe scripts\setup.py --yes --language de` switches it on.

Translate the file yourself. Do not send it to a translation service.

After an update, run step 2 again: what is translated stays, and only new texts are empty. A text without a translation shows in English, so an unfinished file works.

## The file

```json
{
 "@name": "Deutsch",
 "@language": "German",
 "@locale": "de-DE",
 "@patterns": { "durable": "\\b(immer|nie|ab jetzt)\\b", "...": "..." },
 "Saved": "Gespeichert",
 "{n} message[s]": "{n} Nachricht[en]"
}
```

- **The key** is the English text. Never change it.
- **`{name}`** stands for a value. Every place in the key must be in the translation, at whatever position the language needs.
- **`[s]`, `[y|ies]`** follow the number before them: the part before `|` for one, the part after it for every other number. A language that does not need this leaves the brackets out: Turkish says `{n} mesaj`. A language with more than two forms uses the wording that is right most often.
- **`\n`** is a line break. Keep it.
- Names stay: Recollie, Claude, Codex, Antigravity, Ollama, MCP, commands and file names.

| Key | What it does |
|---|---|
| `@name` | The language in its own words, for the list of languages |
| `@language` | Its English name. The steward and the drawings are told to write in it. |
| `@locale` | Dates, numbers and lower case, for example `de-DE` |
| `@patterns` | How the language says certain things; see below |

## Tone

The interface talks to one person, simply and kindly, the way a friend would: informal where the language has a choice, short sentences, no exclamation marks. Buttons say what happens ("Save", "Take back"). The *steward* is the background helper that keeps the records in order; choose a word for somebody who looks after a house.

## Patterns

Recollie reads the person's own messages for things worth remembering, with regular expressions that ignore case. English and Turkish ones are always tried as well, so a missing pattern breaks nothing, but then fewer rules are found in the person's own language. Do not translate them word by word: write what people really type. The English ones are in `lang/en.json`.

| Pattern | Finds |
|---|---|
| `lasting` | A message that may hold a rule or decision: always, never, from now on, ask me first |
| `wish` | Any order or wish: should, must, use, keep, don't |
| `liking` | A preference: I like, I don't want |
| `durable` | Words that make a rule last: always, never, by default |
| `preference` | Words of a preference or rule |
| `prohibition` | Words that forbid: never, don't |
| `protective` | "Do not touch", "leave ... as it is" |
| `one_off` | An order for the moment: now, today, try it, fix this |
| `once` | "Just this time", "when you're done" |
| `later` | Work that is put off: later, another day, remind me to, still missing |
| `question` | A question without a question mark |
| `doubt` | Maybe, what do you think |
| `reply` | A short answer that says nothing alone: yes, ok, great |
| `specific` | Words that point at something: this file, that one |
| `greeting` | Hello, good morning |
| `filler` | Small words the search skips, in lower case and without accents |
| `months` | The names of the months |
| `task_spec`, `template` | How a pasted task or prompt begins: Task 1, Step 2 |
| `generated_voice` | How an agent writes about the person: "The user wants" |

## For contributors

A language that should come with Recollie goes into `lang/<code>.json`. When texts in the code change, run `python scripts/language.py collect`: it reads them out of the code into `lang/en.json` and names what `lang/tr.json` lacks. Texts in the code are written as `say('...')` with a plain string, in JavaScript and Python alike.

Values that are stored, such as the state of a record (`Geçerli`, `İncelemede`), are data from before Recollie had languages. They stay as they are, and `src/lib/labels.js` has the names people see.
