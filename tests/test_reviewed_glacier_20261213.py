"""Verify ordinary vs explicit forms, preserving labels and the fixed edition."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {"glaĉer": "冰河"}
LEGACY = {"glaĉer": "冰川"}
PRESERVED = {"glaci": "冰", "river": "河"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class GlacierTests(unittest.TestCase):
    def test_explicit_words_and_ordinary_segments(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            for current in (True, False):
                with self.subTest(language=lang, current=current):
                    values = {**PRESERVED, **(CURRENT if current else LEGACY)}
                    if current:
                        with (app / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                            table = dict(csv.reader(f))
                        self.assertEqual({k: table[k] for k in values}, values)
                        payload = json.loads((app / "置換リスト_漢字.json").read_bytes())
                    else:
                        with gzip.open(ROOT / "assignment_editions/legacy" / lang / "kanji.json.gz", "rt", encoding="utf8") as f:
                            payload = json.load(f)
                    self.assertEqual(select(payload, "localized_string", values),
                                     {key: [(value, key)] for key, value in values.items()})
                    root = [(values["glaĉer"], "glaĉer")]
                    ordinary = {
                        "glaĉer": root,
                        "kalotglaĉer": [("冠ᴷᴸ", "kalot"), *root],
                        "polusglaĉer": [("极ᴾ", "polus"), *root],
                        "valglaĉer": [("谷", "val"), *root],
                        "glaciriver": [("冰", "glaci"), ("河", "river")],
                    }
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    del payload


if __name__ == "__main__":
    unittest.main()
