"""The tests never see the choices of the person whose copy this is. The words they compare are the Turkish ones."""
import os
from pathlib import Path

os.environ['RECOLLIE_SETTINGS'] = str(Path(__file__).with_name('settings.json'))

from backend import lang  # after the line above: it reads the settings

lang.computer = lambda: 'tr'  # a test with settings of its own speaks Turkish on every computer, too
