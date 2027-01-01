# Installing Recollie: instructions for an AI agent

You are reading this because your user asked you to install Recollie, a local memory that all their AI agents share. Follow the steps in order. Talk to the user in their own language.

## 1. Check

- Windows 10 or 11, macOS or Linux, 64-bit (Intel, AMD or ARM; on Windows ARM not tried). On anything else stop and say that Recollie does not support it. The macOS and Linux parts are new: tell the user so.
- You can run commands that use the network and write to the user's home folder. If you run in a sandbox, ask the user for that permission. Administrator rights are not needed; do not ask for them.

## 2. Get the program

This puts it into the folder `Recollie` in the user's home folder and changes nothing outside it yet.

Windows, in PowerShell:

```powershell
$file = Join-Path $env:TEMP 'recollie-install.ps1'
Invoke-WebRequest -UseBasicParsing https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 -OutFile $file
powershell -NoProfile -ExecutionPolicy Bypass -File $file -FilesOnly
```

macOS and Linux:

```sh
curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh -o /tmp/recollie-install.sh
sh /tmp/recollie-install.sh --files-only
```

If the user already unpacked the download or cloned the repository, run `install.ps1 -FilesOnly` or `./install.sh --files-only` in that folder instead. For another folder add `-Dir "C:\path"` or `--dir /path`.

The commands below run in the install folder. They are written for Windows; on macOS and Linux write `./.venv/bin/python scripts/setup.py` in place of `.\.venv\Scripts\python.exe scripts\setup.py`.

Look through this computer:

```powershell
Set-Location "$env:USERPROFILE\Recollie"
.\.venv\Scripts\python.exe scripts\setup.py --who
```

It looks where AI programs keep their files, changes nothing, and prints JSON:

- `agents`: agents whose conversations Recollie reads and that get the memory. `installed` says which are here.
- `others`: AI programs that are here and can get the memory, although their conversations cannot be read.
- `also_found`: AI programs that are here and that Recollie cannot connect.
- `assistants`: who could do the background work, with their models.
- `languages`: the languages of the interface.

If you see another AI program on this computer that the list misses, mention it as well.

## 3. Ask the user

Ask these together, in one message. Suggest the defaults, and do not guess the answers to the third and fourth.

1. **Language.** Which language should the interface have? Default: the one you are talking in. Any language works; see step 4.
2. **Agents.** Say everything that `--who` found, by name, and ask which of it Recollie may use. For `agents` it reads the conversations and connects the memory. For `others` it only connects the memory. For `also_found` say that nothing can be done yet. The user chooses, and may leave out any of them. Default: all of `agents`, none of `others`. Settings files are backed up and then changed.
3. **Passwords and keys.** May passwords and keys that stand in their conversations be saved in the memory? `hide` cuts them out before anything is saved, `keep` leaves them in, readable for every connected agent. Recommend `hide`. This can be changed later in the settings; what was cut out until then does not come back by itself.
4. **Background work.** Who should do it: Claude, Codex, Antigravity, Ollama, or nobody? There are three kinds, and each can have somebody else:
   - `projects`: finds the user's projects in the conversations
   - `steward`: keeps the records in order, notices decisions that contradict each other, keeps the task board up to date after the conversations, checks which records in the atlas really belong together, and writes the few sentences of the weekly page
   - `drawing`: draws a picture for every day of the calendar, and covers for projects that have no picture of their own

   Say that parts of their conversations go to whoever is chosen and count towards their plan there, and that only Ollama's local models stay on the computer. Small local models sort badly and can hardly draw. Recollie works without all this. Default: nobody.
5. **Start.** Should it start when they sign in to the computer? Default: yes.

If the user had Recollie on another computer, tell them that they can open the backup of it on the first page after the installation.

Do not ask for a folder. Conversations are found without one. If the user wants files in the search as well, take the folders they name.

## 4. Another language

If the user's language is not in the list, translate it now. [docs/LANGUAGES.md](docs/LANGUAGES.md) says how: one command makes a file with every text, you fill it in, another command checks it. It is about 1,500 short texts, so tell the user that this takes a while. If they would rather start at once, install in English and translate afterwards.

## 5. The chosen assistants

For each assistant that was chosen for the background work and that `--who` shows as not installed, tell the user which command will run (`install` in the output of `--who`) and ask for a yes. Then:

```powershell
.\.venv\Scripts\python.exe scripts\setup.py --install codex
```

If it is not `ready`, open its sign-in. A window opens, and the user signs in there or in the browser. Never ask for a password or a key, and do not type one:

```powershell
.\.venv\Scripts\python.exe scripts\setup.py --sign-in codex
```

An Ollama that was chosen for the background work also needs a model, for example `ollama pull qwen3:8b` (about 5 GB; ask first).

If Ollama is installed, whatever it was chosen for, offer the search by meaning: add `--meaning yes` to the command below, which fetches `embeddinggemma` (about 620 MB; ask first). With it the memory also finds records that say the same in other words. Nothing leaves the computer, and Recollie notices the model by itself.

## 6. Set it up

```powershell
.\.venv\Scripts\python.exe scripts\setup.py --yes --language en --agents claude,codex --others none --secrets hide --ai projects=claude,steward=claude,drawing=codex --autostart yes
```

| Option | Values |
|---|---|
| `--language` | A code from `--who`, or the one you made |
| `--agents` | `all`, `none`, or a list of `claude`, `codex`, `antigravity`, `cursor`, `copilot`, `opencode`, `ollama`, `hermes` |
| `--others` | `none`, or a list of `claude-desktop`, `windsurf`, `cline`, `roo`, `kiro`, `qwen`, `lmstudio` |
| `--secrets` | `hide` or `keep`: the answer to question 3 |
| `--ai` | One name for everything (`claude`), or `projects=...,steward=...,drawing=...`. Names: `claude`, `codex`, `antigravity`, `ollama`, `none`. A model can follow a colon: `ollama:qwen3:8b` |
| `--name` | What the interface calls the user |
| `--folders` | `none`, or folders separated by semicolons |
| `--autostart` | `yes`, `no` |
| `--meaning` | `yes` fetches the small model for the search by meaning and needs Ollama; `no` |
| `--port` | Only if 8790 is taken |

What you leave out keeps its value on an existing install. On a new one it gets the default from step 3.

## 7. Verify

```powershell
.\.venv\Scripts\python.exe scripts\setup.py --check
```

It prints JSON. The install is good when `ok` is `true`, the chosen agents are `connected`, and `ready` is `true` for each kind of work that somebody was chosen for. Otherwise read `problems`, and the end of `data\service.log`. Do not tell the user that it works before you have seen `"ok": true`.

## 8. Tell the user

- The address: the `page` value from the check. It is also among the programs of the computer as **Recollie**.
- Which agents were connected, and that open agents, you included, have to be restarted before they see the memory tools.
- The memory also looks at each message by itself and adds a record when one clearly fits; a new session begins with where the project stands. This works in Claude Code, Codex, Cursor, Copilot, Antigravity, Hermes and OpenCode 1. Two of them run such a hook only after the user approves it: Codex with `/hooks` in the terminal or **Settings > Hooks** in the app, Hermes with the question it asks by itself. If the result for an agent says that the memory comes only when the agent asks, tell the user that. **Settings → Bring the memory by itself** turns it off.
- How often the background work runs is chosen in **Settings**. Recollie says when there is a new version; `scripts\setup.py --back` returns to the one before.
- Who does which background work, and that all of this can be changed under **Settings**. Claude can also work with an API key; the user enters it there.
- What fills by itself once somebody does the background work: the projects, the task board (**All tasks**), the connections in the **Atlas** and the covers of the projects. What the user changes there by hand is kept.
- That the first reading of their history can take a few minutes.
- That single projects, folders and conversations can be kept out under **Settings → Privacy**, and that an encrypted backup for another computer is made there, too. A copy of the memory is made every day by itself and the last five are kept; they are not encrypted, and they can go to another disk in **Settings → Your data**.
- That `uninstall.bat` (`./uninstall.sh` on macOS and Linux) in the install folder takes everything out of their agents again.

## Rules

- Do not edit agent settings by hand. `scripts\connect.py` does it, with a backup, and `scripts\connect.py --remove` undoes it.
- Do not start the background work for the user without their answer to question 4, and do not choose `keep` for passwords without their answer to question 3.
