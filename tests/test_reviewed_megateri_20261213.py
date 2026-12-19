"""Verify ordinary vs explicit forms, preserving labels and the fixed edition."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {"anti": "反ᴬᴺ", "telegraf": "远记ᴳ", "anobi": "甲ᴬ", "antinomi": "反ᴬᴺ律ᴺ", "lamn": "鲨ᴸ",
           "megateri": "巨ᴹᴱ兽ᵀ", "karab": "甲ᴷᴮ", "elafr": "甲ᴱ", "veŝt": "衣ⱽˢ̂"}
LEGACY = {"anti": "抗ᴬ", "telegraf": "报ᵀ", "anobi": "虫ᴬᴺ", "antinomi": "抗律", "lamn": "鱼ᴸᴹ",
          "megateri": "兽ᴹᴳ", "karab": "虫ᴷᴮ", "elafr": "虫ᴱᶠ", "veŝt": "坎"}
PRESERVED = {"kiras": "甲", "vest": "衣", "ŝark": "鲨", "mega": "百万ᴹᴳ",
             "nomi": "学ᴺ"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class MegateriTests(unittest.TestCase):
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
                    ordinary = {
                        "megateri": [("巨ᴹᴱ", "mega"), ("兽ᵀ", "teri")],
                        "telegraf": [("远", "tele"), ("记ᴳ", "graf")],
                        "antinomi": [("反ᴬᴺ" if current else "抗ᴬ", "anti"), ("律ᴺ", "nomi")],
                    }
                    for key in ("karab", "anobi", "elafr", "veŝt", "vest", "kiras", "lamn", "ŝark"):
                        ordinary[key] = [(values[key], key)]
                    for stem in ("karab", "anobi"):
                        ordinary[stem + "ed"] = [*ordinary[stem], ("科ᴱ", "ed")]
                    for prefix, glyph in (("naĝ", "游"), ("trikot", "织ᵀᵀ")):
                        ordinary[prefix + "veŝt"] = [(glyph, prefix), *ordinary["veŝt"]]
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    del payload


if __name__ == "__main__":
    unittest.main()
