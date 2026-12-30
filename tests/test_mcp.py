"""The program that every agent starts: what it says on its way out, without the service."""
import json
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import os

PROGRAM = Path(__file__).resolve().parents[1] / 'scripts' / 'memory_mcp.py'


def talk(*messages, port=9):
    lines = ''.join((m if isinstance(m, str) else json.dumps(m)) + '\n' for m in messages)
    done = subprocess.run([sys.executable, str(PROGRAM)], input=lines, capture_output=True, encoding='utf-8', timeout=60, env={**os.environ, 'RECOLLIE_PORT': str(port)})
    return [json.loads(line) for line in done.stdout.splitlines()]


def ask(id, method, **params):
    return {'jsonrpc': '2.0', 'id': id, 'method': method, 'params': params}


class Service(BaseHTTPRequestHandler):
    seen = []

    def do_GET(self):
        self.seen.append(self.path)
        good = 'conversations' not in self.path
        body = json.dumps({'notes': ['Çiçek']} if good else {'detail': 'Not found here'}).encode()
        self.send_response(200 if good else 404)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class Talk(unittest.TestCase):
    def test_greeting_and_tools(self):
        hello, tools, pong = talk(ask(1, 'initialize', protocolVersion='2025-06-18'), {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, ask(2, 'tools/list'), ask('x', 'ping'))
        self.assertEqual(hello['result']['protocolVersion'], '2025-06-18')
        self.assertIn('memory_context', hello['result']['instructions'])
        self.assertEqual(len(tools['result']['tools']), 10)
        context = tools['result']['tools'][0]
        self.assertEqual((context['name'], context['inputSchema']['required']), ('memory_context', ['query']))
        self.assertEqual(context['inputSchema']['properties']['token_budget'], {'type': 'integer', 'default': 1800, 'title': 'Token Budget'})
        self.assertEqual(pong, {'jsonrpc': '2.0', 'id': 'x', 'result': {}})

    def test_an_unknown_version_gets_the_newest(self):
        self.assertEqual(talk(ask(1, 'initialize', protocolVersion='1999-01-01'))[0]['result']['protocolVersion'], '2025-11-25')

    def test_what_is_wrong_gets_an_answer_and_ends_nothing(self):
        broken, unknown, missing, kind, alive = talk('{nonsense', ask(1, 'no/such'), ask(2, 'tools/call', name='memory_note', arguments={}),
                                                    ask(3, 'tools/call', name='memory_context', arguments={'query': 'a', 'token_budget': 'many'}), ask(4, 'ping'))
        self.assertEqual((broken['error']['code'], unknown['error']['code'], alive['result']), (-32700, -32601, {}))
        self.assertTrue(missing['result']['isError'] and 'note_id' in missing['result']['content'][0]['text'])
        self.assertTrue(kind['result']['isError'])

    def test_calls_reach_the_service(self):
        service = HTTPServer(('127.0.0.1', 0), Service)
        threading.Thread(target=service.serve_forever, daemon=True).start()
        try:
            good, bad = talk(ask(1, 'tools/call', name='memory_context', arguments={'query': 'ışık & gölge', 'token_budget': '900', 'more': 1}),
                             ask(2, 'tools/call', name='memory_source', arguments={'conversation_hash': 'a/b', 'turn_index': 0}), port=service.server_port)
        finally:
            service.shutdown()
            service.server_close()
        self.assertEqual(json.loads(good['result']['content'][0]['text']), {'notes': ['Çiçek']})
        self.assertIn('budget=900', Service.seen[0])
        self.assertTrue(bad['result']['isError'] and 'Not found here' in bad['result']['content'][0]['text'])
        self.assertIn('/api/conversations/a%2Fb', Service.seen)

    def test_without_the_service_it_says_how_to_start_it(self):
        said = talk(ask(1, 'tools/call', name='memory_status', arguments={}))[0]['result']
        self.assertTrue(said['isError'] and 'not running' in said['content'][0]['text'])
