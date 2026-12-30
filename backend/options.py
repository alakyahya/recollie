"""What the person chose: language, agents, folders and who does which work. Everything stands in data/settings.json.

An answer that was never given has its usual value, so an older install without the file works as before.
"""
import json
import os
import threading
import time
from pathlib import Path

from .paths import HOME, LOCAL, ROAMING, ROOT, WINDOWS, WORKSPACE, setting

FILE = Path(setting('SETTINGS') or ROOT / 'data' / 'settings.json')
# Which agents there are, and where each of them keeps its conversations.
_CODE = ROAMING / 'Code' / 'User'
AGENTS = {
    'claude': ('Claude', (HOME / '.claude',)),
    'codex': ('Codex', (HOME / '.codex', HOME / 'Documents' / 'Codex')),
    'antigravity': ('Antigravity', (HOME / '.gemini', HOME / 'Documents' / 'antigravity')),
    'cursor': ('Cursor', (ROAMING / 'Cursor' / 'User' / 'globalStorage',)),
    'copilot': ('Copilot', (HOME / '.copilot', _CODE / 'globalStorage' / 'emptyWindowChatSessions', _CODE / 'workspaceStorage')),
    'opencode': ('OpenCode', (HOME / '.local' / 'share' / 'opencode',)),
    'ollama': ('Ollama', (HOME / '.ollama', LOCAL / 'Ollama')),
    'hermes': ('Hermes', (LOCAL / 'hermes' if WINDOWS else HOME / '.hermes',)),
}
_SIGN = {'copilot': 2}  # every VS Code has the third folder, also without Copilot
# Programs whose conversations Recollie cannot read, but which can be given the memory: name, what shows that one is there, its list of servers.
OTHERS = {
    'claude-desktop': ('Claude Desktop', ROAMING / 'Claude', ROAMING / 'Claude' / 'claude_desktop_config.json'),
    'windsurf': ('Windsurf', HOME / '.codeium' / 'windsurf', HOME / '.codeium' / 'windsurf' / 'mcp_config.json'),
    'cline': ('Cline', _CODE / 'globalStorage' / 'saoudrizwan.claude-dev', _CODE / 'globalStorage' / 'saoudrizwan.claude-dev' / 'settings' / 'cline_mcp_settings.json'),
    'roo': ('Roo Code', _CODE / 'globalStorage' / 'rooveterinaryinc.roo-cline', _CODE / 'globalStorage' / 'rooveterinaryinc.roo-cline' / 'settings' / 'mcp_settings.json'),
    'kiro': ('Kiro', HOME / '.kiro', HOME / '.kiro' / 'settings' / 'mcp.json'),
    'qwen': ('Qwen Code', HOME / '.qwen', HOME / '.qwen' / 'settings.json'),
    'lmstudio': ('LM Studio', HOME / '.lmstudio', HOME / '.lmstudio' / 'mcp.json'),
}
# Found and named when the computer is looked through, although Recollie can do nothing for them yet.
SEEN = {'Zed': ROAMING / 'Zed', 'Continue': HOME / '.continue', 'Aider': HOME / '.aider.conf.yml', 'Goose': HOME / '.config' / 'goose',
        'Trae': ROAMING / 'Trae', 'Amp': HOME / '.config' / 'amp', 'Factory Droid': HOME / '.factory', 'Junie': HOME / '.junie', 'Jan': ROAMING / 'Jan'}
# Where it stands that a program has the memory. Ollama only answers: there is nothing to connect it to.
LINKED = {
    'claude': (HOME / '.claude.json', HOME / '.claude' / 'CLAUDE.md'), 'codex': (HOME / '.codex' / 'config.toml',),
    'antigravity': (HOME / '.gemini' / 'config' / 'mcp_config.json',), 'cursor': (HOME / '.cursor' / 'mcp.json',), 'copilot': (HOME / '.copilot' / 'mcp-config.json',),
    'opencode': (HOME / '.config' / 'opencode' / 'opencode.json', HOME / '.config' / 'opencode' / 'opencode.jsonc', HOME / '.config' / 'opencode' / 'AGENTS.md'),
    'hermes': (AGENTS['hermes'][1][0] / 'config.yaml',), **{key: (config,) for key, (_, _, config) in OTHERS.items()},
}
live = False  # the service itself sets it (launch.py), and only then may a choice in the settings change the files of the agents
restart = threading.Event()  # what is read, and from where, is settled when the service starts; launch.py looks here
_lock = threading.Lock()
_kept = {'mark': None, 'value': {}}


def load():
    """The settings. The file is looked at twice a second at most; what Recollie itself saves counts at once."""
    now = time.monotonic()
    if _kept['mark'] is not None and _kept.get('file') == FILE and 0 <= now - _kept.get('at', 0) < 0.5:
        return _kept['value']
    _kept.update(at=now, file=FILE)
    try:
        mark = FILE.stat().st_mtime_ns
    except OSError:
        return {}
    if _kept['mark'] != mark:
        try:
            value = json.loads(FILE.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            return _kept['value']
        _kept.update(mark=mark, value=value if isinstance(value, dict) else {})
    return _kept['value']


def save(**changes):
    with _lock:
        value = {**load(), **changes}
        FILE.parent.mkdir(exist_ok=True)
        fresh = FILE.with_suffix('.tmp')
        fresh.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(fresh, FILE)
        _kept['mark'] = None
    return value


def installed(agent):
    return any(place.is_dir() for place in AGENTS[agent][1][:_SIGN.get(agent)])


def others_here():
    return [key for key, (_, folder, _) in OTHERS.items() if folder.is_dir()]


def others():
    """Programs that get the memory although their conversations cannot be read. Nobody has it unless the person says so."""
    return [key for key in OTHERS if key in (load().get('others') or []) and OTHERS[key][1].is_dir()]


def connected(key):
    """Whether this copy of Recollie stands in the settings of a program."""
    for path in LINKED.get(key, ()):
        try:
            if str(ROOT).lower() in path.read_text(encoding='utf-8-sig', errors='replace').replace('\\\\', '\\').lower():
                return True
        except OSError:
            continue
    return False


def agents():
    """The agents whose conversations are read: the chosen ones, or all there are."""
    chosen = load().get('agents')
    return [key for key in AGENTS if chosen is None or key in chosen]


def folders():
    """Work folders whose files can be found, too. Nobody has to name one: conversations are found without them."""
    chosen = load().get('folders')
    if chosen is None:
        return [str(WORKSPACE)] if WORKSPACE else []
    return [str(folder) for folder in chosen]


def place(folder):
    """A folder in the form in which two of them can be compared."""
    return os.path.normpath(str(folder or '').removeprefix('\\\\?\\')).lower().replace('/', '\\').rstrip('\\')


def unread():
    """Folders whose conversations stay out of the memory."""
    return [str(folder) for folder in load().get('unread') or []]


def secrets():
    """'hide': keys and passwords never come into the memory. 'keep': they do, because the person wants their agents to know them."""
    return 'keep' if load().get('secrets') == 'keep' else 'hide'


def places():
    """The folders of the agents themselves."""
    return {str(place) for _, folders_ in AGENTS.values() for place in folders_}


def roots():
    return [str(place) for key in agents() for place in AGENTS[key][1]] + folders()


def timezone_name():
    """The time zone of this computer, unless another one was chosen. Windows has names of its own for them."""
    from zoneinfo import ZoneInfo
    try:
        return ZoneInfo(load()['timezone']).key
    except Exception:  # none was chosen, or nobody knows it
        pass
    try:
        import tzlocal
        return ZoneInfo(tzlocal.get_localzone_name()).key
    except Exception:
        return 'UTC'
