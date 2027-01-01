"""Connecting agents: what was in their settings stays, twice is the same as once, and taking out leaves nothing behind.

Everything happens in a home folder made for the test; the real one is never read."""
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CODEX = 'model = "x"\nnotify = ["mine", "a"]\n\n# my servers\n[mcp_servers.gabios]\ncommand = "old"\nargs = ["old.py"]\nenabled_tools = ["memory_context"]\ndisabled_tools = ["memory_record"]\n\n[mcp_servers.other]\ncommand = "o"\n\n[tui]\ny = 1\n'
HERMES = '# header\nmodel: x\nmcp_servers:\n  # keep me\n  other:\n    command: o\n  gabios:\n    command: old\n    args: ["old.py"]\nlast: 1\n'

HERMES_PLACE = 'AppData/Local/hermes' if os.name == 'nt' else '.hermes'
PROGRAMS = 'AppData/Roaming' if os.name == 'nt' else 'Library/Application Support' if sys.platform == 'darwin' else '.config'


class ConnectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='Recollie ığüşöç ')
        self.addCleanup(folder.cleanup)
        self.home, self.backup = Path(folder.name) / 'home', Path(folder.name) / 'backup'
        self.put('.codex/config.toml', CODEX)
        self.put('.gemini/config/mcp_config.json', '{"mcpServers": {"gabios": {"command": "old"}, "other": {"command": "o"}}}')
        self.put('.gemini/GEMINI.md', 'Mine.\n\n<!-- GABIOS_MEMORY_START -->\nold\n<!-- GABIOS_MEMORY_END -->\n')
        self.put(HERMES_PLACE + '/config.yaml', HERMES)
        self.put('.claude/CLAUDE.md', '# Mine\r\nBe brief.\r\n')

    def path(self, name):
        return self.home / name

    def put(self, name, text):
        self.path(name).parent.mkdir(parents=True, exist_ok=True)
        self.path(name).write_bytes(text.encode('utf-8'))

    def text(self, name):
        return self.path(name).read_bytes().decode('utf-8')

    def run_connect(self, wanted=None, remove=False):
        code = ('import sys, json; from pathlib import Path; sys.path.insert(0, "scripts"); import connect; from backend import claude_client\n'
                'claude_client.find_cli = lambda: None; base = Path(sys.argv[1]); connect.BACKUP = base / "backup"; connect.NOTIFY = base / "notify.json"; connect.ROOT = base\n'
                'print(json.dumps(connect.connect(*json.loads(sys.argv[2]))))')
        done = subprocess.run([sys.executable, '-c', code, str(self.home.parent), json.dumps([wanted, remove])], cwd=ROOT, capture_output=True, encoding='utf-8',
                              env={**os.environ, 'RECOLLIE_HOME': str(self.home), 'PYTHONIOENCODING': 'utf-8'})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def snapshot(self):
        return {str(path.relative_to(self.home)): path.read_bytes() for path in self.home.rglob('*') if path.is_file()}

    def test_settings_of_the_person_stay_and_the_old_name_goes(self):
        result = self.run_connect()
        self.assertEqual({key: result[key] for key in ('codex', 'antigravity', 'hermes')}, dict.fromkeys(('codex', 'antigravity', 'hermes'), 'connected'))
        codex = tomllib.loads(self.text('.codex/config.toml'))
        self.assertEqual((set(codex['mcp_servers']), codex['model'], codex['tui']), ({'other', 'recollie'}, 'x', {'y': 1}))
        self.assertNotIn('memory_record', codex['mcp_servers']['recollie']['enabled_tools'])  # the person had switched it off
        self.assertIn('memory_session_open', codex['mcp_servers']['recollie']['enabled_tools'])
        self.assertIn('# my servers', self.text('.codex/config.toml'))
        self.assertEqual(json.loads((self.home.parent / 'notify.json').read_text()), ['mine', 'a'])
        hermes = self.text(HERMES_PLACE + '/config.yaml')
        self.assertEqual((set(yaml.safe_load(hermes)['mcp_servers']), yaml.safe_load(hermes)['last']), ({'other', 'recollie'}, 1))
        self.assertIn('# keep me', hermes)
        self.assertEqual(set(json.loads(self.text('.gemini/config/mcp_config.json'))['mcpServers']), {'other', 'recollie'})
        self.assertTrue(self.text('.gemini/GEMINI.md').startswith('Mine.\n\n<!-- RECOLLIE_MEMORY_START -->'))
        self.assertNotIn('GABIOS', self.text('.gemini/GEMINI.md'))
        self.assertTrue(self.text('.claude/CLAUDE.md').startswith('# Mine\r\nBe brief.\r\n\r\n<!-- RECOLLIE'))  # its line ends too
        before = self.snapshot()
        self.run_connect()
        self.assertEqual(self.snapshot(), before)

    def test_taking_out_leaves_what_was_the_persons(self):
        self.run_connect()
        self.run_connect(remove=True)
        self.assertEqual(self.text('.claude/CLAUDE.md'), '# Mine\r\nBe brief.\r\n')
        self.assertEqual(self.text('.gemini/GEMINI.md'), 'Mine.\n')
        codex = tomllib.loads(self.text('.codex/config.toml'))
        self.assertEqual((codex['notify'], set(codex['mcp_servers'])), (['mine', 'a'], {'other'}))
        self.assertEqual(set(yaml.safe_load(self.text(HERMES_PLACE + '/config.yaml'))['mcp_servers']), {'other'})
        for name in ('.codex/AGENTS.md', 'AppData/Local/hermes/SOUL.md', '.codex/skills/recollie-shared-memory'):
            self.assertFalse(self.path(name).exists(), name)

    def test_the_hook_stands_beside_those_of_the_person(self):
        mine = {'hooks': {'UserPromptSubmit': [{'hooks': [{'type': 'command', 'command': 'mine'}]}], 'Stop': []}, 'theme': 'x'}
        self.put('.claude/settings.json', json.dumps(mine))
        self.run_connect(['claude', 'codex'])
        first = self.snapshot()
        self.run_connect(['claude', 'codex'])
        self.assertEqual(self.snapshot(), first)
        claude, codex = (json.loads(self.text(name)) for name in ('.claude/settings.json', '.codex/hooks.json'))
        self.assertEqual((claude['theme'], claude['hooks']['UserPromptSubmit'][0]), ('x', mine['hooks']['UserPromptSubmit'][0]))
        self.assertEqual(claude['hooks']['UserPromptSubmit'][1]['hooks'][0]['args'][-1], 'claude')
        self.assertEqual(set(codex['hooks']), {'SessionStart', 'UserPromptSubmit'})
        self.run_connect(['claude', 'codex'], remove=True)
        self.assertEqual(json.loads(self.text('.claude/settings.json')), mine)
        self.assertFalse(self.path('.codex/hooks.json').exists())

    def test_settings_that_cannot_be_read_stay_and_the_rest_is_connected(self):
        self.put('.codex/hooks.json', '{ // mine\n}')
        self.assertIn('only when the agent asks', self.run_connect(['codex'])['codex'])
        self.assertEqual(self.text('.codex/hooks.json'), '{ // mine\n}')
        self.assertIn('[mcp_servers.recollie]', self.text('.codex/config.toml'))

    def test_only_the_chosen_ones_and_an_unreadable_file_stays(self):
        self.put('.codex/config.toml', 'broken = [')
        before = self.snapshot()
        result = self.run_connect(['codex'])
        self.assertEqual(list(result), ['codex'])
        self.assertTrue(result['codex'].startswith('failed'))
        self.assertEqual(self.snapshot(), before)

    def test_the_other_agents_get_the_hook_in_their_own_form(self):
        for folder in (PROGRAMS + '/Cursor/User/globalStorage', '.copilot'):
            self.path(folder).mkdir(parents=True)
        self.put('.cursor/hooks.json', json.dumps({'version': 1, 'hooks': {'beforeSubmitPrompt': [{'command': 'mine'}], 'stop': [{'command': 'mine'}]}}))
        self.put('.gemini/config/hooks.json', json.dumps({'mine': {'Stop': [{'type': 'command', 'command': 'mine'}]}}))
        agents = ['cursor', 'copilot', 'antigravity', 'hermes']
        self.assertEqual(self.run_connect(agents), dict.fromkeys(agents, 'connected'))
        once = self.snapshot()
        self.run_connect(agents)
        self.assertEqual(self.snapshot(), once)
        cursor, copilot, antigravity = (json.loads(self.text(name)) for name in ('.cursor/hooks.json', '.copilot/hooks/recollie.json', '.gemini/config/hooks.json'))
        self.assertEqual([one['command'] == 'mine' for one in cursor['hooks']['beforeSubmitPrompt']], [True, False])
        self.assertEqual((set(cursor['hooks']), set(copilot['hooks'])), ({'beforeSubmitPrompt', 'stop', 'sessionStart'}, {'sessionStart', 'userPromptSubmitted'}))
        self.assertEqual((set(antigravity), set(antigravity['recollie'])), ({'mine', 'recollie'}, {'SessionStart', 'PreInvocation'}))
        hermes = yaml.safe_load(self.text(HERMES_PLACE + '/config.yaml'))
        self.assertIn('recall_hook.py', hermes['hooks']['pre_llm_call'][0]['command'])
        self.put(HERMES_PLACE + '/config.yaml', yaml.safe_dump(hermes))  # Hermes writes its settings anew
        self.assertEqual(self.run_connect(agents, True), dict.fromkeys(agents, 'disconnected'))
        self.assertEqual(json.loads(self.text('.cursor/hooks.json'))['hooks'], {'beforeSubmitPrompt': [{'command': 'mine'}], 'stop': [{'command': 'mine'}]})
        self.assertEqual(set(json.loads(self.text('.gemini/config/hooks.json'))), {'mine'})
        self.assertFalse(self.path('.copilot/hooks/recollie.json').exists())
        self.assertFalse(yaml.safe_load(self.text(HERMES_PLACE + '/config.yaml'))['hooks'])

    def test_hooks_that_hermes_has_already_stay(self):
        self.put(HERMES_PLACE + '/config.yaml', HERMES + 'hooks:\n  pre_llm_call:\n    - command: mine\n')
        self.assertIn('hooks of its own', self.run_connect(['hermes'])['hermes'])
        self.assertEqual(yaml.safe_load(self.text(HERMES_PLACE + '/config.yaml'))['hooks'], {'pre_llm_call': [{'command': 'mine'}]})

    def test_a_rule_somebody_wrote_for_it_is_enough(self):
        self.put('.claude/CLAUDE.md', 'Ask C:/x/scripts/memory_cli.py first.\n')
        self.run_connect(['claude'])
        self.assertEqual(self.text('.claude/CLAUDE.md'), 'Ask C:/x/scripts/memory_cli.py first.\n')

    def test_the_editors_get_it_and_give_it_back(self):
        self.put('.cursor/mcp.json', '{"mcpServers": {"other": {"command": "o"}}}')
        self.put(PROGRAMS + '/Cursor/User/globalStorage/state.vscdb', '')
        self.put('.copilot/config.json', '{}')
        self.put(PROGRAMS + '/Code/User/mcp.json', '{"servers": {}, "inputs": []}')
        self.put('.local/share/opencode/opencode.db', '')
        self.put('.config/opencode/opencode.json', '{"theme": "mine"}')
        self.put(PROGRAMS + '/Claude/claude_desktop_config.json', '{"globalShortcut": "x"}')
        before = self.snapshot()
        result = self.run_connect(['cursor', 'copilot', 'opencode', 'claude-desktop'])
        self.assertEqual(result, dict.fromkeys(('cursor', 'copilot', 'opencode', 'claude-desktop'), 'connected'))
        read = lambda name: json.loads(self.text(name))
        self.assertEqual(set(read('.cursor/mcp.json')['mcpServers']), {'other', 'recollie'})
        self.assertEqual(read('.copilot/mcp-config.json')['mcpServers']['recollie']['tools'], ['*'])
        self.assertEqual((read(PROGRAMS + '/Code/User/mcp.json')['servers']['recollie']['type'], read(PROGRAMS + '/Code/User/mcp.json')['inputs']), ('stdio', []))
        self.assertEqual((read('.config/opencode/opencode.json')['theme'], read('.config/opencode/opencode.json')['mcp']['recollie']['enabled']), ('mine', True))
        self.assertEqual(set(read(PROGRAMS + '/Claude/claude_desktop_config.json')), {'globalShortcut', 'mcpServers'})
        plugin = self.text('.config/opencode/plugins/recollie.js')
        self.assertIn('/api/recall', plugin)
        self.assertNotIn("'@", plugin)
        self.run_connect(['cursor', 'copilot', 'opencode', 'claude-desktop'], remove=True)
        self.assertFalse(self.path('.config/opencode/plugins/recollie.js').exists())
        after = self.snapshot()
        for name in before:
            if name.endswith('.json'):
                kept = {key: value for key, value in json.loads(after[name]).items() if value or key in json.loads(before[name])}
                self.assertEqual(kept, json.loads(before[name]), name)
        self.assertFalse([name for name in after if b'recollie' in after[name].lower() and name not in before])

    def test_a_program_that_cannot_be_read_gets_it_only_when_it_is_named(self):
        self.put(PROGRAMS + '/Claude/claude_desktop_config.json', '{}')
        self.assertNotIn('claude-desktop', self.run_connect())

    def test_a_file_with_comments_stays(self):
        self.put('.local/share/opencode/opencode.db', '')
        self.put('.config/opencode/opencode.jsonc', '{\n  // mine\n  "theme": "x"\n}\n')
        self.assertIn('comments', self.run_connect(['opencode'])['opencode'])
        self.assertIn('// mine', self.text('.config/opencode/opencode.jsonc'))


class OldNameTests(unittest.TestCase):
    """An install from before version 3 goes on with its folders."""
    def folders(self, home, **settings):
        env = {key: value for key, value in os.environ.items() if not key.startswith(('RECOLLIE_', 'GABIOS_'))}
        code = 'from backend import paths; print(paths.WORKSPACE and paths.WORKSPACE.name, paths.PORT, sep="|")'
        return subprocess.run([sys.executable, '-c', code], cwd=ROOT, env={**env, 'RECOLLIE_HOME': str(home), **settings}, capture_output=True, text=True).stdout.strip()

    def test_folders(self):
        if (ROOT / 'data' / 'paths.json').exists():
            self.skipTest('this copy has folders of its own')
        with tempfile.TemporaryDirectory() as home:
            self.assertEqual(self.folders(home), 'None|8790')
            (Path(home) / 'GabiWorkspace' / 'Ai Hafıza' / 'Gabi').mkdir(parents=True)
            self.assertEqual(self.folders(home), 'GabiWorkspace|8790')
            self.assertEqual(self.folders(home, GABIOS_PORT='9001'), 'GabiWorkspace|9001')


if __name__ == '__main__':
    unittest.main()
