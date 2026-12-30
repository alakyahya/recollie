"""Reading Cursor, Copilot and OpenCode. The files here have the form these programs write; nothing of this computer is read."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.sources import local_path, read_source


class ReaderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def put(self, name, *lines):
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(line if isinstance(line, str) else json.dumps(line) for line in lines), encoding='utf-8')
        return path

    def said(self, one):
        return [(t['role'], t['text']) for t in one['turns']]

    def test_an_address_becomes_a_folder(self):
        self.assertEqual(local_path('file:///c%3A/My%20Work/app'), 'c:\\My Work\\app')
        self.assertEqual(local_path('file:///home/ada/app'), '/home/ada/app')
        self.assertEqual(local_path('C:\\Work'), 'C:\\Work')

    def test_a_chat_of_vs_code_is_replayed(self):
        self.put('ws/workspace.json', {'folder': 'file:///home/ada/garden'})
        first = {'sessionId': 's1', 'creationDate': 1760000000000, 'requests': [{'message': {'text': 'Plan the beds'}, 'timestamp': 1760000000000, 'response': []}]}
        path = self.put('ws/chatSessions/s1.jsonl', {'kind': 0, 'v': first}, {'kind': 1, 'k': ['customTitle'], 'v': 'Garden beds'},
                        {'kind': 2, 'k': ['requests', 0, 'response'], 'v': [{'value': 'Three beds.'}, {'kind': 'toolInvocationSerialized', 'value': 'hidden'}]},
                        {'kind': 2, 'k': ['requests'], 'v': [{'message': 'And water?', 'timestamp': 1760000100000, 'response': [{'kind': 'markdownContent', 'content': {'value': 'Drip lines.'}}]}]})
        one, = read_source(path)
        self.assertEqual((one['agent'], one['id'], one['title'], one['cwd'], one['complete']), ('Copilot', 's1', 'Garden beds', '/home/ada/garden', True))
        self.assertEqual(self.said(one), [('user', 'Plan the beds'), ('assistant', 'Three beds.'), ('user', 'And water?'), ('assistant', 'Drip lines.')])
        path.write_text(path.read_text() + '\n{"kind": 1, "k": ["cust', encoding='utf-8')  # still being written
        one, = read_source(path)
        self.assertEqual((len(one['turns']), one['complete']), (4, False))
        older = self.put('ws/chatSessions/s0.json', {**first, 'sessionId': 's0'})
        self.assertEqual(self.said(read_source(older)[0]), [('user', 'Plan the beds')])

    def test_the_command_line_of_copilot(self):
        event = lambda kind, data, **more: {'type': kind, 'data': data, 'timestamp': '2026-05-01T10:00:00Z', **more}
        self.put('.copilot/session-state/abc/workspace.yaml', 'id: abc\nname: Water plan')
        path = self.put('.copilot/session-state/abc/events.jsonl', event('session.start', {'sessionId': 'abc', 'context': {'cwd': '/home/ada/garden'}}),
                        event('user.message', {'content': 'How much water?'}), event('user.message', {'content': 'skill text', 'source': 'skill'}),
                        event('assistant.message', {'content': 'Ten litres.'}), event('assistant.message', {'content': 'helper', 'parentToolCallId': 't'}))
        one, = read_source(path)
        self.assertEqual((one['agent'], one['id'], one['title'], one['cwd']), ('Copilot', 'abc', 'Water plan', '/home/ada/garden'))
        self.assertEqual(self.said(one), [('user', 'How much water?'), ('assistant', 'Ten litres.')])

    def test_cursor_reads_only_what_changed(self):
        path = self.base / 'state.vscdb'
        put = lambda db, key, value: db.execute('insert or replace into cursorDiskKV values(?,?)', (key, json.dumps(value)))
        with closing(sqlite3.connect(path)) as db:
            db.execute('create table cursorDiskKV(key text unique, value blob)')
            db.execute('create table ItemTable(key text unique, value blob)')
            head = {'composerId': 'c1', 'workspaceIdentifier': {'uri': {'fsPath': '/home/ada/garden'}}}
            db.execute('insert into ItemTable values(?,?)', ('composer.composerHeaders', json.dumps({'allComposers': [head]})))
            put(db, 'composerData:c1', {'composerId': 'c1', 'name': 'Seeds', 'createdAt': 1760000000000, 'fullConversationHeadersOnly': [{'bubbleId': 'a'}, {'bubbleId': 'b'}]})
            put(db, 'bubbleId:c1:a', {'type': 1, 'text': 'Which seeds?', 'createdAt': '2026-05-01T10:00:00Z'})
            put(db, 'bubbleId:c1:b', {'type': 2, 'text': 'Beans.'})
            put(db, 'composerData:c0', {'composerId': 'c0', 'conversation': [{'type': 1, 'text': 'An older form'}]})
            db.commit()
            found = {one['id']: one for one in read_source(path)}
            self.assertEqual((found['c1']['agent'], found['c1']['title'], found['c1']['cwd']), ('Cursor', 'Seeds', '/home/ada/garden'))
            self.assertEqual(self.said(found['c1']), [('user', 'Which seeds?'), ('assistant', 'Beans.')])
            self.assertEqual(self.said(found['c0']), [('user', 'An older form')])
            self.assertEqual(list(read_source(path)), [])
            put(db, 'composerData:c0', {'composerId': 'c0', 'conversation': [{'type': 1, 'text': 'An older form'}, {'type': 2, 'text': 'Yes'}]})
            db.commit()
            self.assertEqual([one['id'] for one in read_source(path)], ['c0'])

    def test_opencode(self):
        path = self.base / 'opencode.db'
        with closing(sqlite3.connect(path)) as db:
            db.execute('create table session(id, title, directory, parent_id, time_created)')
            db.execute('create table message(id, session_id, data, time_created)')
            db.execute('create table part(id, message_id, data)')
            db.executemany('insert into session values(?,?,?,?,?)', [('s', 'Fence', '/home/ada/garden', None, 1760000000000), ('h', 'Child session - 1', '/home/ada/garden', 's', 1760000001000)])
            db.executemany('insert into message values(?,?,?,?)', [('m1', 's', '{"role":"user"}', 1760000000000), ('m2', 's', '{"role":"assistant"}', 1760000002000), ('m3', 'h', '{"role":"user"}', 1760000001000)])
            db.executemany('insert into part values(?,?,?)', [('p1', 'm1', '{"type":"text","text":"Build a fence"}'), ('p2', 'm1', '{"type":"text","text":"file dump","synthetic":true}'),
                                                             ('p3', 'm2', '{"type":"tool","text":"no"}'), ('p4', 'm2', '{"type":"text","text":"Of wood."}'), ('p5', 'm3', '{"type":"text","text":"Measure"}')])
            db.commit()
        found = {one['id']: one for one in read_source(path)}
        self.assertEqual((found['s']['agent'], found['s']['title'], found['s']['cwd']), ('OpenCode', 'Fence', '/home/ada/garden'))
        self.assertEqual(self.said(found['s']), [('user', 'Build a fence'), ('assistant', 'Of wood.')])
        self.assertEqual(found['h'].get('parent'), 's')


if __name__ == '__main__':
    unittest.main()
