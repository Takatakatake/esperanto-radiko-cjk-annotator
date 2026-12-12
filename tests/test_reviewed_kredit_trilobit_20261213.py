"""Boundary checks for normal words and explicit roots across the three apps."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PRESERVED = {"prunt": "借", "mikrokredit": "微信受", "diskredit": "散信受",
             "kred": "信", "tri": "三", "lob": "叶ᴸ", "it": "受"}


def check_rows(test, payload, section, expected):
    rows, = (v for k, v in payload.items() if section in k)
    observed = {key: [(glyph, label.replace("<br>", ""))
                      for glyph, label in RUBY.findall(text)]
                for key, text, *_ in rows if key in expected}
    test.assertEqual(observed, expected)


class KreditTrilobitTests(unittest.TestCase):
    def test_spellings_and_boundaries(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            for current in (True, False):
                with self.subTest(language=lang, current=current):
                    labels = dict(PRESERVED, kredit="信受" if current else "贷",
                                  trilobit="三叶ᴸ虫" if current else "三叶受")
                    if current:
                        with (app / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                            table = dict(csv.reader(f))
                        self.assertEqual({key: table[key] for key in labels}, labels)
                        payload = json.loads((app / "置換リスト_漢字.json").read_bytes())
                    else:
                        path = ROOT / "assignment_editions/legacy" / lang / "kanji.json.gz"
                        with gzip.open(path, "rt", encoding="utf8") as f:
                            payload = json.load(f)
                    check_rows(self, payload, "localized_string", {
                        root: [(glyph, root)] for root, glyph in labels.items()})
                    credit = [("信", "kred"), ("受", "it")]
                    leaves = [("三", "tri"), ("叶ᴸ", "lob")]
                    check_rows(self, payload, "final_list", {
                        "kredit": credit, "kredito": credit,
                        "mikrokredit": [("微", "mikro"), *credit],
                        "diskredit": [("散信受", "diskredit")],
                        "trilobit": [*leaves, ("虫" if current else "受", "it")],
                        "trilobul": [*leaves, ("者", "ul")],
                        "legit": [("读", "leg"), ("受", "it")],
                        "prunt": [("借", "prunt")],
                    })
                    del payload


if __name__ == "__main__":
    unittest.main()
