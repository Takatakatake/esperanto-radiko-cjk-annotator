"""Check the reviewed root displays and subsequent changes at explicit and ordinary boundaries."""
import gzip
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
GLOBAL = '全域替换用のリスト(列表)型配列(replacements_final_list)'
LOCAL = '局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'
RUBY_PAIR = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>')
DISPLAYS = {
    'teleskop': ('镜ᵀ', '远镜ˢᴷ'),
    'kilometr': ('千ᴷ', '千ᴷ米'),
    'milimetr': ('毫ᴹᴹ', '毫米'),
    'kiang': ('兽ᴷ', '驴ᴷ'),
    'stratus': ('层ˢ', '层ˢ'),
    'balot': ('票ᴮᴬ', '投票'),
    'bantam': ('鸟ᴮᴺ', '鸡ᴮ'),
    'vanes': ('虫ⱽᴺ', '蝶ⱽ'),
    'pumik': ('磨ᴾᴹ', '浮石'),
    'pinastr': ('木ᴾᴿ', '松ᴾˢ'),
    'pipistrel': ('兽ᴾᴾ', '蝠ᴾ'),
    'fabl': ('寓ᶠ', '寓ᶠ'),
    'katokal': ('虫ᴷᵀ', '蛾ᴷ'),
    'kamerops': ('木ᴷᴬᴹ', '棕ᴷ'),
    'ele': ('木ᴱᴸ', '油棕'),
    'veter': ('气ⱽ', '天气'),
    'alokazi': ('草ᴬᴸᴼ', '草ᴬᴸᴼ'),
}
COMPONENTS = {
    'teleskop': [('远', 'tele'), ('镜ˢᴷ', 'skop')],
    'kilometr': [('千ᴷ', 'kilo'), ('米', 'metr')],
    'milimetr': [('毫', 'mili'), ('米', 'metr')],
}


def read_pairs(rows, words):
    return {key: RUBY_PAIR.findall(body.replace('<br>', ''))
            for key, body, _ in rows if key in words}


class TeleskopElevenTests(unittest.TestCase):
    def test_independent_and_learner_readings_in_both_editions(self):
        for lang in ('JA', 'ZH', 'KO'):
            for edition in ('current', 'legacy'):
                with self.subTest(lang=lang, edition=edition):
                    if edition == 'current':
                        path = ROOT / f'Esperanto-Kanji-Ruby-{lang}/app_data/置換リスト_漢字.json'
                        payload = json.loads(path.read_bytes())
                    else:
                        path = ROOT / 'assignment_editions/legacy' / lang / 'kanji.json.gz'
                        with gzip.open(path, 'rt', encoding='utf-8') as stream:
                            payload = json.load(stream)

                    labels = {root: pair[edition == 'current'] for root, pair in DISPLAYS.items()}
                    explicit = {root: [(label, root)] for root, label in labels.items()}
                    self.assertEqual(read_pairs(payload[LOCAL], labels), explicit)

                    normal = dict(explicit)
                    normal.update(COMPONENTS)
                    normal['kilometril'] = [('千ᴷ', 'kilo'), ('计ᴹ', 'metr'), ('具', 'il')]
                    if edition == 'legacy':
                        # Retain the ordinary kilo stem of the frozen edition
                        normal['kilometr'] = [('千ᴷᴵ', 'kilo'), ('米', 'metr')]
                        normal['kilometril'][0] = ('千ᴷᴵ', 'kilo')
                    normal['stratuskumulus'] = [(labels['stratus'], 'stratus'), ('积ᴷ', 'kumulus')]
                    normal['cirusostratus'] = [('卷ᶜ', 'cirus'), (labels['stratus'], 'stratus')]
                    normal['veterprognoz'] = [(labels['veter'], 'veter'), ('预测', 'prognoz')]
                    normal['oleopalm'] = [('油', 'ole'), ('棕', 'palm')]
                    normal['eleo'] = [(labels['ele'], 'ele')]
                    normal['balotil'] = [(labels['balot'], 'balot'), ('具', 'il')]
                    self.assertEqual(read_pairs(payload[GLOBAL], normal), normal)
                    del payload


if __name__ == '__main__':
    unittest.main()
