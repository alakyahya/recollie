"""Covers of projects: other words, a picture of one's own made small, a drawing, and what a failure leaves."""
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from backend import ai, project_covers
from backend.core import Store

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 600"><rect width="960" height="600" fill="#123456"/><script>alert(1)</script></svg>'


class ProjectCoverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.s = Store(Path(folder.name) / 'db')
        self.addCleanup(self.s.close)
        project_covers.setup(self.s)
        app = FastAPI()
        app.include_router(project_covers.router)
        self.api = TestClient(app)
        self.id = self.s.put_note({'title': 'Moths', 'project': 'Moths', 'body': '', 'kind': 'Proje', 'entity_type': 'project', 'properties': {'purpose': 'A field guide'}})['id']

    def post(self, path='', **more):
        return self.api.post(f'/api/v3/project-covers/{self.id}{path}', **more)

    def cover(self):
        return self.api.get('/api/v3/project-covers').json()['covers'][self.id]

    def files(self):
        return sorted(path.name for path in project_covers.folder().glob('*')) if project_covers.folder().exists() else []

    def photo(self, size=(4000, 3000), form='JPEG', colour='red', **more):
        made = io.BytesIO()
        Image.effect_noise(size, 40).convert('RGB').save(made, form, **more) if form == 'JPEG' else Image.new('RGBA', size, colour).save(made, form)
        return made.getvalue()

    def drawn(self, answer):
        class Now:  # the thread, at once
            def __init__(self, target, args, **_): self.work = lambda: target(*args)
            def start(self): self.work()
        ask = answer if callable(answer) else lambda *a, **k: (answer, 0)
        with patch.object(ai, 'choice', lambda job: ('claude', '')), patch.object(ai, 'ask', ask), patch.object(project_covers, 'threading', SimpleNamespace(Thread=Now)):
            return self.post('/draw', json={'named': False, 'wish': 'a lamp'})

    def test_words(self):
        self.assertEqual(self.post(json={'words': '  The   Moth\n\nBook ', 'named': False}).status_code, 200)
        self.assertEqual((self.cover()['words'], self.cover()['named'], self.cover()['url']), ('The Moth\nBook', False, None))
        self.assertEqual(self.post(json={'words': 'x' * 61}).status_code, 422)
        self.assertEqual(self.api.post('/api/v3/project-covers/nobody', json={'words': 'x'}).status_code, 404)

    def test_a_picture_is_made_small_and_the_old_one_goes(self):
        raw = self.photo()
        told = self.post('/picture', content=raw).json()
        self.assertLess(told['after'], told['before'] / 5)
        with Image.open(io.BytesIO(self.api.get(self.cover()['url']).content)) as made:
            self.assertEqual((made.format, made.size), ('WEBP', project_covers.SIZE))
        first = self.files()
        self.post('/picture', content=self.photo((300, 900), 'PNG', (0, 0, 255, 128)))
        self.assertEqual((len(self.files()), self.files() == first), (1, False))
        self.assertEqual(self.post('/picture', content=b'no picture').status_code, 422)
        self.assertEqual(self.cover()['kind'], 'picture')
        self.post(json={'kind': 'usual'})
        self.assertEqual((self.files(), self.cover()['url']), ([], None))

    def test_a_gif_goes_on_moving(self):
        frames = [Image.effect_noise((300, 180), 60).convert('P') for _ in range(200)]
        raw = io.BytesIO()
        frames[0].save(raw, 'GIF', save_all=True, append_images=frames[1:], duration=50, loop=0)
        told = self.post('/picture', content=raw.getvalue()).json()
        self.assertLess(told["before"], 30_000_000)
        with Image.open(io.BytesIO(self.api.get(self.cover()['url']).content)) as made:
            self.assertEqual((made.is_animated, made.size, made.n_frames), (True, project_covers.MOVING, 100))
        with Image.open(io.BytesIO(self.api.get(self.cover()['still']).content)) as made:
            self.assertEqual((made.size, getattr(made, 'is_animated', False)), (project_covers.SIZE, False))
        self.post(json={'kind': 'usual'})
        self.assertEqual(self.files(), [])

    def test_a_drawing(self):
        asked = []
        self.assertEqual(self.drawn(lambda job, prompt, *a, **k: (asked.append((job, prompt)), (SVG, 0))[1]).status_code, 200)
        cover = self.cover()
        self.assertEqual((cover['kind'], cover['drawing'], cover['named'], cover['error']), ('drawn', False, False, ''))
        self.assertTrue(all(word in asked[0][1] for word in ('Moths', 'A field guide', 'a lamp')))
        self.assertNotIn('script', self.api.get(cover['url']).text)

        def fails(*a, **k):
            raise ai.AIError('nobody there')
        self.drawn(fails)
        self.assertEqual((self.cover()['url'], self.cover()['error'], self.cover()['drawing']), (cover['url'], 'nobody there', False))

    def test_nobody_draws(self):
        with patch.object(ai, 'choice', lambda job: ('none', '')):
            self.assertEqual(self.post('/draw', json={}).status_code, 409)
            self.assertIsNone(self.api.get('/api/v3/project-covers').json()['artist'])


if __name__ == '__main__':
    unittest.main()
