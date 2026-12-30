"""Regression cases for ordinary readings. Controlled spans and saved editions
use their original dispatch. No corpus passages or new kanji are required.
"""
import importlib.util
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = 'HTML格式_Ruby文字_大小调整'
PURE = '替换后文字列のみ(仅)保留(简单替换)'
HAN = 'HTML格式_Ruby文字_大小调整_汉字替换'


class ReadingContexts(unittest.TestCase):
    def test_three_languages(self):
        for lang, credit, recitation, roman in (
            ('JA', '信用', '暗唱する', 'ローマ字'),
            ('ZH', '信用', '背诵', '罗马字'),
            ('KO', '신용', '암송하다', '로마자'),
        ):
            with self.subTest(lang=lang):
                path = ROOT / ('Esperanto-Kanji-Ruby-' + lang) / 'esp_text_replacement_module.py'
                spec = importlib.util.spec_from_file_location('context_test_' + lang, path)
                engine = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(engine)
                read = engine._card_and_reading_spans
                text = ('kreditkarto kreditkartoj. La romanigo de la ĉina. '
                        'La romanigoj de la ĉina sekvas. '
                        'Li metas manon sur la bruston kaj recitas:')
                tags = list(read(text, RUBY).values())
                self.assertEqual(len(tags), 5)
                for tag, needle in zip(tags, (credit, credit, roman, roman, recitation), strict=True):
                    self.assertIn(needle, tag.replace('<br>', ''))
                    for base, note in re.findall('<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>', tag):
                        self.assertLessEqual(len(note.replace('<br>', '')), 3 * len(base))
                        self.assertLess(note.count('<br>'), 3)
                self.assertEqual(list(read(text, PURE).values()), ['roman使o', 'roman使oj'])
                self.assertEqual([m[1] for m in read(text, HAN)], ['romanigo', 'romanigoj'])
                control = ('Mi recitas la fonton. romanigo de la filmo. '
                           'romanigo de la ĉina romano. romanigo de la\nĉina. '
                           'kreditkarta antaŭkreditkarto kreditkarto-havanto. '
                           '@kreditkarto@ %kreditkarto% @romanigo@ de la ĉina.')
                for fmt in (PURE, HAN, RUBY):
                    self.assertFalse(read(control, fmt))


if __name__ == '__main__':
    unittest.main()
