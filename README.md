<p align="center">
  <a href="https://alakyahya.github.io/recollie/?lang=en"><img src="assets/readme/banner.gif" width="100%" alt="Recollie. Tell Claude Code, Codex knows. One good dog for all your agents."></a>
</p>

<h3 align="center">
  <a href="https://alakyahya.github.io/recollie/?lang=en">Try the example</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="https://github.com/alakyahya/recollie/releases/latest">Download</a> &nbsp;·&nbsp;
  <a href="README.tr.md">Türkçe</a>
</h3>

<p align="center">
  <a href="https://github.com/alakyahya/recollie/releases/latest"><img alt="Newest release" src="https://img.shields.io/github/v/release/alakyahya/recollie?label=release&style=flat-square&labelColor=10201a&color=12b76a"></a>
  <img alt="Windows, macOS, Linux" src="https://img.shields.io/static/v1?label=runs%20on&message=Windows%20%C2%B7%20macOS%20%C2%B7%20Linux&style=flat-square&labelColor=10201a&color=12b76a">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/static/v1?label=license&message=MIT&style=flat-square&labelColor=10201a&color=12b76a"></a>
  <a href="https://glama.ai/mcp/servers/alakyahya/recollie"><img alt="Recollie on Glama" src="https://glama.ai/mcp/servers/alakyahya/recollie/badges/score.svg"></a>
  <a href="https://www.tensorblock.co/mcp/servers/github-alakyahya-recollie-d046f7fb"><img src="https://mcp-index.tensorblock.co/v1/servers/github-alakyahya-recollie-d046f7fb/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
</p>

<p align="center">Shared, local memory for Claude Code, Codex, Cursor, Copilot, Antigravity, OpenCode, Hermes and Ollama.</p>

---

**Your AI agents stop asking what you already told another one.**

Recollie is one memory for Claude Code, Codex, Cursor and your other agents. It reads the conversations they already keep on your computer, so it starts with your past decisions, not from zero.

Every record quotes the message it came from, so an agent's guess does not pass for your decision. It all lives in files on your computer, and you can see what each agent knows.

It is also a place for you: a searchable archive of everything you said to any agent, a board for each project, and a calendar in which every day gets its own drawing.

## See it

**Look through the eyes of each agent.** What was Codex given, what does Claude not know yet, and which message did it come from? Correct what is wrong, or teach all of them something at once.

<p align="center"><img src="assets/readme/memory.gif" width="100%" alt="The memory page: choosing Codex and then Claude shows what each of them was given; a record opens with the sentence it came from"></p>

**Find it again.** One search goes through decisions, conversations, projects, tasks and files, whichever agent you said it to.

<p align="center"><img src="assets/readme/search.gif" width="100%" alt="Typing the word account finds the decision, the conversation, the project and the task"></p>

**Every day gets its own drawing.** The calendar shows what you worked on and what was learned from it.

<p align="center"><img src="assets/readme/history.gif" width="100%" alt="The calendar: clicking on days with small drawings, then opening one of them"></p>

<p align="center"><sub>The person and the projects in these pictures are invented. <a href="https://alakyahya.github.io/recollie/?lang=en">Walk around in the same example</a>, nothing to install.</sub></p>

## What it does

- **One memory, many agents.** Agents connect over [MCP](https://modelcontextprotocol.io) or a small command line tool.
- **Small answers.** By default a context answer stays within about 1,800 estimated tokens, so it does not flood the agent's window.
- **Finds what you mean.** With a small model on your computer, a question about "authorization" also finds the decision about user rights. [Turn it on](#search-by-meaning) if you use Ollama.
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
.\.venv\Scripts\python.exe scripts\memory_cli.py context --project "project" "task"
```

Without `--project`, a project named in the question is used. If it names none, or more than one, all projects are searched.

### Search by meaning

Records are found by their words. If [Ollama](https://ollama.com) runs on your computer, they can be found by their meaning as well:

```sh
ollama pull embeddinggemma
```

That is all; Recollie notices the model (about 620 MB) by itself. It runs on the processor, not on the graphics card, and your records and questions stay on your computer. Without it the search goes on by words. To have Recollie start Ollama when it is not running, write `"meaning": true` into `data/settings.json`; `false` turns the search by meaning off.

### Check a download

The installers compare the download of Recollie with its SHA-256 sum before they unpack it. From version 3.1.0 on, the release files are also signed where they are built. With the [GitHub command line](https://cli.github.com) you can check that a file really comes from this repository:

```sh
gh attestation verify recollie.zip --repo alakyahya/recollie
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

`python demo/make.py` makes the example in `release/demo` from an invented story, and `node demo/readme.mjs` films the pictures of this page in it. `pnpm start` runs the service in the current window. `python scripts/package.py` makes the release archives with their sums, and `sh tests/from_web.sh <folder>` installs them the way a download is installed.

Recollie was called GabiOS before version 3. An old install keeps its data, and its `GABIOS_` variables go on working. The folder with Markdown pages for Obsidian is no longer written or read; the records themselves are in the database.

## License

[MIT](LICENSE)
