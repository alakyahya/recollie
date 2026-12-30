"""The language files: complete, with every place in it, and understood the same way by the service and the page."""
import json
import re
import unittest
from unittest.mock import patch

from backend import lang, options
from scripts import language


class LanguageTests(unittest.TestCase):
    def speak(self, code):
        changed = patch.dict(options._kept, value={**options.load(), 'language': code})
        changed.start()
        self.addCleanup(changed.stop)

    def test_every_text_of_the_code_is_in_both_files(self):
        keys = set(language.texts())
        self.assertGreater(len(keys), 1000)
        for code in ('en', 'tr'):
            said = {key for key in lang.words(code) if key[0] != '@'}
            self.assertEqual((keys - said, said - keys), (set(), set()), f'{code}: run scripts/language.py collect')
        with patch('builtins.print') as told:
            self.assertEqual(language.check('tr'), 0, told.mock_calls)

    def test_no_text_is_built_where_the_file_cannot_know_it(self):
        for path in [*language.ROOT.glob('src/**/*.js*'), *language.ROOT.glob('backend/*.py')]:
            if path.name not in ('lang.js', 'lang.py'):
                self.assertNotRegex(path.read_text(encoding='utf-8'), r"\bsay\(\s*(?:`|f['\"])", str(path))

    def test_numbers_and_places(self):
        self.speak('en')
        self.assertEqual([lang.say('{n} message[s]', n=n) for n in (0, 1, 2)], ['0 messages', '1 message', '2 messages'])
        self.assertEqual(lang.say('{n} entr[y|ies]', n=1), '1 entry')
        self.assertEqual(lang.say('{name} is not installed.', name='{odd}'), '{odd} is not installed.')
        self.speak('tr')
        self.assertEqual(lang.say('{name} is not installed.', name='Codex'), 'Codex kurulu değil.')
        self.assertEqual(lang.say('Nobody ever translated this'), 'Nobody ever translated this')

    def test_the_page_cannot_be_broken_out_of(self):
        with patch.object(lang, 'words', return_value={'@locale': 'xx', 'Saved': '</script><script>alert(1)</script>'}):
            self.assertNotIn('</script>', lang.for_page('UTC'))

    def test_rules_are_understood_in_the_language_and_in_english(self):
        self.speak('en')
        for text in ('Always answer in short sentences', 'bundan sonra kısa yaz'):
            self.assertTrue(lang.pattern('durable').search(text), text)
        self.assertFalse(lang.pattern('durable').search('The weather is nice'))

    def test_a_broken_file_breaks_nothing(self):
        real = lang.words
        broken = {'@patterns': {'durable': '(', 'reply': None}}
        with patch.object(lang, 'words', lambda code: broken if code == 'xx' else real(code)), patch.object(lang, 'current', return_value='xx'):
            self.assertTrue(lang.pattern('durable').search('from now on'))
            self.assertEqual(lang.say('Saved'), 'Saved')

    def test_a_new_language_begins_empty_and_keeps_what_is_there(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            for name in ('en.json', 'tr.json'):
                Path(folder, 'lang').mkdir(exist_ok=True)
                Path(folder, 'lang', name).write_bytes((language.ROOT / 'lang' / name).read_bytes())
            places = (Path(folder, 'data', 'lang'), Path(folder, 'lang'))
            with patch.object(language, 'ROOT', Path(folder)), patch.object(lang, 'PLACES', places):
                language.make('de')
                path = places[0] / 'de.json'
                made = json.loads(path.read_text(encoding='utf-8'))
                self.assertEqual(set(made), set(lang.words('en')))
                self.assertFalse(any(value for key, value in made.items() if key != '@patterns'))
                self.assertEqual(language.check('de'), 1)
                path.write_text(json.dumps({**made, 'Saved': 'Gespeichert'}), encoding='utf-8')
                language.make('de')
                self.assertEqual(lang.words('de')['Saved'], 'Gespeichert')


if __name__ == '__main__':
    unittest.main()
