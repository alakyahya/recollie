"""The questions of a new Recollie install, and what can be done with an install later. install.ps1 (Windows) and install.sh (macOS, Linux) run this
once the packages are there.

    setup.py                    asks, connects the agents, starts the service. Run it again at any time to change the answers.
    setup.py --yes              asks nothing: what is not given as an option keeps its value or gets the usual one
    setup.py --who              looks through this computer and says as JSON which agents, other AI programs and assistants there are, and which languages
    setup.py --install codex    installs the program of an assistant with its maker's own command (claude, codex, antigravity, ollama)
    setup.py --sign-in codex    opens the sign-in of that program in a window of its own and waits until the person is done
    setup.py --check            says as JSON whether everything works; the exit code is 0 when it does
    setup.py --back             goes back to the version from before the last update; doing it again takes the newer one back. Data and records stay as they are
    setup.py --uninstall        stops the service, disconnects the agents and removes the shortcuts; data and records stay

Options:
    --language de               the language of the interface; lang/<code>.json or data/lang/<code>.json has to exist (scripts/language.py)
    --name Ada                  what the interface calls the person
    --agents all|none|claude,codex,antigravity,cursor,copilot,opencode,ollama,hermes     whose conversations are read, and who gets the memory
    --others none|claude-desktop,windsurf,cline,roo,kiro,qwen,lmstudio    who gets the memory although its conversations cannot be read
    --secrets hide|keep         whether passwords and keys in the conversations stay out of the memory (hide) or are kept in it
    --meaning yes|no            search by meaning with a small model in Ollama (about 620 MB, fetched once); the words alone work without it
    --ai none|claude|codex|antigravity|ollama:qwen3:8b           who does the background work; a model may follow after a colon
         projects=claude,steward=codex,drawing=none              the same for each kind of work
    --folders none|"C:\\Work;D:\\More"    folders whose files can be found, too; nobody needs one
    --port 8791 --autostart yes|no --no-start --no-browser

Every answer goes to an ignored file under data/, so nothing personal ever reaches the repository.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
from backend import ai, lang, options, paths  # noqa: E402
from backend.lang import say  # noqa: E402

DATA = ROOT / 'data'
SCRIPTS, WINDOWS, MAC = paths.SCRIPTS, paths.WINDOWS, paths.MAC


def read(name):
    try:
        return json.loads((DATA / name).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def write(name, value):
    DATA.mkdir(exist_ok=True)
    (DATA / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def ask(question, default, given, quiet):
    if given is not None or quiet:
        return default if given is None else given
    try:
        answer = input(f'{question}{f" [{default}]" if default else ""}: ').replace('﻿', '').strip()
    except EOFError:
        answer = ''
    return answer or default


def yes(question, given, quiet, default=True):
    if given is not None or quiet:
        return default if given is None else given == 'yes'
    answer = ask(question + (say(' (Y/n)') if default else say(' (y/N)')), '', None, False).lower()
    return default if not answer else answer.startswith((say('y'), 'y'))


# ---- shortcuts --------------------------------------------------------------------
def shortcut_folders():
    """Start menu and Startup. With a home folder set for a trial they are inside that one."""
    menu = paths.HOME / 'AppData' / 'Roaming' / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs'
    if paths.HOME == Path.home():
        from win32com.shell import shell, shellcon
        menu = Path(shell.SHGetFolderPath(0, shellcon.CSIDL_PROGRAMS, None, 0))
        return menu, Path(shell.SHGetFolderPath(0, shellcon.CSIDL_STARTUP, None, 0))
    return menu, menu / 'Startup'


def link(path):
    import pythoncom
    from win32com.shell import shell
    made = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)
    file = made.QueryInterface(pythoncom.IID_IPersistFile)
    if path.exists():
        file.Load(str(path))
    return made, file


def ours(path):
    """A shortcut of another copy of Recollie is left alone."""
    try:
        return path.exists() and Path(link(path)[0].GetPath(0)[0]).is_relative_to(ROOT)
    except Exception:
        return False


def shortcut(path, *arguments):
    made, file = link(path)
    made.SetPath(str(SCRIPTS / 'pythonw.exe'))
    made.SetArguments(subprocess.list2cmdline([str(ROOT / 'scripts' / 'launch.py'), *arguments]))
    made.SetWorkingDirectory(str(ROOT))
    made.SetDescription(say('Shared memory for your agents'))
    made.SetIconLocation(str(ROOT / 'assets' / 'recollie.ico'), 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    file.Save(str(path), True)


def written(path, text, wanted, program=False):
    """A small file that starts Recollie, on macOS and Linux. One of another copy of Recollie is left alone."""
    if path.exists() and str(ROOT) not in path.read_text(encoding='utf-8', errors='replace'):
        return
    if not wanted:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    path.chmod(0o755 if program else 0o644)


def shortcuts(menu=True, startup=True):
    launcher = str(ROOT / 'scripts' / 'launch.py')
    if MAC:
        from xml.sax.saxutils import escape
        words = ''.join(f'<string>{escape(word)}</string>' for word in (str(paths.PYTHON), launcher, '--no-browser'))
        written(paths.HOME / 'Library' / 'LaunchAgents' / 'app.recollie.plist', '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>Label</key><string>app.recollie</string><key>ProgramArguments</key>'
                f'<array>{words}</array><key>RunAtLoad</key><true/><key>AbandonProcessGroup</key><true/></dict></plist>\n', startup)
        written(paths.HOME / 'Applications' / 'Recollie.command', f'#!/bin/sh\nexec {shlex.quote(str(paths.PYTHON))} {shlex.quote(launcher)}\n', menu, True)
        return
    if not WINDOWS:
        def entry(*more):
            line = ' '.join('"' + re.sub(r'(["`$\\\\])', r'\\\\\1', word).replace('%', '%%') + '"' for word in (str(paths.PYTHON), launcher, *more))
            return f'[Desktop Entry]\nType=Application\nName=Recollie\nComment={say("Shared memory for your agents")}\nExec={line}\nIcon={ROOT / "assets" / "mark.svg"}\nTerminal=false\nCategories=Utility;\n'
        written(paths.LOCAL / 'applications' / 'recollie.desktop', entry(), menu)
        written(paths.ROAMING / 'autostart' / 'recollie.desktop', entry('--no-browser'), startup)
        return
    programs, autostart = shortcut_folders()
    for path, wanted, arguments in ((programs / 'Recollie.lnk', menu, ()), (autostart / 'Recollie.lnk', startup, ('--no-browser',)),
                                    (autostart / 'GabiOS Hafıza.lnk', False, ())):  # the name before version 3
        if wanted:
            shortcut(path, *arguments)
        elif ours(path):
            path.unlink()


# ---- check ------------------------------------------------------------------------
def tools():
    """Starts the memory server the way an agent does, and asks it something."""
    asked = [('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'setup', 'version': '1'}}), ('tools/list', {}),
             ('tools/call', {'name': 'memory_context', 'arguments': {'query': 'install check', 'agent': 'setup'}})]
    lines = ''.join(json.dumps({'jsonrpc': '2.0', 'id': number, 'method': method, 'params': params}) + '\n' for number, (method, params) in enumerate(asked))
    done = subprocess.run([str(paths.PYTHON), str(ROOT / 'scripts' / 'memory_mcp.py')], input=lines, capture_output=True, encoding='utf-8', cwd=ROOT, timeout=60)
    answers = [json.loads(line).get('result') for line in done.stdout.splitlines()]
    if len(answers) < 3 or not all(answers):
        raise RuntimeError(done.stderr[-300:] or 'The memory server did not answer.')
    if answers[2]['isError']:
        raise RuntimeError(answers[2]['content'][0]['text'][:300])
    return [tool['name'] for tool in answers[1]['tools']]


def check():
    import connect
    page = f"http://127.0.0.1:{read('paths.json').get('port') or paths.PORT}"
    result = {'ok': False, 'version': json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))['version'], 'folder': str(ROOT), 'page': page,
              'service': False, 'interface': False, 'memory_tools': 0, 'agents': {}, 'problems': []}
    try:
        with urllib.request.urlopen(page + '/api/health', timeout=10) as answer:
            health = json.load(answer)
        result['service'] = health.get('name') == 'Recollie'
        result['conversations'] = health['status'].get('conversations')
        with urllib.request.urlopen(page, timeout=10) as answer:
            result['interface'] = b'id="root"' in answer.read()
    except (OSError, ValueError, KeyError) as error:
        result['problems'].append(f'The service does not answer: {error}. Run {"start.bat" if WINDOWS else "./start.sh"}; the reason is at the end of data/service.log.')
    if result['service']:
        try:
            result['memory_tools'] = len(tools())
        except Exception as error:
            result['problems'].append(f'The memory tools do not work: {error or type(error).__name__}')
    elif not result['problems']:
        result['problems'].append(f'Another program answers at {page}. Choose another port: setup.py --yes --port 8791')
    result['agents'] = {key: 'connected' if options.connected(key) else 'not connected' for key in connect.installed()
                        if key in options.others() or key in options.agents()}
    result['secrets'] = options.secrets()
    result['language'] = lang.current()
    result['ai'] = {job: {'who': ai.choice(job)[0], 'model': ai.choice(job)[1], 'ready': ai.available(job)} for job in ai.JOBS}
    result['ok'] = result['service'] and result['interface'] and result['memory_tools'] > 0
    return result


def run(script, *arguments, **options):
    return subprocess.run([str(paths.PYTHON), str(ROOT / 'scripts' / script), *arguments], cwd=ROOT, stdin=subprocess.DEVNULL, **options).returncode


def uninstall():
    if run('launch.py', '--stop'):
        return 1
    run('connect.py', '--remove')
    shortcuts(False, False)
    print('\n' + say('Recollie is stopped and disconnected from your agents.\nThe program and your records are still here: {folder}\nTo remove everything, delete this folder yourself.', folder=ROOT))
    return 0


def back():
    """The version from before the last update, which the installers put into backups/."""
    import connect
    from backend import program
    old = program.before()
    if (ROOT / '.git').exists():
        sys.exit('This is a git checkout: go back with git.')
    if not old:
        sys.exit(say('There is no earlier version in the backups folder.'))
    if run('launch.py', '--stop'):
        return 1
    for name, agent in (('.claude/settings.json', 'claude'), ('.codex/hooks.json', 'codex')):  # an earlier version may not know them
        connect.hooks(paths.HOME / name, agent, remove=True)
    needed = (ROOT / 'requirements.lock.txt').read_bytes()
    names, kept, done = [path.name for path in old.iterdir()], old.with_name(time.strftime('program-%Y%m%d-%H%M%S')), []
    while kept.exists():  # twice in one second
        kept = kept.with_name(kept.name + 'b')
    kept.mkdir()
    try:
        for name in names:
            if (ROOT / name).exists():
                os.replace(ROOT / name, kept / name)
                done.append((ROOT / name, kept / name))
            os.replace(old / name, ROOT / name)
            done.append((old / name, ROOT / name))
    except OSError as error:
        for place, now in reversed(done):
            os.replace(now, place)
        kept.rmdir()
        print(say('Nothing was changed: {error}', error=error))
        return 1
    old.rmdir()
    uv = ROOT / 'runtime' / 'uv' / ('uv.exe' if WINDOWS else 'uv')
    if (ROOT / 'requirements.lock.txt').read_bytes() != needed and uv.is_file():
        subprocess.run([str(uv), 'pip', 'install', '--quiet', '--python', str(paths.PYTHON), '-r', 'requirements.lock.txt', '-r', 'requirements-media.txt'], cwd=ROOT,
                       env={**os.environ, 'UV_NO_CONFIG': '1', 'UV_CACHE_DIR': str(ROOT / 'runtime' / 'cache')})
    chosen = [key for key in connect.installed() if options.connected(key)]
    if chosen:
        run('connect.py', ','.join(chosen))
    version = json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))['version']
    print(say('Recollie is version {version} again. The one from just now is in {folder}; the same command takes it back.', version=version, folder=kept))
    return run('launch.py', '--no-browser')


# ---- assistants -------------------------------------------------------------------
def who():
    """What an agent needs to know before it asks the person. Only the places where these programs keep their files are looked at."""
    return {'languages': lang.available(), 'computer_language': lang.computer(), 'language': lang.current(),
            'agents': {key: {'name': name, 'installed': options.installed(key)} for key, (name, _) in options.AGENTS.items()},
            'others': {key: {'name': options.OTHERS[key][0], 'has_memory': options.connected(key)} for key in options.others_here()},
            'also_found': [name for name, place in options.SEEN.items() if place.exists()],
            'assistants': {key: {'name': entry['label'], 'installed': bool(entry['find']()), 'ready': ai.ready(key), 'install': entry['install'],
                                 'models': [model['id'] for model in ai.models(key)]} for key, entry in ai.PROVIDERS.items()}}


def install(provider):
    """The maker's own command, in a shell of its own. The person said yes to it before."""
    entry = ai.PROVIDERS[provider]
    if not entry['find']():
        print(say('Installing {name}: {command}', name=entry['label'], command=entry['install']), flush=True)
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', entry['install']] if WINDOWS else ['sh', '-c', entry['install']],
                       stdin=subprocess.DEVNULL if WINDOWS else None)  # the one of Ollama asks for the password on Linux
        ai.forget()
    if entry['find']():
        return 0
    print(say('{name} is not installed.', name=entry['label']))
    return 1


def sign_in(provider):
    entry = ai.PROVIDERS[provider]
    if not entry['signin']:
        return 0
    print(say('The sign-in of {name} opens in a window of its own. Close that window when you are done.', name=entry['label']), flush=True)
    try:
        code = ai.sign_in(provider).wait(900)
    except (ai.AIError, subprocess.TimeoutExpired, OSError) as error:
        print(error)
        return 1
    return code


def prepared(provider, quiet):
    """Offers what the chosen assistant still lacks. Says it when nobody can be asked."""
    entry = ai.PROVIDERS[provider]
    if not entry['find']():
        if quiet or not yes(say('{name} is not installed. Install it now?', name=entry['label']), None, quiet):
            print(say('{name} is not installed. Its work waits until it is there: setup.py --install {id}', name=entry['label'], id=provider))
            return
        if install(provider):
            return
    if entry['signin'] and not quiet and yes(say('Sign in to {name} now? Not needed when you use it already.', name=entry['label']), None, quiet, default=not ai.ready(provider)):
        sign_in(provider)
    if provider == 'ollama' and not ai.models('ollama'):
        print(say('Ollama has no model yet. Get one with: ollama pull qwen3:8b'))


def search_by_meaning(given, quiet):
    """One question, and only for somebody who has Ollama: with this model a record is found although no word of the question is in it."""
    entry = ai.PROVIDERS['ollama']
    if given == 'no':
        options.save(meaning=False)
        return
    from backend import meaning, program
    if program.model() == 'there' or given is None and (quiet or not entry['find']() or options.load().get('meaning') is False):
        if given:
            options.save(meaning=True)
        return
    if given is None and not yes('\n' + say('You have Ollama. Shall it also help with the search? Then Recollie finds a record by its meaning, too, not only by its words.\n'
                                            'A small model is fetched once (about 620 MB); it runs on this computer and nothing leaves it.'), None, quiet):
        options.save(meaning=False)
        return
    if not entry['find']():
        print(say('{name} is not installed. Its work waits until it is there: setup.py --install {id}', name=entry['label'], id='ollama'))
        return
    options.save(meaning=True)
    if program.model() == 'away':
        subprocess.Popen([entry['find'](), 'serve'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **(paths.QUIET if WINDOWS else {'start_new_session': True}))
        for _ in range(20):
            if program.model() != 'away':
                break
            time.sleep(1)
    if subprocess.run([entry['find'](), 'pull', meaning.MODEL], stdin=subprocess.DEVNULL).returncode:
        print(say('The model could not be fetched now. Later: Settings, This program. Until then the words alone are searched.'))


def starts_itself():
    """Whether it starts with the computer now; somebody who said no once is not overruled by an update that asks nothing."""
    if WINDOWS:
        return ours(shortcut_folders()[1] / 'Recollie.lnk')
    return (paths.HOME / 'Library/LaunchAgents/app.recollie.plist' if MAC else paths.ROAMING / 'autostart' / 'recollie.desktop').exists()


# ---- setup ------------------------------------------------------------------------
def pick(question, known, default, several=False):
    """One or more of `known` {key: name}, by number or name."""
    keys = list(known)
    for number, key in enumerate(keys, 1):
        print(f'  {number}. {known[key]}')
    while True:
        answer = ask(question, ','.join(str(keys.index(key) + 1) for key in default), None, False)
        chosen = [keys[int(part) - 1] if part.isdigit() and 0 < int(part) <= len(keys) else part.lower() for part in answer.replace(' ', ',').split(',') if part]
        if all(key in known for key in chosen) and (several or len(chosen) == 1):
            return chosen
        print(say('Please answer with the number.'))


def language(given, quiet):
    known = lang.available()
    code = given.lower() if given else None
    if code is None and not quiet:
        code, = pick('Language', known, [lang.current()])
    if code is None:
        return
    if code not in known:
        sys.exit(f'There is no language file for "{code}" yet. Make one with: scripts/language.py make {code} (see docs/LANGUAGES.md)')
    options.save(language=code)


def read_agents(given, quiet):
    """None: all there are, also those that are installed later."""
    names = {key: name + ('' if options.installed(key) else ' ' + say('(not installed)')) for key, (name, _) in options.AGENTS.items()}
    if given is None and not quiet:
        print('\n' + say('Which AI agents do you use? Recollie reads your conversations with them and gives them the shared memory.\nTheir settings files are copied into the backups folder first.'))
        chosen = pick(say('Numbers, separated by commas'), names, [key for key in options.agents() if options.installed(key)], several=True)
    elif given in (None, 'all'):
        return options.load().get('agents') if given is None else None
    else:
        chosen = [] if given == 'none' else given.lower().replace('gemini', 'antigravity').split(',')
        if set(chosen) - set(names):
            sys.exit(f'Unknown agent: {", ".join(sorted(set(chosen) - set(names)))}. Known: {", ".join(names)}')
    return [key for key in options.AGENTS if key in chosen]


def read_others(given, quiet):
    """Programs whose conversations cannot be read. They get the memory only when the person names them."""
    here = {key: options.OTHERS[key][0] for key in options.others_here()}
    if given is not None:
        chosen = [] if given == 'none' else given.lower().split(',')
        if set(chosen) - set(options.OTHERS):
            sys.exit(f'Unknown program: {", ".join(sorted(set(chosen) - set(options.OTHERS)))}. Known: {", ".join(options.OTHERS)}')
        return chosen
    if quiet or not here:
        return options.load().get('others') or []
    print('\n' + say('These programs are on this computer, too. Recollie cannot read what you talk about with them, but it can give them the memory.'))
    names = {**here, 'none': say('None of them')}
    return [key for key in pick(say('Numbers, separated by commas'), names, options.others() or ['none'], several=True) if key != 'none']


def workers(given, quiet, fresh):
    """{work: {'provider', 'model'}} for whoever was chosen, or None when nothing changes.
    Parts of the conversations go to whoever does the work, so a new install has nobody for it until the person names somebody."""
    if given:
        def one(text):
            provider, _, model = text.partition(':')
            return {'provider': provider.lower(), 'model': model}
        if '=' in given:
            return {job.strip(): one(text.strip()) for job, _, text in (part.partition('=') for part in given.split(','))}
        return {job: one(given) for job in ai.JOBS}
    if quiet:
        return {job: {'provider': 'none', 'model': ''} for job in ai.JOBS} if fresh else None
    print('\n' + say('Who does the background work? It finds your projects, keeps the records in order (the steward) and draws a picture of every day.\n'
                     'Parts of your conversations go to whoever does it, and it counts towards your plan there. Only Ollama stays on this computer.\n'
                     'The memory works without it. You can change this at any time under Settings.'))
    names = {**{key: entry['label'] + ('' if entry['find']() else ' ' + say('(not installed)')) for key, entry in ai.PROVIDERS.items()}, 'none': say('Nobody')}
    before = {job: 'none' if fresh else ai.choice(job)[0] for job in ai.JOBS}
    first, = pick(say('Number'), names, [before['projects']])
    chosen = dict.fromkeys(ai.JOBS, first)
    if first != 'none' and not yes(say('Shall {name} do all of it?', name=ai.PROVIDERS[first]['label']), None, quiet):
        for job, question in (('steward', say('Who keeps the records in order?')), ('drawing', say('Who draws the calendar?'))):
            print()
            chosen[job], = pick(question, names, [before[job] if before[job] != 'none' else first])
    return {job: {'provider': provider, 'model': ai.choice(job)[1] if ai.choice(job)[0] == provider else ''} for job, provider in chosen.items()}


def work_folders(given, quiet):
    if given is None and not quiet:
        print('\n' + say('Folders whose files you want to find in the search, too, separated by semicolons. Your conversations are found without one.'))
        given = ask(say('Folders (Enter for none)') if not options.folders() else say('Folders'), ';'.join(options.folders()), None, quiet) or 'none'
    if given is None:
        return None
    folders = [] if given.strip().lower() == 'none' else [Path(part.strip().strip('"')).expanduser() for part in given.split(';') if part.strip()]
    for folder in folders:
        if not folder.is_dir():
            sys.exit(say('The folder was not found.') + f' {folder}')
        if len(folder.resolve().parts) < 2 or paths.HOME.is_relative_to(folder.resolve()):
            sys.exit(say('Choose the folder your work is in, not a whole disk or your user folder.') + f' {folder}')
    return [str(folder.resolve()) for folder in folders]


def configure(given):
    quiet = given.yes or not sys.stdin or not sys.stdin.isatty()
    fresh = not (DATA / 'gabios.sqlite').exists() and not (DATA / 'steward-settings.json').exists()
    language(given.language, quiet)
    if not quiet:
        print('\n' + say('Recollie setup. Press Enter to take the value in brackets.') + '\n')
    profile = read('profile.json')
    write('profile.json', {**profile, 'display_name': ask(say('What should Recollie call you?'), profile.get('display_name', ''), given.name, quiet)})
    if given.port:
        write('paths.json', {**read('paths.json'), 'port': given.port})

    options.save(agents=read_agents(given.agents, quiet), **({'welcomed': False} if fresh else {}))
    others = read_others(given.others, quiet)
    keeps = 'hide' if yes('\n' + say('Shall passwords and keys in your conversations stay out of the memory? Otherwise your agents can look them up there.'),
                          given.secrets and {'hide': 'yes', 'keep': 'no'}[given.secrets], quiet, default=options.secrets() == 'hide') else 'keep'
    hiding = keeps == 'hide' and options.secrets() == 'keep'
    let_go = [key for key in options.OTHERS if key not in others and options.connected(key)]
    options.save(others=others, secrets=keeps)
    chosen = workers(given.ai, quiet, fresh)
    if chosen is not None:
        try:
            ai.choose(chosen)
        except ValueError as error:
            sys.exit(f'{error} --ai {given.ai}')
        for provider in dict.fromkeys(who['provider'] for who in chosen.values() if who['provider'] != 'none'):
            prepared(provider, quiet)
        for name, jobs in (('steward-settings.json', ('projects', 'steward')), ('day-art-settings.json', ('drawing',))):
            write(name, {**read(name), 'auto': any(ai.choice(job)[0] != 'none' for job in jobs)})
    search_by_meaning(given.meaning, quiet)
    folders = work_folders(given.folders, quiet)
    if folders is not None or fresh:
        options.save(folders=folders or [])
    autostart = yes('\n' + say('Start Recollie when you sign in to this computer?'), given.autostart, quiet, default=fresh or starts_itself())
    print(flush=True)

    import connect
    mine, there = set(options.agents()), set(connect.installed())
    if there - mine - set(options.OTHERS) and (given.agents or not quiet):
        run('connect.py', '--remove', ','.join(sorted(there - mine - set(options.OTHERS))))
    if let_go:
        run('connect.py', '--remove', ','.join(let_go))
    mine |= set(options.others())
    if there & mine:
        run('connect.py', *([] if there - set(options.OTHERS) <= mine else [','.join(sorted(there & mine))]))  # a process of its own, because the port above may be new
    shortcuts(startup=autostart)
    if given.no_start:
        return 0
    print(say('Starting the service...'), flush=True)
    run('launch.py', '--stop', stdout=subprocess.DEVNULL)  # one that is running still has the old answers
    if run('launch.py', '--no-browser', stdout=subprocess.DEVNULL):
        print(say('The service did not start. The reason is at the end of this file: {file}', file=DATA / 'service.log'))
        return 1
    state = check()
    for problem in state['problems']:
        print(problem)
    if not state['ok']:
        return 1
    print('\n' + say('Done. Recollie is running: {page}\n{where}\n'
                     'It is reading your conversation history now, which can take a few minutes. Restart open agents so that they see the memory.\n'
                     'Language, agents and who does the background work can be changed under Settings.', page=state['page'],
                     where=say('You find it in the Start menu; stop.bat ends it.') if WINDOWS else say('It is among your programs as Recollie; ./stop.sh ends it.')))
    if hiding:  # what was kept until now goes as well, and only the service may write into the records
        change = urllib.request.Request(state['page'] + '/api/v3/settings', json.dumps({'secrets': 'hide', 'again': True}).encode(), {'Content-Type': 'application/json', 'X-Recollie-Token': (DATA / 'api-token.txt').read_text().strip()})
        try:
            urllib.request.urlopen(change, timeout=600).close()
        except OSError as error:
            print(error)
    if not given.no_browser and not quiet:
        import webbrowser
        webbrowser.open(state['page'])
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ('--yes', '--who', '--check', '--back', '--uninstall', '--no-start', '--no-browser'):
        parser.add_argument(flag, action='store_true')
    for name in ('--language', '--name', '--agents', '--others', '--ai', '--folders'):
        parser.add_argument(name)
    for name in ('--install', '--sign-in'):
        parser.add_argument(name, choices=tuple(ai.PROVIDERS))
    parser.add_argument('--port', type=int)
    parser.add_argument('--secrets', choices=('hide', 'keep'))
    parser.add_argument('--meaning', choices=('yes', 'no'))
    parser.add_argument('--autostart', choices=('yes', 'no'))
    given = parser.parse_args()
    if given.who or given.check:
        state = check() if given.check else who()
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return int(given.check and not state['ok'])
    if given.install or given.sign_in:
        return (install(given.install) if given.install else 0) or (sign_in(given.sign_in) if given.sign_in else 0)
    if given.back:
        return back()
    return uninstall() if given.uninstall else configure(given)


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    sys.exit(main())
