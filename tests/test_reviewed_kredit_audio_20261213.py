"""Whole-root requests and ordinary readings of sound-recording equipment."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")


def lookup(payload, section, wanted):
    rows, = (v for k, v in payload.items() if section in k)
    return {key: text for key, text, *_ in rows if key in wanted}


def pairs(markup):
    return [(glyph, label.replace("<br>", "")) for glyph, label in RUBY.findall(markup)]


class RecordingEquipmentTests(unittest.TestCase):
    def test_ordinary_vowels_and_explicit_roots(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            for current in (True, False):
                with self.subTest(language=lang, current=current):
                    label = {"fon": "底ᶠᴼ", "magnet": "磁", "graf": "记ᴳ",
                             "fonograf": "声ᶠᴼ记ᴳ" if current else "声ᶠ",
                             "magnetofon": "磁声ᶠᴼ" if current else "磁ᴹᶠ"}
                    if current:
                        with (app / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                            table = dict(csv.reader(f))
                        self.assertEqual({key: table[key] for key in label}, label)
                        self.assertEqual(table["kredit"], "信受")
                        self.assertEqual(table["trilobit"], "三叶ᴸ虫")
                        payload = json.loads((app / "置換リスト_漢字.json").read_bytes())
                    else:
                        path = ROOT / "assignment_editions/legacy" / lang / "kanji.json.gz"
                        with gzip.open(path, "rt", encoding="utf8") as f:
                            payload = json.load(f)
                    explicit = lookup(payload, "localized_string", label)
                    self.assertEqual({k: pairs(v) for k, v in explicit.items()},
                                     {key: [(value, key)] for key, value in label.items()})
                    expected = {"fonograf": [("声ᶠᴼ", "fon"), ("记ᴳ", "graf")],
                                "magnetofon": [("磁", "magnet"), ("声ᶠᴼ", "fon")],
                                "fonogram": [("声ᶠᴼ", "fon"), ("字ᴳᴹ", "gram")],
                                "magnetometr": [("磁", "magnet"), ("计ᴹ", "metr")]}
                    normal = lookup(payload, "final_list", expected)
                    self.assertEqual({k: pairs(v) for k, v in normal.items()}, expected)
                    for text in normal.values():
                        self.assertIn("</ruby>o<ruby>", text)
                    del payload


if __name__ == "__main__":
    unittest.main()
