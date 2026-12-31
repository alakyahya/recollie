"""The project a question names, and the search by meaning. No model is asked here: a small stand-in gives the numbers."""
import tempfile
import unittest
from array import array
from pathlib import Path
from unittest.mock import patch

from backend import options
from backend.core import Store
from backend.meaning import Meaning

TOPICS = [('yetki', 'authorization', 'izin'), ('renk', 'palet', 'tema'), ('yedek', 'backup')]


def stand_in(texts, timeout):
    """One number for each topic a text speaks of."""
    return [array('f', [float(any(word in text.lower() for word in topic)) for topic in TOPICS]) for text in texts]


def unreachable(texts, timeout):
    raise OSError('nobody there')


class Case(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name))
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.store.close)
        settings = patch.object(options, 'load', return_value={})
        settings.start()
        self.addCleanup(settings.stop)

    def add(self, id, title, project='Gece Treni', body='Açıklama.', kind='Karar', **more):
        self.store._index_note({'id': id, 'title': title, 'body': body, 'project': project, 'kind': kind, 'status': 'Geçerli', 'revision': 1,
                                'tags': [], 'history': [], 'sources': [], **more})
        self.store.db.commit()

    def given(self, query, project='Gece Treni'):
        return [n['id'] for n in self.store.context(query, project, 1800, 'test')['notes']]


class NamedProjectTests(Case):
    def setUp(self):
        super().setUp()
        for id, title, aliases in (('p1', 'Gece Treni', ['Night Train']), ('p2', 'Sonra', []), ('p3', 'Neden Mi?', []), ('p4', 'Selin - Yol', []), ('p5', 'Aykamp', [])):
            self.add(id, title, title, entity_type='project', properties={'aliases': aliases})

    def test_the_project_in_the_question_is_the_one_that_is_asked(self):
        for query, project in (('Gece Treni: vagon rengi', 'Gece Treni'), ('night train vagon', 'Gece Treni'), ('gecetreni_vagon', 'Tümü'), ('NightTrain vagon', 'Tümü'),
                               ('Sonra uygulamasında PIN', 'Sonra'), ('sonra işleri bitir', 'Tümü'), ('Neden Mi bölüm metni', 'Neden Mi?'), ('Neden mi ses?', 'Tümü'),
                               ('Gece Treni ile Sonra ortak mı', 'Tümü'), ('Selin klip 02', 'Selin - Yol'), ('Ay Kamp logosu', 'Aykamp'), ('ay kamp kuralım', 'Tümü'), ('', 'Tümü')):
            self.assertEqual(self.store.project_in(query), project, query)

    def test_records_of_others_stay_out(self):
        self.add('own', 'Vagon rengi yeşil')
        self.add('other', 'Vagon rengi kırmızı', 'Sonra', kind='Kural')
        self.assertEqual(self.given('Gece Treni vagon rengi', 'Tümü'), ['own'])
        self.assertEqual(set(self.given('vagon rengi', 'Tümü')), {'own', 'other'})
        self.assertEqual(self.given('Gece Treni vagon rengi', 'Sonra'), ['other'])  # who names a project gets that one

    def test_the_name_of_the_project_is_no_match(self):
        self.add('name', 'Gece Treni adı değişmez', kind='Kural')
        self.add('color', 'Vagon rengi yeşil')
        self.assertEqual(self.given('Gece Treni vagon', 'Tümü')[0], 'color')
        self.assertEqual(self.given('Gece Treni', 'Tümü')[0], 'name')


class MeaningTests(Case):
    def setUp(self):
        super().setUp()
        self.add('rights', 'Kullanıcı yetkileri merkezden yönetilir')
        self.add('colors', 'Renk teması sabit')
        self.meaning = self.store.meaning = Meaning(self.store, stand_in)

    def test_other_words_for_the_same_thing_find_the_record(self):
        self.assertEqual(self.given('authorization nasıl'), [])  # no numbers yet: the words alone
        self.meaning.tend()
        self.assertEqual(self.given('authorization nasıl'), ['rights'])
        self.assertEqual(self.given('renk'), ['colors'])

    def test_a_record_without_numbers_is_found_by_its_words(self):
        self.meaning.tend()
        self.add('new', 'Vagonlar yeşil boyanır')
        self.assertIn('new', self.given('vagonlar'))

    def test_without_the_model_the_words_go_on_and_nobody_waits_twice(self):
        self.meaning.tend()
        asked = []
        self.meaning.ask = lambda texts, timeout: asked.append(texts) or unreachable(texts, timeout)
        for _ in range(3):
            self.assertEqual(self.given('renk'), ['colors'])
        self.assertEqual(len(asked), 1)

    def test_after_a_start_of_the_computer_ollama_is_started_although_no_record_is_new(self):
        self.meaning.tend()
        options.load.return_value = {'meaning': True}
        again = Meaning(self.store, unreachable)
        with patch('backend.ai.find_ollama', return_value='ollama'), patch('backend.meaning.subprocess.Popen') as started:
            self.assertEqual(again.look(), 5)
            self.assertEqual(again.look(), 60)  # it is on its way: no second one
            self.assertEqual(started.call_count, 1)
            again.ask = stand_in
            self.assertEqual(again.look(), 0)
            self.assertFalse(again.away)
            again.ask = unreachable
            again.scores('renk', [])
            self.assertTrue(again.away)  # it went while the service was running
            options.load.return_value = {}
            again.started = 0
            again.look()
            self.assertEqual(started.call_count, 1)  # nobody asked for it

    def test_turned_off_nobody_is_asked(self):
        self.meaning.tend()
        self.meaning.ask = unreachable
        options.load.return_value = {'meaning': False}
        self.assertEqual(self.given('renk'), ['colors'])
        self.assertEqual(self.meaning.quiet_until, 0)

    def test_numbers_are_kept_renewed_and_forgotten(self):
        self.meaning.tend()
        again = Meaning(self.store, unreachable)
        again.tend()  # nothing is new, so nobody is asked
        self.assertEqual(set(again.vectors), {'rights', 'colors'})
        again.ask = stand_in
        self.add('colors', 'Yedekler haftalık alınır')
        self.add('rights', 'Kullanıcı yetkileri merkezden yönetilir', archived=True)
        again.tend()
        self.assertEqual({id: list(vector) for id, (_, vector) in again.vectors.items()}, {'colors': [0, 0, 1]})
        self.assertEqual(set(Meaning(self.store).vectors), {'colors'})


if __name__ == '__main__':
    unittest.main()
