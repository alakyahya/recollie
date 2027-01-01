<p align="center">
  <a href="https://alakyahya.github.io/recollie/?lang=en"><img src="assets/readme/banner.gif" width="100%" alt="Recollie. Tell Claude Code, Codex knows. One good dog for all your agents."></a>
</p>

<h3 align="center">
  <a href="https://alakyahya.github.io/recollie/?lang=en">Try the example</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#first-5-minutes">First 5 minutes</a> &nbsp;·&nbsp;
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

<p align="center"><img src="assets/readme/agents.gif" width="100%" alt="The person tells Codex that volunteers need no account. Recollie keeps the sentence. Days later Claude Code is asked about it, Recollie hands the record over, and Claude answers that no account is needed."></p>

<p align="center"><sub>The person and the message to Codex are invented. The record Recollie hands over and Claude's answer are real output: <a href="demo/agents.py">demo/agents.py</a>.</sub></p>

## Contents

| Start | The pages | In the background | Look it up |
|---|---|---|---|
| [Why Recollie?](#why-recollie) | [Menu and dog](#menu-and-dog) | [How the memory fills](#how-the-memory-fills) | [All settings](#settings) |
| [Install](#install) | [Now](#now) | [What an agent gets](#what-an-agent-gets) | [Everyday use](#everyday-use) |
| [First 5 minutes](#first-5-minutes) | [All tasks](#all-tasks) | [The steward](#the-steward) | [Tools the agents get](#tools-the-agents-get) |
| [We measured it](#we-measured-it) | [Memory](#memory) | [The daily drawing](#the-daily-drawing) | [Command line](#command-line) |
| [Your data stays with you](#your-data-stays-with-you) | [Atlas](#atlas) | [Copies and backups](#copies-and-backups) | [Files and folders](#files-and-folders) |
| [Agents](#agents) | [History](#history), [Day](#one-day), [Week](#the-week) | [Search by meaning](#search-by-meaning) | [Limits](#limits) |
| | [Projects](#projects), [Covers](#covers) | [How it works](#how-it-works) | [Troubleshooting](#troubleshooting) |
| | [Conversations](#all-conversations), [Files](#files-and-archive) | [Development](#development) | [Questions and answers](#questions-and-answers) |
| | [Search everything](#search-everything) | | [Check a download](#check-a-download) |

## Why Recollie?

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-source.gif" width="100%" alt="The dog holds up a card; a dotted line leads to the message it came from">
      <h3>It brings the source along</h3>
      <p>Every record quotes the message it came from. An agent's guess does not pass for your decision, and unclear ones wait for your review.</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-agents.gif" width="100%" alt="The dog watches a ball go round between three computers">
      <h3>You change agents, it stays</h3>
      <p>Codex on Monday, Claude Code on Thursday, Cursor in between. All of them ask the same memory, and you see what each one knows.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-quiet.gif" width="100%" alt="The dog sleeps in front of closed drawers">
      <h3>It knows when to be quiet</h3>
      <p>It looks at every message and hands the agent a record only when one clearly fits. Otherwise it adds nothing. <a href="#what-works-in-which-agent">In which agents</a></p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-home.gif" width="100%" alt="The dog sits at the door of a house with the records inside">
      <h3>It guards your house</h3>
      <p>Records and conversations live in files on your computer. No account, no cloud of ours. <a href="#your-data-stays-with-you">What goes where</a></p>
    </td>
  </tr>
</table>

It does not start from zero either: Recollie reads the conversations your agents already keep on this computer, and finds your projects and past decisions in them.

## Install

You need Windows 10 or 11, macOS or Linux, all 64-bit. You do not need Python, Node or administrator rights. Recollie is made and used on Windows; the macOS and Linux parts are new and have not been tried on many computers, so please [report](https://github.com/alakyahya/recollie/issues) what does not work.

**Let your agent do it.** Say this to Claude Code, Codex or any agent that can run commands:

```text
Read https://github.com/alakyahya/recollie/blob/main/AGENT-INSTALL.md and install Recollie on this computer.
```

It looks at what is on your computer, tells you what it found, and asks which agents to connect, whether passwords and keys may be kept, and who should do the background work. If your language is missing, it translates the interface first. If a program you chose is missing, it offers to install it and opens the sign-in.

<details>
<summary><b>Install it yourself, with one command or by hand</b></summary>

**One command.** Answer the same questions in the terminal. On Windows, in PowerShell:

```powershell
irm https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 | iex
```

On macOS and Linux:

```sh
curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh | sh
```

**Or by hand.** Download `recollie.zip` from the [releases](https://github.com/alakyahya/recollie/releases), unpack it and double-click `install.bat`. On macOS and Linux take `recollie.tar.gz` and run `./install.sh`.

Everything goes into one folder, `Recollie` in your home folder. You do not have to choose a folder for your work: conversations are found where your agents keep them. The installer connects the agents you name, starts the service and checks that it works. Agent settings are backed up before they change. The first run reads your existing history, which can take a few minutes.

</details>

**Codex and Hermes ask once.** They run a new hook only after you approve it. In Codex type `/hooks` in the terminal, or open **Settings > Hooks** in the app, and approve the two of Recollie; Hermes asks by itself with the first message. Conversations that were open during the installation get the memory after a restart.

## First 5 minutes

| Step | Do this |
|---|---|
| **Look around** | Open <http://127.0.0.1:8790>. Your old conversations are being read; projects and records appear by and by. |
| **Tell one agent** | "We never release on a Friday, nobody is there at the weekend to help. Remember this for the project." |
| **Ask another one** | In a new conversation about the same project: "Can we release this on Friday?" |
| **Ask for the source** | "Where do you know that from? Show me the message." |
| **Look through its eyes** | In **Memory**, choose an agent and see what it was given. Correct what is wrong. |

If the other agent does not know it, say "Ask Recollie about this project". If that does not help either, `setup.py --check` says what is missing.

## We measured it

<p align="center"><img src="assets/readme/numbers.gif" width="100%" alt="80 percent: the right record is among the first three. 94 percent: says nothing when nothing fits. 47 milliseconds to look through 732 records."></p>

The questions are not ours: they come from the public search exam of [avenoxbeyin](https://github.com/avenoxai/avenoxbeyin), another memory for agents, 160 questions in its last set. Thank you, [Avenox](https://github.com/avenoxai), for making it public.

<details>
<summary><b>All the numbers, also the less good ones</b></summary>

| | Small model | Words only |
|---|---|---|
| The right record comes first | 74% | 70% |
| The right record is among the first three | 80% | 79% |
| It comes by itself, without the agent asking | 58% | 41% |
| It stays quiet when nothing is needed | 94% | 96% |

- The first two rows are what an agent gets when it asks. Such an answer always brings the nearest records, and says so when it is not sure.
- The last two rows are what Recollie adds to a message by itself. It prefers to be quiet, so it also misses records the agent would have to ask for.
- The threshold was chosen with the two other sets of the exam. There it stays quiet in 95% and 72% of the messages that need nothing; those are everyday commands, general questions and questions about things the memory does not hold.
- In the exam, an old decision can stand above the new one that contradicts it. So the later one is brought along: in the 120 questions of the exam about changed facts, the valid record comes by itself in 82% of the cases (73% without that). In everyday use the steward looks for such pairs and settles them; the exam does not measure that.
- One computer with Windows, median time, January 2027.

</details>

## The pages

The interface runs in your browser at <http://127.0.0.1:8790>. The person and the projects in these pictures are invented. [Walk around in the example](https://alakyahya.github.io/recollie/?lang=en), nothing to install.

A record, a task or a file opens in a panel beside the page, so you do not lose your place. `Esc` closes it. Most changes show an **Undo** right after you make them.

### Menu and dog

<p align="center"><img src="assets/readme/play.gif" width="100%" alt="The dog in the logo is clicked five times and answers differently, among others it catches a ball and tilts its head with a Hm?"></p>

**Every area has its own entry.** Now, All tasks, Memory, Atlas, History, All conversations, Files and archive. The number beside **Memory** counts the records that wait for your answer.

**Your projects stand below.** Up to nine of the latest are shown, as many as fit, because the menu never scrolls. A project with a picture as its cover shows it behind its name. The project you have open is always there, **+** adds one, and a link leads to all of them.

**The dog holds a board with the logos of your connected agents.** A click on it shows what each of them did with the memory. Above it you see when conversations are still being read, or when the connection to the service is lost. On a phone the menu becomes a bar at the bottom.

**The dog in the logo answers clicks.** It jumps, winks, shakes itself, catches a ball, tilts its head or is happy, and its eyes follow the pointer. Five quick clicks give a jump with a full turn. In its two styles with one colour, **Plain and dark** and **White lines**, it only jumps and turns. The icon of the browser tab shows the same dog. If your computer asks for reduced motion, or after **Stop the motion** beside a drawing, the dog keeps still.

### Now

<p align="center"><img src="assets/readme/question.gif" width="100%" alt="The start page: the dog asks which of two decisions that do not go together holds; one button answers it"></p>

**Go on where you stopped.** The large card shows the project you talked about last, that conversation, and the next step or what is in the way. The button **Go on with Claude**, or with another agent, opens Claude Code, Codex or Antigravity in its own window, in the folder of the project and already briefed. **Copy for another** gives you the same text for any other agent.

**The dog brings one thing at a time.**

- **Which of these holds?** Two decisions do not go together, and the steward could not tell which one counts. Answer *The later one*, *The earlier one* or *Both*. After *Both* the pair is not asked about again.
- **Should your agents remember this?** A sentence of yours may be a lasting rule. Answer *Only in* that project, *In every project* or *No*.
- **Nothing to ask?** Then it says how often it reminded your agents in the last seven days. Early in the week it points to the week that is over.

**Learned today** lists the new records, each with **Take out**. Below are your other projects with their next step, and your last conversations.

**The first visit** is a welcome in three steps. First you look at the projects it found: rename one, take one out, or choose who reads your conversations. You can also open a backup there. Then you say of up to five records whether it understood you. At the end stand a question to try and the buttons that open an agent. Light or dark can be chosen at the top the whole time.

### All tasks

<p align="center"><img src="assets/readme/tasks.gif" width="100%" alt="The task board with the columns To do, In progress, Blocked and Done; then a task opens, with a link to the place where it was said"></p>

**The board keeps itself.** After new conversations the steward reads what you asked for and how the agent's last answer ended. It adds tasks, moves them and finishes them, in four columns: **To do**, **In progress**, **Blocked** (with what blocks it) and **Done**.

**Work you put off lands there, too.** In the picture, "We do the list later, the rye comes first" became the task "Make a list of topics for eight Fridays".

**Every task knows where it came from.** Open one and choose **Show where it was said** to read the conversation. It keeps up to six such places.

**How it decides**

- The first look goes back 21 days. Later it reads only what is new.
- It adds no more once a project has twelve open tasks.
- A task gets high priority only if you said so.
- A task it kept in **In progress** goes back to **To do** when nobody spoke of it for two weeks.
- A card shows when the work was last spoken of, or when you last changed it yourself.

**Your hand counts more.** A task you moved stays there until a newer conversation tells otherwise. One you archived does not come back. Every step of the steward stands in its log with the reason and an **Undo**, and what you undid is left alone.

**What you can do:** drag a card to another column or choose the column on the card, add a task yourself, show one project only, and set title, project, priority, date, blocker and note. **Bring it up to date** starts a look at once. The page says when the last one was and when the next one comes.

Without an AI for the background work the board does not fill itself. Your own tasks work all the same.

### Memory

<p align="center"><img src="assets/readme/memory.gif" width="100%" alt="The memory page: choosing Codex and then Claude shows what each of them was given; a record opens with the sentence it came from"></p>

**What your agents know, in groups.** What holds in every project comes first, then one group for each project.

**Look through the eyes of one agent.** Choose Codex or Claude and see which records it was given and when, and which it has not had yet.

**Teach all of them at once.** Write a sentence such as "Write comments in English" in the field at the top. It becomes a rule for every project.

**Open a record** to see the quote it rests on and who received it. From there you can go to the conversation, change where it holds, correct it or forget it.

#### Questions

Here are the records Recollie would not decide alone, the likeliest first. You can approve, edit or leave out each one, choose its kind and read it in its context. The keys `J` and `K` or the arrows move, `A` approves, `R` leaves out, `E` edits. What was sorted automatically is listed with its reason and can be undone.

#### Records

This is the full list, with a search and filters for project, state and kind. Kinds are Decision, Preference, Rule, Plan, Result, Blocker and Note. You can also see only what is pinned, or what is archived, was replaced by a newer record or left out. Choose the order, and show it as a list or a table. You write a record of your own with **New record** in [Search everything](#search-everything), or from a message in a conversation.

A single record has four tabs:

| Tab | What is in it |
|---|---|
| **Content** | The text, what it is connected with, and the latest times it came by itself, each with its trace and **Did not fit** |
| **Evidence** | The message it came from |
| **Relations** | Links you set by hand, such as Supports, Contradicts, Replaces or Depends on, and those found by itself |
| **Versions** | Every change with the difference, and **Go back to this version**. The newest 100 are kept. |

You can pin, edit and archive a record, take an approval back, and see the record in the atlas.

#### By itself

Did the memory help? This page shows the last seven days: how often Recollie reminded an agent, how many records it handed over, how many left a trace in the answer and how many did not fit.

- A trace means that the answer holds at least two words, or a number, that stand in the record but not in your message. It is a sign, not a proof.
- **Did not fit** makes that record wait for a clearer match next time. If you say it more than once within a month, Recollie grows a little more careful with every record.
- A record that came four times without a trace is held back as well.
- Nothing is deleted by this. An agent that asks still finds the record.

### Atlas

<p align="center"><img src="assets/readme/atlas.gif" width="100%" alt="The atlas: pointing at a record lights up its neighbours, a click opens it with its connections, and then the map grows day by day from November to January"></p>

**Your memory as a map.** Every project is a named point, and its records stand around it. Threads join records that belong together, also across projects. That way you see that the same rule already stands somewhere else.

**An AI read the connections.** Recollie first picks pairs that sound alike, by meaning or by rare words they share. The steward then reads each pair and keeps only what really belongs together, with a short reason.

| Thread | Meaning |
|---|---|
| Strong | The same rule stands in both places. A record that replaces another has the same colour. |
| Thin | The two belong together, or one speaks about the other project |
| Green | One supports the other |
| Red | They contradict each other |
| Dashed | They sound alike, nobody checked it yet |

Hollow points are records that are not approved.

**What you can do in it**

- Point at a record to light up its neighbours. Click it to read it, with **What it is connected with** and the reasons.
- Click a project to see how many records it has and which projects it has most in common with, and to open its page.
- **This connection is wrong** takes a thread out for good. **Undo** brings it back.
- Search, and press `Enter` to go to the hit.
- Colour the points by project, agent or kind. Hide projects, unapproved records or records without a connection.
- Change the size of the points, the thickness and length of the threads and the room between them. **As it was** sets them back.
- Drag points, pan and zoom. The arrow keys pan, `+` and `-` zoom, `0` shows everything.
- **Watch the memory grow** plays it from the first day to today in 14 seconds.
- **Show it as a table** lists the same connections as text.

The map holds the newest 1,000 records. Without an AI for the background work you see guesses and the relations you set yourself.

### History

<p align="center"><img src="assets/readme/history.gif" width="100%" alt="The calendar: clicking on days with small drawings, then opening one of them"></p>

**Every day gets its own drawing.** The month shows a small moving drawing for each day you worked, if you chose an AI that [draws them](#the-daily-drawing). They play once when the month opens, and again when you point at one. Beside the month stands the day you chose, with its conversations and what was learned. You can show one project only, and jump to any month of the year.

#### One day

- **The drawing**, with its title, its mood, its colours and who drew it. **Draw it again** makes a new one, **Stop the motion** keeps it still. In full screen the arrow keys go from day to day.
- **What was worked on**, project by project.
- **Decisions** of that day, each with its source.
- **Messages** of you and the agents, one after the other. Each one leads to its conversation.
- **Tasks**: what is open, what was finished that day, and a field to add one.
- **Note of the day**, with a mood if you like. `Ctrl Enter` saves it.
- **A cover of your own**, a photo or a screenshot as PNG, JPEG or WebP, up to 8 MB.

#### The week

<p align="center"><img src="assets/readme/week.gif" width="100%" alt="The page of the week: the drawings of seven days, the numbers, and for each project what was done, decided and left open"></p>

One page brings together the seven drawings, the numbers, and for every project what was done, decided, left open and what is in the way. The numbers are counted from your conversations, records and tasks, without an AI. Finished are the tasks that you or the steward moved to **Done** that week; what was written on the board as done from the start is not counted. The page also says how often the memory came by itself. When the week is over, the steward writes once: a sentence on the whole week and a few on each of up to ten projects. **Write it in sentences** does it earlier.

### Projects

<p align="center"><img src="assets/readme/projects.webp" width="100%" alt="Five projects as cards with their covers; three of them show the next step and the number of open tasks, records and conversations"></p>

**Recollie finds them in your conversations.** The AI you chose reads what a conversation is about. The folder is only a hint, so two projects in one folder stay apart. If you choose nobody, every folder in which you held a conversation counts as a project.

The list can be searched, also by other names of a project, and shown as list or cards. Pinned projects come first, the others by when you last worked on them.

**The page of a project** shows:

- what it is for and where it stands, with the buttons to go on with an agent
- **Your agent starts out knowing this**: the purpose, the next step and what is in the way, with **Correct it**. **Show all of it** opens the whole text an agent gets when you go on with this project.
- its tasks, what holds in this project and its last conversations
- **What was changed**: earlier versions of the card

**When something is wrong**, the menu of the project has the remedy. Change the card (name, purpose, status, next step, what is in the way, other names), join it with another project, archive it, keep it at the top, or say **This is not a project**. Joining, archiving and taking a project out can be undone. A conversation in the wrong project can be moved alone, or together with all of the same kind.

The steward fills in only empty fields of a card, or text it wrote itself. If you undo what it wrote, it leaves that card alone.

#### Covers

Every project has a cover. The usual one is a poster made from its name and purpose, always the same for the same project.

**The steward looks for a better one.** It searches the folders of the project for a picture that was made to show it: a social card, a key visual, a cover, a banner, a logo or a screenshot. It looks only at names and sizes, this search sends nothing out, and the files stay as they are. If it finds none and the purpose of the project is known, the AI that draws your days makes one, at most two in one run.

**You decide.** **Change the cover** offers:

- your own words on it, up to 60 letters, also on top of a drawing or picture
- a drawing, with a wish in your own words
- a picture of yours: PNG, JPEG, WebP or GIF up to 30 MB. A GIF or a moving WebP stays in motion, up to 20 seconds of it.
- **Back to the usual cover**

The steward never touches a cover you chose.

### All conversations

<p align="center"><img src="assets/readme/conversations.webp" width="100%" alt="The list of all conversations, grouped by day, with a search field and a button for each agent"></p>

Every conversation Recollie read, word for word. Search by title, project or folder and choose one agent. **Your conversations** hides those that a script or another agent started.

**Inside a conversation** you can search, copy the text, make a memory record from a message, or go on from there with an agent. A record can be made from your own messages, not from those of the agent. Marks show which sentences came into the memory. The side lists what came out of the conversation. **Change its project** moves it and says why it is where it is.

**Take it out of the memory** removes the conversation for good, with its copies, the conversations of helpers it started, and the records that rest on nothing else. You choose whether the automatic copies are made anew as well. The agent's own file is not touched. Recollie does not read the conversation again unless you allow it under **Settings**.

### Files and archive

**Files** lists the documents in the work folders you named and in the folders of your agents. The field on this page searches names and paths. [Search everything](#search-everything) also finds what stands in them: text, PDF, Word, Excel and PowerPoint. Text files over 2 MB are listed by name only. You do not need this for the memory. Files that usually hold keys, such as `.env`, are never opened.

**Archived things** holds the records, projects and tasks you put away, each with a way back, and the names that do not count as projects, with **Make it a project**.

### Search everything

<p align="center"><img src="assets/readme/search.gif" width="100%" alt="Typing the word account finds the decision, the conversation, the project and the task"></p>

`Ctrl K` (`Cmd K` on a Mac) opens one field for records, projects, tasks, conversations, notes and files, whichever agent you said it to. The beginning of a word is enough, and accents and capitals do not matter. A conversation shows up once, with its best place.

The same field also does things: new record, new task, new project, a note for today, or a jump to most pages.

### Settings

<p align="center"><img src="assets/readme/settings.webp" width="100%" alt="The settings: four agents, each with its switch, the switch Bring the memory by itself, and below it who does which background work"></p>

| Part | What you choose | Usual |
|---|---|---|
| **Your agents** | Which agents are read and get the memory, one switch each | chosen at the installation |
| | **Bring the memory by itself**, with each of your messages | on |
| | Give the memory to further apps, such as Claude Desktop | off |
| **Background work** | Who finds your projects, who keeps the memory in order, who draws your days: Claude, Codex, Antigravity, Ollama or nobody | chosen at the installation |
| | The model for each of them, the sign-in, an Anthropic API key | the usual model, no key |
| | How often the steward works: every 1, 3, 6 or 12 hours, every day, every 3 days, every week, or only by hand. From once a day on, also the hour. | every 3 hours |
| | Draw older days again with another model. The number of drawings and an estimate come first. With an Anthropic API key it runs as a batch at half the price. | |
| **Privacy** | Projects and folders that stay out, also taking out what was already read | none |
| | **Never take passwords and keys into the memory** | on |
| | Conversations you took out, and whether they may be read again | |
| **Appearance** | Language | of your system |
| | Theme: like the computer, light or dark | like the computer |
| | The dog of the logo in four styles, your name, roomy or dense | colourful, roomy |
| **Your data** | An encrypted backup, and opening one | |
| | A daily copy: on or off, how many (3, 5, 7, 14 or 30) and where, or **Make one now** | on, 5 |
| | Records as Markdown | |
| | Work folders whose files you want to find | none |
| **This program** | **Tell me about new versions** | on |
| | **Search by meaning, too** | asked at the installation |
| | **Is something wrong?** and **Go back to the version from before** show a command to copy | |

Theme, dog, name and density are kept in the browser, and so are pinned projects, list or cards, the motion and the look of the atlas. Everything else is in the data folder.

### Behind the scenes

**Settings** and the dog's board lead here. It is for people who want to know exactly.

| Page | What it shows |
|---|---|
| **Agents** | Conversations, questions and records of each agent, when it last asked and what it got |
| **Steward** | What it did and why, with **Undo**, and **Run now** |
| **Memory health** | Records by state, records without a source, contradictions |
| **Storage** | What takes up room. **Do maintenance** tidies at once, otherwise it happens every hour. |
| **Sources** | Which places are read, and what could not be read |

## How the memory fills

1. **Reading.** Recollie reads the histories your agents keep on this computer. It does not change them. What you type while Claude Code is still working is read, too, also when a picture goes with it. On Windows a new message is usually seen within seconds, elsewhere at the latest after two minutes.
2. **Finding.** It picks out your sentences that sound like a decision, a preference or a rule. What a script, a scheduled job or another agent wrote is not your word. Tool output is skipped.
3. **Sorting.** One-off orders, questions and pasted texts are set aside. Short, clear, lasting sentences are approved, repeats are joined. What stays unclear waits for the steward or for you.
4. **Recording.** An agent can also save a decision itself, but it must quote the exact message. If that message is not a clear statement of yours, the record waits for review. When earlier messages of a conversation are found later, the quote still leads to its message.

Passwords and keys in the usual forms are cut out before anything is saved. Recollie recognises them by their pattern, so an unusual one can slip through.

## What an agent gets

**At the start of a session**, and again after its context was cleared or summarised: what the project is for, the next step, what is in the way, up to five open tasks, how the last conversation ended and what was decided lately. Also the titles of up to 20 rules that hold in every project. If Recollie cannot tell from the folder which project it is, only the rules come.

**With each of your messages:** up to three records, but only if they clearly fit, and each only once per session; after a summary of the conversation one can come again. If the project is not known, it is at most one. An old decision does not come alone: when a later record is about nearly the same, that one comes with it, each with its date. If nothing fits, nothing is added. Messages that begin with `/` get nothing. If Recollie cannot be reached, your agent simply goes on.

**When it asks:** the nearest records with date and source, and whether the match is sure. The answer stays within about 1,800 estimated tokens. An agent can ask for 200 to 4,000.

The first two need a hook, and not every agent has one. [Agents](#agents) says which.

## The steward

The steward keeps the memory in order in the background. It works only when you choose an AI for it, and by default every three hours.

| Job | What it does |
|---|---|
| **Questions** | Decides unclear records where the text allows it, and leaves the rest to you |
| **Project cards** | Fills in purpose, status and next step, at most once a day for a project |
| **Repeats** | Joins records that say the same, one project in each run |
| **Contradictions** | Lets the newer decision replace the older one when that is clear, otherwise asks you. It never does this on its own with a record you wrote, approved or pinned, nor with rules for every project. |
| **Tasks** | Keeps the [board](#all-tasks) |
| **Week** | Writes the sentences of the week that is over |
| **Connections** | Reads the pairs for the [atlas](#atlas) |
| **Covers** | Finds or draws [covers](#covers) |

What it does to records, projects, tasks and covers stands in its log with a reason and an **Undo**. You take out a wrong connection in the atlas itself. It does not rewrite text you wrote. If the computer was off at the time, it catches up once.

## The daily drawing

After midnight the AI you chose looks at the day: how long you worked on what, what you decided and finished, your note and its mood. It plans a scene and draws it as a moving SVG picture. It sees its latest drawings, so that it does not repeat itself. **Draw today now** does not wait for midnight. A day without activity gets no drawing.

**Earlier days are drawn as well.** Once you choose somebody for it, Recollie draws the days of your old conversations one after another, the newest first. With a long history that uses a good part of your AI plan. Choose **Nobody** to stop it.

If Chrome, Edge, Brave or Chromium is there, Recollie films each drawing once, so that the calendar runs smoothly. Without one of them the drawing itself plays.

## Copies and backups

**Every day a copy is made by itself**, checked, and kept beside the last four. **Settings → Your data** goes back to one of them. The present memory is put aside first. These copies are not encrypted.

**A backup for another computer** is one file with a password of at least eight characters. It is encrypted and brings records, conversations and pictures, but no API keys. Without the password nobody can open it, and we cannot help either.

**Markdown** gives you your records as readable files, one page for each project.

## Agents

### What works in which agent

| Agent | Conversations are read | Gets an answer when it asks | Memory comes by itself | Tried |
|---|---|---|---|---|
| <img src="assets/readme/agent-claude.svg" width="26" align="top" alt="">&nbsp; Claude Code | yes | yes | yes | in real use |
| <img src="assets/readme/agent-codex.svg" width="26" align="top" alt="">&nbsp; Codex, app and command line | yes | yes | yes, once you approve it with `/hooks` | hook only in tests |
| <img src="assets/readme/agent-cursor.svg" width="26" align="top" alt="">&nbsp; Cursor | yes | yes | yes | hook only in tests |
| <img src="assets/readme/agent-copilot.svg" width="26" align="top" alt="">&nbsp; Copilot, VS Code and command line | yes | yes | yes | hook only in tests |
| <img src="assets/readme/agent-antigravity.svg" width="26" align="top" alt="">&nbsp; Antigravity and Gemini CLI | yes | yes | yes | hook only in tests |
| <img src="assets/readme/agent-hermes.svg" width="26" align="top" alt="">&nbsp; Hermes | yes | yes | yes, once you approve it; if you have hooks of your own, they stay and ours is left out | hook only in tests |
| <img src="assets/readme/agent-opencode.svg" width="26" align="top" alt="">&nbsp; OpenCode | yes | yes | yes, in version 1; OpenCode 2 has no documented way for it yet | plugin only in tests |
| <img src="assets/readme/agent-ollama.svg" width="26" align="top" alt="">&nbsp; Ollama | yes | through [Recollie's own chat](#talk-to-a-local-model) | yes, in Recollie's own chat; not in the app of Ollama | |

What was not tried was written after the documents of each agent. If one does not work for you, please [report it](https://github.com/alakyahya/recollie/issues). **Settings → Bring the memory by itself** turns all of them off.

**These can have the memory, but their conversations are not read:** Claude Desktop, Windsurf, Cline, Roo Code, Kiro, Qwen Code and LM Studio.

**Any other agent** that can run a command can ask with the [command line](#command-line).

The logos come from [@lobehub/icons-static-svg](https://www.npmjs.com/package/@lobehub/icons-static-svg) (MIT) and belong to their owners.

### Talk to a local model

`ollama-chat.bat` opens a conversation with a model on your computer. It gets the memory with each question, and the conversation is kept. Name a model and a project if you like: `ollama-chat.bat qwen3:8b "Moth Atlas"`. `/bye` ends it. On macOS and Linux run `.venv/bin/python scripts/ollama_chat.py` instead.

Programs that use the chat interface of Ollama (`/api/chat`) can use `http://127.0.0.1:8790` as their address and get the same. This works only with models that run on this computer, not with cloud models.

## Your data stays with you

Conversations, records and indexes live in SQLite files on your computer, and the service only answers requests from that same computer. Once a day it asks GitHub for the number of the newest version; nothing about you goes along, nothing is installed by itself, and you can turn it off in **Settings**.

Three kinds of background work are optional: finding your projects, keeping the memory in order ([the steward](#the-steward)) and drawing your days. You choose who does each of them, and only the one you choose gets excerpts of your conversations for it:

| Who | How it is reached | Where your words go |
|---|---|---|
| Claude | Your Claude Code session, or an API key, which is used first | Anthropic |
| Codex | Your Codex session | OpenAI |
| Antigravity | Your Antigravity session | Google |
| Ollama | A model on your computer | Nowhere, unless you pick one of its cloud models |
| Nobody | | The memory works without this |

- What goes along depends on the work: parts of conversations and their titles, records and tasks. The drawing also gets your note of the day and its mood. For the card of a project the steward adds the beginning of its README and the names of up to 40 files and folders at the top of its folder.
- When the one you chose cannot be reached, the work waits. Nobody else steps in.
- Passwords and keys it recognises are cut out of these excerpts, even if you chose to keep them in the memory.
- The work uses a little of your AI plan. Small local models sort less well and can hardly draw.
- What Recollie hands to an agent goes where that agent sends its messages, just like what you type into it.

## Everyday use

The commands are for Windows and run in the folder of Recollie. On macOS and Linux write `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`, and `/` instead of `\`.

| You want to | Do this |
|---|---|
| Open it | **Recollie** in the Start menu or among your programs, or <http://127.0.0.1:8790> |
| Update | Run the installation command again. Records, settings and connections stay. Recollie tells you when there is a new version. |
| Go back to the version before | `.\.venv\Scripts\python.exe scripts\setup.py --back`. Run it again to return to the newer one. |
| Change your answers | **Settings**, or `install.bat` |
| Go back to an earlier day | **Settings → Your data**: choose one of the daily copies |
| See your week | **History → The week on one page** |
| Quieten a record that does not fit | **Memory → By itself** |
| Teach all agents something | The field at the top of **Memory** |
| Leave out a project or a folder | **Settings → Privacy** |
| Take everything to another computer | **Settings → Your data → Make a backup** |
| Add a language | [docs/LANGUAGES.md](docs/LANGUAGES.md). English and Turkish come with it; another language is one file your agent can write. |
| Start, stop | `start.bat`, `stop.bat`; on macOS and Linux `./start.sh`, `./stop.sh` |
| Check that it works | `.\.venv\Scripts\python.exe scripts\setup.py --check` |
| Connect or disconnect agents | `.\.venv\Scripts\python.exe scripts\connect.py`, with `--remove` to disconnect. Names limit it to some agents, such as `claude,codex`. |
| Uninstall | `uninstall.bat`, or `./uninstall.sh`. Your records stay until you delete the folder. |

## Search by meaning

Records are found by their words. If [Ollama](https://ollama.com) is on your computer, they can be found by their meaning as well: a question about "authorization" then also finds the decision about user rights. The installer offers it, and **Settings → Search by meaning, too** fetches the model with one click (`embeddinggemma`, about 620 MB).

It runs on the processor, not on the graphics card, and your records and questions stay on your computer. Without it the search goes on by words.

## Tools the agents get

Agents connect over [MCP](https://modelcontextprotocol.io).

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

The details are in [docs/AGENT-PROTOCOL-v2.md](docs/AGENT-PROTOCOL-v2.md).

## Command line

```powershell
.\.venv\Scripts\python.exe scripts\memory_cli.py context --project "Moth Atlas" "How do we show the map?"
```

Without `--project`, a project named in the question is used. If it names none, or more than one, all projects are searched.

| Command of `memory_cli.py` | Use |
|---|---|
| `context [--project "project"] "question"` | Records for a task |
| `session-open <id> <project> <question>`, `session-close <id>` | The same, tied to a session |
| `health` | Does the service answer? |
| `scan` | Look for new conversations now |
| `sources` | Which places are read |

<details>
<summary><b>Options of the installer</b></summary>

Without options, `setup.py` asks. With `--yes` it takes the usual answers, and every answer can be given in advance.

| Option of `setup.py` | Use |
|---|---|
| `--who` | Show what is on this computer |
| `--agents`, `--others` | Agents to read and connect, further apps that only get the memory |
| `--ai` | Who does the background work: one name, or `projects=`, `steward=`, `drawing=` |
| `--secrets hide` or `keep` | Passwords and keys |
| `--meaning yes` or `no` | Search by meaning |
| `--language`, `--name` | Language, and what Recollie calls you |
| `--folders` | Work folders whose files you want to find |
| `--port` | Another port than 8790 |
| `--autostart yes` or `no` | Start when you sign in to the computer |
| `--no-start`, `--no-browser` | Do not start the service, do not open the browser |
| `--install`, `--sign-in` | Install a missing program, or open its sign-in |
| `--check`, `--back`, `--uninstall` | Check, go back to the version before, remove |

</details>

## Files and folders

Everything is in one folder, `Recollie` in your home folder.

| Place | What is in it |
|---|---|
| `data/gabios.sqlite` | Records, conversations, drawings and the log |
| `data/files.sqlite`, `data/calendar.sqlite` | Lists for the file search and the calendar; they can be built again |
| `data/conversation-copies/` | A copy of each conversation outside the database |
| `data/automatic-backups/` | The daily copies, unless you chose another folder |
| `data/before-restore-…/` | The memory you had before you went back to a copy or opened a backup |
| `data/day-art/`, `data/day-covers/`, `data/project-covers/` | Films and pictures |
| `data/settings.json` | Your answers |
| `data/service.log` | What the service reports |
| `data/anthropic-api-key.txt` | Your API key, if you gave one |
| `backups/` | Agent settings before they were changed, and earlier versions of the program |

An update replaces neither `data/` nor `backups/`. `RECOLLIE_HOME` and `RECOLLIE_PORT` set another data folder and port.

## Limits

- **One person, one computer.** There are no accounts, no teams and no sync. A backup file moves everything, but it does not merge two memories: opening it replaces the present one, which is put aside.
- **No protection from other programs of yours.** The database is not encrypted. Whoever uses your user account can read it.
- **Windows first.** macOS and Linux have hardly been tried.
- **Most hooks were only tested**, not used: Codex, Cursor, Copilot, Antigravity, Hermes and OpenCode.
- **It misses things.** In the exam the fitting record came by itself in 58% of the cases, and it also spoke up in 6% of the messages that needed nothing.
- **An AI can be wrong.** Most of what the steward does is logged and can be undone, but not every mistake is obvious.
- **Conversations that an agent does not keep on this computer** cannot be read, for instance chats on a website.
- **Pictures are not read.** From a PDF only its text is taken.

## Troubleshooting

| What you see | What helps |
|---|---|
| The page does not open | `start.bat`, then `setup.py --check`. The reason stands in `data/service.log`. |
| An agent knows nothing | Start a new conversation and say "Ask Recollie about this project". Then check **Settings → Your agents**. |
| Codex gets nothing by itself | Type `/hooks` and approve the two of Recollie |
| No projects, no tasks, no drawings | Choose somebody under **Settings → Background work**. It also says when you are signed out. |
| A new conversation is missing | Wait two minutes, then look at **Behind the scenes → Sources** |
| A conversation is in the wrong project | Open it and change the project |
| A record comes too often | **Memory → By itself → Did not fit** |
| Something is worse after an update | `setup.py --back` |
| The steward did something wrong | **Behind the scenes → Steward → Undo** |

If that does not help, [write to us](https://github.com/alakyahya/recollie/issues). Please leave out private content from the log.

## Questions and answers

**Does it cost anything?** Recollie is free and under the MIT license. The background work uses the AI plan you already have, or a model on your computer.

**Does it work without an AI?** Yes. Reading, records, search and handing over go on. Projects then come from the folders of your conversations, and there is no steward and no drawing.

**Do I have to fill it myself?** No. It starts with the conversations that are already on your computer. You can add rules and tasks at any time.

**Can an agent write nonsense into it?** It can only save a record with an exact quote. What is not clearly your decision waits for your review.

**How do I take something back out?** A record with **Forget it**, a conversation with **Take it out of the memory**, a whole project or folder under **Settings → Privacy**.

**Does it slow my agent down?** A search through 732 records took 47 milliseconds in our measurement. If the service does not answer in time, the agent goes on without it.

**Can I leave?** Yes. Export your records as Markdown, disconnect the agents with `connect.py --remove` and delete the folder.

## Check a download

The installers compare the download of Recollie with its SHA-256 sum before they unpack it. From version 3.1.0 on, the release files are also signed where they are built. With the [GitHub command line](https://cli.github.com) you can check that a file really comes from this repository:

```sh
gh attestation verify recollie.zip --repo alakyahya/recollie
```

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

## Thanks

To [Avenox](https://github.com/avenoxai), the maker of [avenoxbeyin](https://github.com/avenoxai/avenoxbeyin), who shares the search exam of that project openly (MIT). Its questions showed us where Recollie was weak, and every number under [We measured it](#we-measured-it) about finding the right record comes from them.

## License

[MIT](LICENSE)

The logos of the agents in `assets/agents` are not part of it. They come from [@lobehub/icons-static-svg](https://www.npmjs.com/package/@lobehub/icons-static-svg) 1.107.0 (MIT) and belong to their owners.
