"""What an agent starts when a session begins and with every message of the person: it asks Recollie whether something in the memory fits, and says it.

    recall_hook.py claude|codex|cursor|copilot|antigravity|hermes [event]

The event comes as JSON on the standard input, and the answer goes out the same way; every agent has its own words for both. Whatever goes
wrong, it says nothing and ends well: a message must never wait for the memory or be refused because of it.
"""
import http.client
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {'claude': 'Claude Code', 'codex': 'Codex', 'cursor': 'Cursor', 'copilot': 'Copilot', 'antigravity': 'Antigravity', 'hermes': 'Hermes'}
BEGINS, WRITES = ('SessionStart', 'sessionStart'), ('UserPromptSubmit', 'beforeSubmitPrompt', 'userPromptSubmitted', 'PreInvocation', 'pre_llm_call')


def first(event, *names):
    """The first of these that says something."""
    for name in names:
        value = event.get(name)
        if isinstance(value, list):
            value = next(iter(value), '')
        if value and isinstance(value, str):
            return value
    return ''


def read(event, agent, name):
    """(the events that Recollie is asked about, what the person wrote, the folder, the session)"""
    more = event.get('extra') if isinstance(event.get('extra'), dict) else {}
    name = name or first(event, 'hook_event_name', 'hookEventName')
    asked = ['SessionStart'] if name in BEGINS else ['UserPromptSubmit'] if name in WRITES else []
    if agent == 'hermes' and more.get('is_first_turn'):  # it listens to nobody when a session begins
        asked = ['SessionStart', *asked]
    return asked, first(event, 'prompt', 'lastUserInput') or first(more, 'user_message'), first(more, 'terminal_cwd') or first(event, 'cwd', 'workspace_roots', 'workspacePaths'), \
        first(event, 'session_id', 'sessionId', 'conversation_id', 'conversationId')


def shaped(agent, name, text):
    """The answer in the form this agent reads."""
    if agent == 'cursor':
        return {'additional_context': text}
    if agent == 'copilot':
        return {'additionalContext': text}
    if agent == 'antigravity':
        return {'injectSteps': [{'systemMessage': {'systemMessage': text}}]}
    if agent == 'hermes':
        return {'context': text}
    return {'hookSpecificOutput': {'hookEventName': name, 'additionalContext': text}}


def main():
    event = json.loads(sys.stdin.buffer.read().decode('utf-8-sig', 'replace'))
    agent, name = (sys.argv[1:] + ['', ''])[:2]
    asked, prompt, cwd, session = read(event, agent, name)
    if not asked or agent not in NAMES:
        return
    sys.path.insert(0, str(ROOT))
    from backend.paths import PORT
    token, said = (ROOT / 'data' / 'api-token.txt').read_text().strip(), []
    for one in asked:
        service = http.client.HTTPConnection('127.0.0.1', PORT, timeout=.5)
        service.connect()
        service.sock.settimeout(2.5)
        service.request('POST', '/api/recall', json.dumps({'event': one, 'prompt': prompt[:20000], 'cwd': cwd, 'session': session, 'agent': NAMES[agent]}).encode(),
                        {'Content-Type': 'application/json', 'X-Recollie-Token': token})
        answer = service.getresponse()
        said.append(json.loads(answer.read()).get('text') if answer.status == 200 else '')
    text = '\n'.join(filter(None, said))
    if text:
        print(json.dumps(shaped(agent, asked[-1], text)))


if __name__ == '__main__':
    try:
        main()
    except Exception:  # noqa: BLE001 - see above
        pass
