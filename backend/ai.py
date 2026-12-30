"""Who does the background work: finding the projects, the steward, the daily drawing.

The person chooses for each of them. Nobody steps in for somebody else: when the chosen one cannot be reached the work waits, since the
person's words must not go to a company they did not choose. Claude, Codex and Antigravity are asked through the program the person is
signed in with, Ollama through its local service, and Claude also with an API key (claude_client.py).
"""
import json
import os
import re
import shlex
import signal
import socket
import subprocess
import tempfile
import threading
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

from . import claude_client, options
from .claude_client import ClaudeError as AIError, Declined
from .core import MARK, redact
from .lang import say
from .paths import HOME, LOCAL, MAC, QUIET, WINDOWS, setting, which

JOBS = ('projects', 'steward', 'drawing')
OLLAMA = 'http://127.0.0.1:11434'
STATE = {}  # provider -> what became of the last question
_lock = threading.Lock()
_seen = {}  # what was found out, for a while


def remembered(name, seconds, find):
    at, value = _seen.get(name, (0, None))
    if time.monotonic() - at > seconds or not at:
        value = find()
        _seen[name] = time.monotonic(), value
    return value


def alone(flags=0):
    """How a program is started so that `end` reaches everything it starts itself."""
    return {'creationflags': subprocess.CREATE_NO_WINDOW | flags} if WINDOWS else {'start_new_session': True}


def end(process):
    if WINDOWS:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(process.pid)], capture_output=True, **QUIET)
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError:  # it is gone already
        pass
    process.wait()


def window(arguments, folder):
    """Opens a program where the person can type into it: a window of its own."""
    if WINDOWS:
        return subprocess.Popen(arguments, cwd=folder, creationflags=subprocess.CREATE_NEW_CONSOLE)
    line = f'cd {shlex.quote(str(folder))} && exec {shlex.join(map(str, arguments))}'
    if MAC:
        return subprocess.Popen(['osascript', '-e', 'on run words', '-e', 'tell application "Terminal"', '-e', 'activate', '-e', 'do script (item 1 of words)',
                                 '-e', 'end tell', '-e', 'end run', line], stdout=subprocess.DEVNULL)
    for name, option in (('x-terminal-emulator', '-e'), ('gnome-terminal', '--'), ('konsole', '-e'), ('xfce4-terminal', '-x'), ('kitty', '--'), ('xterm', '-e')):
        if which(name):
            return subprocess.Popen([which(name), option, 'sh', '-c', line], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    raise AIError(say('No window for commands was found. Run this yourself: {command}', command=shlex.join(map(str, arguments))))


def forget():
    _seen.clear()


# ---- programs ---------------------------------------------------------------------
def newest(paths):
    return max((str(path) for path in paths if path.is_file()), key=lambda path: os.stat(path).st_mtime, default=None)


def find_codex():
    explicit = setting('CODEX_CLI')
    if explicit and Path(explicit).is_file():
        return explicit
    # The app brings the program along, more than one version of it.
    return which('codex') or newest([*(LOCAL / 'OpenAI' / 'Codex' / 'bin').glob('*/codex.exe'), HOME / '.codex' / '.sandbox-bin' / 'codex.exe',
                                            LOCAL / 'Programs' / 'OpenAI' / 'Codex' / 'bin' / 'codex.exe', HOME / 'AppData' / 'Roaming' / 'npm' / 'codex.cmd'])


def find_antigravity():
    explicit = setting('AGY_CLI')
    if explicit and Path(explicit).is_file():
        return explicit
    return which('agy') or newest([LOCAL / 'agy' / 'bin' / 'agy.exe'])


def find_ollama():
    return which('ollama') or newest([LOCAL / 'Programs' / 'Ollama' / 'ollama.exe'])


def run(arguments, prompt, timeout, cwd, without=()):
    """The program's answer. When it takes too long, everything it started ends with it."""
    env = {key: value for key, value in os.environ.items() if key not in without}
    with subprocess.Popen(arguments, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env, encoding='utf-8',
                          errors='replace', **alone()) as process:
        try:
            out, err = process.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            end(process)
            raise AIError(say('No answer within {minutes} minutes.', minutes=round(timeout / 60)))
    return process.returncode, out, err


SIGNED_OUT = re.compile(r'sign in again|log ?in again|not logged in|please (?:log|sign) ?in|token_revoked|refresh token|unauthorized|\b401\b|authentication', re.I)
LIMIT = re.compile(r'usage limit|rate.?limit|quota|\b429\b|too many requests', re.I)


def trouble(name, text):
    """What a program says about its failure, in words that help."""
    text = ' '.join(str(text or '').split())
    if SIGNED_OUT.search(text):
        STATE.setdefault(name, {})['signed_out'] = True
        return AIError(say('{name} is signed out. Sign in again under Settings.', name=PROVIDERS[name]['label']))
    if LIMIT.search(text):
        return AIError(say('The usage limit of {name} is reached.', name=PROVIDERS[name]['label']))
    return AIError(say('{name} could not answer: {reason}', name=PROVIDERS[name]['label'], reason=text[-300:] or '?'))


# ---- asking -----------------------------------------------------------------------
def ask_claude(prompt, system, model, effort, timeout, max_tokens):
    return claude_client.ask(prompt, system, model or claude_client.MODEL, effort=effort, timeout=timeout, max_tokens=max_tokens)


def codex_default():
    """The model the person works with in Codex."""
    try:
        return str(tomllib.loads((HOME / '.codex' / 'config.toml').read_text(encoding='utf-8-sig')).get('model') or '')
    except (OSError, ValueError):
        return ''


def ask_codex(prompt, system, model, effort, timeout, max_tokens):
    program = find_codex()
    if not program:
        raise AIError(say('{name} is not installed.', name='Codex'))
    model = model or codex_default()
    with tempfile.TemporaryDirectory(prefix='recollie-codex-', ignore_cleanup_errors=True) as folder:
        answer = Path(folder, 'answer.txt')
        # Without the person's settings: no memory tools, no notification, no rules of a project, and nothing is kept of it.
        code, out, err = run([program, 'exec', '--ephemeral', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check', '-s', 'read-only', '--color', 'never',
                              '-C', folder, '-o', str(answer), '--json', *(['-m', model] if model else []), '-c', f'model_reasoning_effort={effort or "medium"}',
                              '-c', 'project_doc_max_bytes=0', '-'],
                             f'{MARK}\n{system}\n\nAnswer from what is written here alone; run no commands and open no files.\n\n{prompt}', timeout, folder,
                             without=('OPENAI_API_KEY', 'CODEX_API_KEY'))
        text = answer.read_text(encoding='utf-8') if answer.exists() else ''
    if code or not text.strip():
        said = [line for line in out.splitlines() if '"turn.failed"' in line or '"type":"error"' in line]
        raise trouble('codex', said[-1] if said else err or out)
    return text, 0.0


def ask_antigravity(prompt, system, model, effort, timeout, max_tokens):
    program = find_antigravity()
    if not program:
        raise AIError(say('{name} is not installed.', name='Antigravity'))
    message = json.dumps({'event': 'user', 'message': {'role': 'user', 'content':
                          f'{MARK}\n{system}\n\nAnswer from what is written here alone; use no tools and open no files.\n\n{prompt}'}}, ensure_ascii=False)
    with tempfile.TemporaryDirectory(prefix='recollie-agy-', ignore_cleanup_errors=True) as folder:
        code, out, err = run([program, '--print=', '--input-format', 'stream-json', '--output-format', 'stream-json', '--no-server', '--sandbox',
                              *(['--model', model] if model else [])], message + '\n', timeout, folder)
    result = {}
    for line in out.splitlines():
        if '"result"' in line:
            try:
                result = json.loads(line).get('result') or result
            except ValueError:
                continue
    text = result.get('response') or ''
    if result.get('status') != 'SUCCESS' or not text.strip():
        raise trouble('antigravity', result.get('error') or err or out)
    return text, 0.0


def ollama(path, body=None, timeout=5):
    socket.create_connection(('127.0.0.1', 11434), 0.3).close()  # urllib takes two seconds to notice that nobody listens
    request = urllib.request.Request(OLLAMA + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return json.load(answer)


def ask_ollama(prompt, system, model, effort, timeout, max_tokens):
    model = model or next(iter(models('ollama')), {}).get('id')
    if not model:
        raise AIError(say('Ollama has no model yet. Get one with: ollama pull qwen3:8b'))
    # Whatever does not fit is cut off without a word, so the room is asked for, and too much is refused here.
    needed = (len(prompt) + len(system)) // 3 + 500
    reply = min(max_tokens, 8000)
    try:
        info = ollama('/api/show', {'model': model}).get('model_info') or {}
        room = next((int(value) for key, value in info.items() if key.endswith('.context_length')), 8192)
        if needed + 1000 > room:
            raise AIError(say('This is too much text for {model}. Choose a model with a larger context.', model=model))
        answer = ollama('/api/chat', {'model': model, 'stream': False, 'keep_alive': '2m', 'options': {'num_ctx': min(room, needed + reply)},
                                      'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}]}, timeout * 3)
    except urllib.error.HTTPError as error:
        raise trouble('ollama', error.read().decode('utf-8', 'replace'))
    except (OSError, ValueError) as error:
        raise AIError(say('Ollama does not answer: {reason}', reason=error))
    text = re.sub(r'<think>[\s\S]*?</think>', '', (answer.get('message') or {}).get('content') or '').strip()
    if not text:
        raise AIError(say('{name} could not answer: {reason}', name='Ollama', reason=answer.get('done_reason') or '?'))
    return text, 0.0


# ---- who there is -----------------------------------------------------------------
# The commands are the makers' own; on Windows and macOS none of them needs an administrator.
def maker(address, shell='sh'):
    return f'irm {address}.ps1 | iex' if WINDOWS else f'curl -fsSL {address}.sh | {shell}'


PROVIDERS = {
    'claude': {'label': 'Claude', 'ask': ask_claude, 'find': claude_client.find_cli, 'signin': ('auth', 'login'), 'install': maker('https://claude.ai/install', 'bash')},
    'codex': {'label': 'Codex', 'ask': ask_codex, 'find': find_codex, 'signin': ('login',), 'install': maker('https://chatgpt.com/codex/install')},
    'antigravity': {'label': 'Antigravity', 'ask': ask_antigravity, 'find': find_antigravity, 'signin': ('login',), 'install': maker('https://antigravity.google/cli/install', 'bash')},
    'ollama': {'label': 'Ollama', 'ask': ask_ollama, 'find': find_ollama, 'signin': None, 'install': maker('https://ollama.com/install')},
}


def find_models(provider):
    """[{'id': ..., 'name': ..., 'cloud': True when the words leave this computer although the program is a local one}]"""
    if provider == 'claude':
        return [{'id': 'claude-opus-5-6', 'name': 'Opus 5.6'}, {'id': 'claude-sonnet-5-6', 'name': 'Sonnet 5.6'}, {'id': 'claude-haiku-5-5', 'name': 'Haiku 5.5'}]
    if provider == 'codex':
        try:
            listed = json.loads((HOME / '.codex' / 'models_cache.json').read_text(encoding='utf-8')).get('models') or []
        except (OSError, ValueError):
            listed = []
        found = {m['slug']: m.get('display_name') or m['slug'] for m in listed if m.get('slug') and m.get('visibility') == 'list'}
        own = codex_default()
        return [{'id': key, 'name': name} for key, name in ({own: found.get(own, own), **found} if own else found).items()]
    if provider == 'antigravity':
        program = find_antigravity()
        try:
            out = run([program, 'models'], '', 20, HOME)[1] if program else ''
        except (AIError, OSError):
            out = ''
        return [{'id': key.strip(), 'name': name.strip()} for key, tab, name in (line.partition('\t') for line in out.splitlines()) if tab]
    try:
        return [{'id': m['name'], 'name': m['name'], 'cloud': bool(m.get('remote_host')) or m['name'].endswith('cloud')} for m in ollama('/api/tags', timeout=2).get('models') or []]
    except (OSError, ValueError, KeyError):
        return []


def models(provider):
    return remembered('models ' + provider, 20 if provider == 'ollama' else 600, lambda: find_models(provider))


def models_now(provider):
    """The same without waiting: Antigravity needs seconds for its list, so the page gets it a moment later."""
    if provider != 'antigravity' or 'models ' + provider in _seen or not find_antigravity():
        return models(provider)

    def look():
        models(provider)
        claude_client.on_change()
    if not any(thread.name == 'models' for thread in threading.enumerate()):
        threading.Thread(target=look, name='models', daemon=True).start()
    return []


def ready(provider):
    """Whether it can be asked now."""
    if provider == 'claude':
        return bool(claude_client.routes())
    if provider == 'codex':
        return bool(find_codex()) and (HOME / '.codex' / 'auth.json').is_file()
    if provider == 'antigravity':
        return bool(find_antigravity())
    return provider == 'ollama' and bool(models('ollama'))


def choice(job):
    """(provider, model) for this work; the provider 'none' means that nobody does it."""
    chosen = (options.load().get('ai') or {}).get(job) or {}
    provider = chosen.get('provider')
    return (provider if provider in PROVIDERS or provider == 'none' else 'claude'), str(chosen.get('model') or '')


def available(job):
    provider, _ = choice(job)
    return provider != 'none' and ready(provider)


def expected(job):
    """Somebody was chosen for it, though perhaps away just now."""
    provider = ((options.load().get('ai') or {}).get(job) or {}).get('provider')
    return bool(provider and provider != 'none') or provider != 'none' and bool(claude_client.api_key())


def signature(job):
    """How a result says who made it. Claude's models are called by their name alone, as they always were."""
    provider, model = choice(job)
    if provider == 'claude':
        return model or claude_client.MODEL
    return provider + (':' + model if model else '')


def missing(job):
    """Why the work cannot be done now."""
    provider, _ = choice(job)
    if provider == 'none':
        return say('Nobody is chosen for this work. Choose somebody under Settings.')
    return say('{name} cannot be reached. Look under Settings.', name=PROVIDERS[provider]['label'])


def ask(job, prompt, system, effort='medium', timeout=600, max_tokens=32000):
    """(text, cost in dollars) from whoever was chosen for this work. One question at a time."""
    provider, model = choice(job)
    if provider == 'none':
        raise AIError(missing(job))
    state = STATE.setdefault(provider, {'calls': 0, 'last_error': None, 'signed_out': False})
    with _lock:
        try:
            # Somebody who keeps keys and passwords on this computer does not send them away with that.
            answer = PROVIDERS[provider]['ask'](redact(prompt), system, model, effort, timeout, max_tokens)
        except AIError as error:
            state['last_error'] = str(error)
            claude_client.on_change()
            raise
    state.update(calls=state.get('calls', 0) + 1, last_error=None, signed_out=False)
    claude_client.on_change()
    return answer


def ask_json(job, prompt, system, effort='medium', timeout=300):
    text, cost = ask(job, prompt, system, effort=effort, timeout=timeout, max_tokens=16000)  # thinking counts toward the limit
    match = re.search(r'[\[{][\s\S]*[\]}]', text)
    if not match:
        raise AIError(say('The answer held no JSON.'))
    try:
        return json.loads(match.group(0)), cost
    except ValueError as error:
        raise AIError(say('The answer was no valid JSON: {reason}', reason=error))


def status():
    providers = {}
    for key, provider in PROVIDERS.items():
        state = STATE.get(key) or {}
        providers[key] = {'label': provider['label'], 'installed': bool(provider['find']()), 'ready': ready(key), 'signed_out': bool(state.get('signed_out')),
                          'can_sign_in': bool(provider['signin']), 'install': provider['install'], 'models': models_now(key), 'calls': state.get('calls', 0),
                          'last_error': state.get('last_error')}
    return {'jobs': {job: dict(zip(('provider', 'model'), choice(job))) for job in JOBS}, 'providers': providers, 'claude': claude_client.status()}


def choose(chosen):
    """{'drawing': {'provider': 'codex', 'model': ''}, ...}; work that is not named keeps who it has."""
    kept = dict(options.load().get('ai') or {})
    for job, who in chosen.items():
        provider, model = (who or {}).get('provider'), str((who or {}).get('model') or '')
        if job not in JOBS or provider != 'none' and provider not in PROVIDERS:
            raise ValueError(say('This work or assistant is not known.'))
        if not re.fullmatch(r'[\w.:/@-]{0,120}', model):
            raise ValueError(say('This is no name of a model.'))
        kept[job] = {'provider': provider, 'model': model}
    options.save(ai=kept)
    claude_client.on_change()


def sign_in(provider):
    """Opens the program's own sign-in in a window of its own. The person signs in there or in the browser; Recollie sees none of it."""
    entry = PROVIDERS[provider]
    program = entry['find']()
    if not program or not entry['signin']:
        raise AIError(say('{name} is not installed.', name=entry['label']))
    STATE.setdefault(provider, {})['signed_out'] = False
    forget()
    return window([program, *entry['signin']], HOME)
