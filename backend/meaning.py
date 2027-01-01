"""Finds records by what they mean: "authorization" finds the decision about user rights although no word is the same.

A small model that runs on this computer (Ollama, embeddinggemma) turns a text into numbers; texts that mean the same get similar ones.
The words go on counting beside it. Without Ollama or without the model everything works by the words alone, as before.

"meaning" in data/settings.json: false turns it off, true also starts Ollama when it is not running. Without it, the model is used when it is there.
Get the model with: ollama pull embeddinggemma
"""
import http.client
import json
import logging
import subprocess
import threading
import time
import urllib.error
import urllib.request
from array import array
from operator import mul

from . import options
from .paths import QUIET, WINDOWS

LOG = logging.getLogger('recollie')
MODEL = 'embeddinggemma'
DOCUMENT, QUESTION = 'title: {title} | text: {body}', 'task: search result | query: '  # the forms this model was trained with
TABLE = 'CREATE TABLE IF NOT EXISTS note_vectors(id TEXT PRIMARY KEY,mark TEXT,vector BLOB)'
PATIENCE, REST = 6, 60  # seconds a question waits for the model, and how long nobody asks it again after it did not answer
LOOK, BATCH = 5, 8
AGAIN = 600  # seconds between two starts of Ollama
WRONG = (OSError, ValueError, KeyError, IndexError, http.client.HTTPException)  # what an answer that did not come looks like


def ask(texts, timeout):
    from .ai import OLLAMA
    # On the processor: the graphics card belongs to the games and films of the person.
    body = {'model': MODEL, 'input': texts, 'keep_alive': '10m', 'options': {'num_gpu': 0, 'num_thread': 4}}
    request = urllib.request.Request(OLLAMA + '/api/embed', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return [array('f', vector) for vector in json.load(answer)['embeddings']]


def text_of(note):
    return DOCUMENT.format(title=note['title'], body=(note.get('body') or '')[:1500])


def wanted(note):
    return note.get('status') == 'Geçerli' and not note.get('entity_type') and not note.get('archived')


class Meaning:
    def __init__(self, store, ask=ask):
        self.store, self.ask = store, ask
        self.quiet_until = 0
        self.started = 0  # when Ollama was started from here
        self.away = True  # nobody has seen the model yet
        with store.lock:
            store.db.execute(TABLE)
            store.db.commit()
            store.watch('note_vectors')
            rows = store.db.execute('select id,mark,vector from note_vectors').fetchall()
        self.vectors = {row['id']: (row['mark'], array('f', row['vector'])) for row in rows}

    @staticmethod
    def mark(note):
        from .sources import digest
        return digest(MODEL + '\n' + text_of(note))[:24]

    def failed(self, error):
        if not self.quiet_until:
            LOG.info('search by meaning rests, the words go on working: %s', error)
        self.quiet_until = time.monotonic() + REST
        self.away = not isinstance(error, urllib.error.HTTPError)  # who answers with an error is there

    def scores(self, query, notes, patience=PATIENCE):
        """How near each record is to the question, or {} when the model cannot say. Who waits for less than usual does not silence it for the others."""
        vectors = self.vectors  # the other thread puts a new one in its place
        if not query.strip() or not vectors or options.load().get('meaning') is False or time.monotonic() < self.quiet_until:
            return {}
        try:
            question = self.ask([QUESTION + query], patience)[0]
        except WRONG as error:
            if patience == PATIENCE:
                self.failed(error)
            return {}
        self.quiet_until = 0
        return {n['id']: sum(map(mul, question, vectors[n['id']][1])) for n in notes if n['id'] in vectors}

    def alike(self, one, other):
        """How near two records are to each other, 0 when one of them has no numbers yet."""
        vectors = self.vectors
        return sum(map(mul, vectors[one['id']][1], vectors[other['id']][1])) if one['id'] in vectors and other['id'] in vectors else 0

    def tend(self):
        """Give every valid record its numbers, and forget those of records that are gone."""
        notes = {n['id']: n for n in self.store.records(archived=False) if wanted(n)}
        missing = [(n, mark) for n in notes.values() for mark in [self.mark(n)] if self.vectors.get(n['id'], ('',))[0] != mark]
        for at in range(0, len(missing), BATCH):
            part = missing[at:at + BATCH]
            found = self.ask([text_of(n) for n, _ in part], 120)
            self.vectors = {**self.vectors, **{n['id']: (mark, vector) for (n, mark), vector in zip(part, found)}}  # first here: the commit tells the atlas to look
            with self.store.lock:
                self.store.db.executemany('insert or replace into note_vectors values(?,?,?)', [(n['id'], mark, vector.tobytes()) for (n, mark), vector in zip(part, found)])
                self.store.db.commit()
        gone = [id for id in self.vectors if id not in notes]
        if gone:
            with self.store.lock:
                self.store.db.executemany('delete from note_vectors where id=?', [(id,) for id in gone])
                self.store.db.commit()
            self.vectors = {id: kept for id, kept in self.vectors.items() if id in notes}

    def start_ollama(self):
        """Only when the person wants it, and not again and again. Returns whether it was started just now."""
        if options.load().get('meaning') is not True or self.started and time.monotonic() < self.started + AGAIN:
            return False
        self.started = time.monotonic()
        from .ai import find_ollama
        program = find_ollama()
        if program:
            alone = QUIET if WINDOWS else {'start_new_session': True}
            subprocess.Popen([program, 'serve'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **alone)
        return bool(program)

    def look(self):
        """Is the model there, and has every record its numbers? Returns the seconds until somebody has to look again, 0 when all is well."""
        try:
            if self.away:  # also after a start of the computer, when no record is new and nobody would notice
                self.ask([QUESTION + 'Recollie'], 120)
                self.away = False
            self.tend()
            self.quiet_until = 0
            return 0
        except WRONG as error:
            self.failed(error)
            return LOOK if self.away and self.start_ollama() else REST
        except Exception:
            LOG.exception('the records could not be read for their meaning')
            return 10 * REST

    def run(self, stop):
        seen, again = None, 0
        while not stop.is_set():
            version = self.store.version('notes')
            if (version != seen or self.away) and time.monotonic() >= again and options.load().get('meaning') is not False:
                wait = self.look()
                again = time.monotonic() + wait
                if not wait:
                    seen = version
            stop.wait(LOOK)
