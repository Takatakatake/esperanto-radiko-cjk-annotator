"""Guard both ordinary and explicitly segmented antifraz alongside the two wild asses."""
import csv
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>')
CURRENT = {
    'antifraz': '反ᴬᴺ句', 'hemion': '驴ᴴ', 'kulan': '驴ᴷᴸ', 'azen': '驴',
    'kiang': '驴ᴷ', 'anti': '反ᴬᴺ', 'fraz': '句', 'kronik': '慢',
    'flot': '舰', 'tradici': '统',
}


class AntifrazAssignments(unittest.TestCase):
    def test_manual_authority(self):
        for language in ('JA', 'ZH', 'KO'):
            data = ROOT / f'Esperanto-Kanji-Ruby-{language}' / 'app_data'
            table = data / '世界语词根-汉字对应列表_参照2新割当_7791.csv'
            with table.open(encoding='utf-8-sig', newline='') as stream:
                roots = dict(csv.reader(stream))
            self.assertEqual({key: roots[key] for key in CURRENT}, CURRENT)

    def test_ordinary_and_explicit_ruby_boundaries(self):
        for language in ('JA', 'ZH', 'KO'):
            table = ROOT / f'Esperanto-Kanji-Ruby-{language}' / 'app_data/置換リスト_漢字.json'
            for group, rows in json.loads(table.read_bytes()).items():
                if 'replacements_list_for_2char' in group:
                    continue
                ordinary = 'replacements_final_list' in group
                expected = {
                    'antifraz': [('反ᴬᴺ', 'anti'), ('句', 'fraz')] if ordinary else [('反ᴬᴺ句', 'antifraz')],
                    'hemion': [('驴ᴴ', 'hemion')],
                    'kulan': [('驴ᴷᴸ', 'kulan')],
                }
                checked = set()
                for key, value, *_ in rows:
                    target = key.lower()
                    if target not in expected:
                        continue
                    actual = [(base, reading.replace('<br>', '').lower()) for base, reading in RUBY.findall(value)]
                    self.assertEqual(actual, expected[target], (language, group, key))
                    checked.add(key)
                for key in expected:
                    self.assertTrue({key, key.upper(), key.title()} <= checked)


if __name__ == '__main__':
    unittest.main()

