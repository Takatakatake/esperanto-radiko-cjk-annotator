"""Regression guard for the four displays and the unchanged explicit component readings."""
import csv
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>')
SIMPLE = {
    "verbezen": "菊ⱽᶻ", "verbesin": "菊ⱽ", "kokcinel": "甲ᴷᴷ",
    "koleopter": "甲ᴷᴸ", "retort": "锅ᴿ",
}
WHOLE = {**SIMPLE, "biont": "生ᴮᴵ在ᴼ", "biontologi": "生ᴮᴵ在ᴼ学ᴸᴳ",
         "bi": "生ᴮᴵ", "ont": "将", "izopropil": "等丙", "izo": "等ᴵ",
         "propil": "丙", "fremd": "异"}
BIO = [("生ᴮᴵ", "bi"), ("在ᴼ", "ont")]
ISO = [("等ᴵ", "izo"), ("丙ᴾᴿ", "prop"), ("基ᴵ", "il")]


class ReviewedAssignments(unittest.TestCase):
    def test_root_table(self):
        for lang in ("JA", "ZH", "KO"):
            data = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            path = data / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig", newline="") as stream:
                roots = dict(csv.reader(stream))
            self.assertEqual({root: roots[root] for root in WHOLE}, WHOLE, lang)

    def test_ruby_boundaries_and_inflections(self):
        ordinary = {root: [(display, root)] for root, display in SIMPLE.items()}
        ordinary.update({key: BIO for key in ("biont", "bionto", "bionton", "biontoj", "biontojn")})
        ordinary.update({"biontologi": BIO + [("学ᴸᴳ", "logi")],
                         "izopropil": ISO, "izopropilbenzen": ISO,
                         "kambiont": [("汇ᴷ", "kambi"), ("将", "ont")],
                         "lobiont": [("游说", "lobi"), ("将", "ont")]})
        explicit = {root: [(display, root)] for root, display in WHOLE.items()}
        for lang in ("JA", "ZH", "KO"):
            path = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data/置換リスト_漢字.json"
            for group, rows in json.loads(path.read_bytes()).items():
                if "replacements_list_for_2char" in group:
                    continue
                targets = ordinary if "replacements_final_list" in group else explicit
                seen = set()
                for word, value, *_ in rows:
                    key = word.lower()
                    if key not in targets:
                        continue
                    found = [(base, reading.replace("<br>", "").lower()) for base, reading in RUBY.findall(value)]
                    self.assertEqual(found, targets[key], (lang, group, word))
                    seen.add(word)
                for word in targets:
                    self.assertTrue({word, word.title(), word.upper()} <= seen, (lang, group, word))


if __name__ == "__main__":
    unittest.main()

