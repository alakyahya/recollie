"""Where Recollie looks on this machine.

Every user-specific location derives from the home folder. Defaults follow the account,
so a fresh install needs no configuration. To move things, set RECOLLIE_HOME / RECOLLIE_PORT, or write
data/paths.json as {"home": "...", "port": 8790}. What the person chooses in the interface is in options.py.

The project was called GabiOS before version 3. An install from that time keeps its folders, and its GABIOS_ variables go on working.
"""
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _configured():
    try:
        return json.loads((ROOT / 'data' / 'paths.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


_CONFIG = _configured()


def setting(name):
    """An environment variable of this program, also under the name it had before version 3."""
    return os.environ.get('RECOLLIE_' + name) or os.environ.get('GABIOS_' + name)


def _pick(name, key, default):
    value = setting(name) or _CONFIG.get(key)
    return Path(value) if value else default


HOME = _pick('HOME', 'home', Path.home())
_OLD = HOME / 'GabiWorkspace'
WORKSPACE = _pick('WORKSPACE', 'workspace', _OLD if _OLD.is_dir() else None)  # the one work folder that older installs had, or None
PORT = int(setting('PORT') or _CONFIG.get('port') or 8790)
PAGE = f'http://127.0.0.1:{PORT}'
WINDOWS, MAC = os.name == 'nt', sys.platform == 'darwin'
# Where programs keep what belongs to this person: on this computer alone, and their settings.
LOCAL = HOME / ('AppData/Local' if WINDOWS else 'Library/Application Support' if MAC else '.local/share')
ROAMING = HOME / ('AppData/Roaming' if WINDOWS else 'Library/Application Support' if MAC else '.config')
SCRIPTS = ROOT / '.venv' / ('Scripts' if WINDOWS else 'bin')
PYTHON = SCRIPTS / ('python.exe' if WINDOWS else 'python')
QUIET = {'creationflags': 0x08000000} if WINDOWS else {}  # CREATE_NO_WINDOW: a program that is asked something shows no console


def owner_name():
    """How the interface greets its owner, from data/profile.json {"display_name": "..."}; empty when unset."""
    try:
        return str(json.loads((ROOT / 'data' / 'profile.json').read_text(encoding='utf-8')).get('display_name', '')).strip()
    except (OSError, ValueError, AttributeError):
        return ''


def which(program):
    """Where a program is. A service that was started at the sign-in of a Mac or of Linux knows only the folders of the system."""
    found = shutil.which(program)
    if found or WINDOWS:
        return found
    return shutil.which(program, path=os.pathsep.join(map(str, (HOME / '.local' / 'bin', '/opt/homebrew/bin', '/usr/local/bin', HOME / '.npm-global' / 'bin', HOME / 'bin'))))


def real(folder):
    """A folder that was only written down to be compared (small letters, backslashes) as it is called on the disk; '' when it is not there."""
    if WINDOWS:
        return folder if os.path.isdir(folder) else ''
    path = '/'
    for name in filter(None, str(folder).replace('\\', '/').split('/')):
        if not os.path.isdir(os.path.join(path, name)):
            try:
                name = next((other for other in os.listdir(path) if other.lower() == name.lower()), None)
            except OSError:
                name = None
            if not name:
                return ''
        path = os.path.join(path, name)
    return path if os.path.isdir(path) else ''


def home(*parts):
    """A path under the home folder of the person, as text."""
    return str(HOME.joinpath(*parts))
