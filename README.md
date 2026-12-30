<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-on-dark.svg">
    <img src="assets/logo.svg" alt="Recollie" width="440">
  </picture>
</p>

<p align="center"><strong>One good dog for all your agents.</strong></p>

<p align="center">
  Shared, local memory for Claude Code, Codex, Cursor, Copilot, Antigravity, OpenCode, Hermes and Ollama.<br>
  Tell one agent. The others know.
</p>

<p align="center"><a href="https://alakyahya.github.io/recollie/"><strong>Look around in the example</strong></a>, nothing to install</p>

<p align="center">English · <a href="README.tr.md">Türkçe</a></p>

---

You explain a decision to Claude Code. An hour later Codex asks you about it again. Recollie fixes that.

It reads the conversation history your agents already keep on your computer, picks out the decisions, rules and preferences that last, and hands the relevant ones to whichever agent starts working next. Every record points back to the message it came from.

It is also a place for you: a searchable archive of everything you said to any agent, a board for each project, and a calendar in which every day gets its own drawing.

## What it does

- **One memory, many agents.** Agents connect over [MCP](https://modelcontextprotocol.io) or a small command line tool.
- **Small answers.** By default a context answer stays within about 1,800 estimated tokens, so it does not flood the agent's window.
- **Evidence, not guesses.** An agent can only save a record by quoting the exact message behind it. Unclear ones wait for review.
- **Your words count.** What a script, a scheduled job or another agent wrote is not treated as your decision.
- **Finds your projects.** Conversations are sorted into projects by what they are about, not by the folder they happened in. Each has a cover: the usual one, your own words, a drawing made for it, or a picture or GIF of yours.
- **Shows what each agent knows.** See the memory through the eyes of one agent, and correct what is wrong.
- **Leaves out what you want.** A project, a folder or a single conversation can be kept out. Passwords and keys are cut out before anything is saved, unless you decide otherwise.
- **Moves with you.** One encrypted backup file brings everything to another computer.
- **Undo.** Whatever the automatic steps decide about your records can be reviewed and undone.
- **Your language.** The interface comes in English and Turkish. Any other language is one file that your agent can write during the installation.
- **No lock-in.** Take your records along as Markdown files, one page for each project.

## Your data stays with you

Conversations, records and indexes live in SQLite files on your computer, and the service only answers requests from that same computer.

Three kinds of background work are optional: finding your projects, keeping the records in order, and the daily drawing. You choose who does each of them, and only the one you choose gets excerpts of your conversations for it:

| Who | How it is reached | Where your words go |
|---|---|---|
| Claude | Your Claude Code session, or an API key as an extra | Anthropic |
| Codex | Your Codex session | OpenAI |
| Antigravity | Your Antigravity session | Google |
| Ollama | A model on your computer | Nowhere, unless you pick one of its cloud models |
| Nobody | | The memory works without this |

When the one you chose cannot be reached, the work waits. Nobody else steps in. Change your mind at any time under **Settings**. Small local models sort less well and can hardly draw.

## Install

You need Windows 10 or 11, macOS or Linux, all 64-bit. You do not need Python, Node or administrator rights. Recollie is made and used on Windows; the macOS and Linux parts are new and have not been tried on many computers, so please [report](https://github.com/alakyahya/recollie/issues) what does not work.

**Let your agent do it.** Say this to Claude Code, Codex or any agent that can run commands:

```text
Read https://github.com/alakyahya/recollie/blob/main/AGENT-INSTALL.md and install Recollie on this computer.
```

It looks at what is on your computer, tells you what it found, and asks which agents to connect, whether passwords and keys may be kept, and who should do the background work. If your language is missing, it translates the interface first. If a program you chose is missing, it offers to install it and opens the sign-in.

**Or one command.** Answer the same questions in the terminal. On Windows, in PowerShell:

```powershell
irm https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 | iex
```

On macOS and Linux:

```sh
curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh | sh
```

**Or by hand.** Download `recollie.zip` from the [releases](https://github.com/alakyahya/recollie/releases), unpack it and double-click `install.bat`. On macOS and Linux take `recollie.tar.gz` and run `./install.sh`.

Everything goes into one folder, `Recollie` in your home folder. You do not have to choose a folder for your work: conversations are found where your agents keep them. The installer connects the agents you name, starts the service and checks that it works. Agent settings are backed up before they change. The first run reads your existing history, which can take a few minutes.

| You want to | Do this |
|---|---|
| Open it | **Recollie** in the Start menu or among your programs, or <http://127.0.0.1:8790> |
| Update | Run the same command again. Records, settings and connections stay. |
| Change your answers | **Settings**, or `install.bat` |
| Take everything to another computer | The encrypted backup in **Settings** |
| Add a language | [docs/LANGUAGES.md](docs/LANGUAGES.md) |
| Start, stop | `start.bat`, `stop.bat`; on macOS and Linux `./start.sh`, `./stop.sh` |
| Check that it works | `.\.venv\Scripts\python.exe scripts\setup.py --check` |
| Connect or disconnect agents | `.\.venv\Scripts\python.exe scripts\connect.py`, with `--remove` to disconnect |
| Uninstall | `uninstall.bat`, or `./uninstall.sh`. Your records stay until you delete the folder. |

Ollama conversations are collected too. Any other agent that can run a command can ask for context:

```powershell
.\.venv\Scripts\python.exe scripts\memory_cli.py context "project and task"
```

### Tools the agents get

| Tool | Use |
|---|---|
| `memory_context` | Relevant records for a task |
| `memory_session_open`, `memory_session_close` | The same, tied to a session, with open tasks |
| `memory_note` | One record with its source |
| `memory_find_evidence` | Find the exact message behind a quote |
| `memory_record` | Save a decision with its evidence |
| `memory_source` | A few messages around a source |
| `memory_history_search` | Search old conversations |
| `memory_status`, `memory_refresh` | Check the collector, or ask it to look again |

## How it works

```text
agent histories  ->  collector  ->  archive and search index
                                          |
                                 candidates found in your messages
                                          |
                                 sorting, then your review if unclear
                                          |
any agent  <-  MCP or command line  <-  approved records
```

The service is written in Python (FastAPI, SQLite with full-text search). The interface uses React 19 and is built with esbuild.

## Development

A git checkout builds the interface itself, so it needs [Node.js 20+](https://nodejs.org/). `install.bat` does the rest.

```powershell
pnpm install
pnpm build
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -p "test_*.py"
```

`python demo/make.py` makes the example in `release/demo` from an invented story. `pnpm start` runs the service in the current window. `python scripts/package.py` makes the release archive.

Recollie was called GabiOS before version 3. An old install keeps its data, and its `GABIOS_` variables go on working. The folder with Markdown pages for Obsidian is no longer written or read; the records themselves are in the database.

## License

[MIT](LICENSE)
