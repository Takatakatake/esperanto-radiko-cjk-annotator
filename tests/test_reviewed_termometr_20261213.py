"""Verify ordinary vs explicit forms, preserving labels and the fixed edition."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {"fonet": "音ᶠ", "fonetism": "音ᶠ主义", "fonetist": "音ᶠ家", "termometr": "热ᵀ计ᴹ", "safran": "西红花", "fonetik": "音ᶠ学ᴵ"}
LEGACY = {"fonetism": "音主义", "fonetist": "音家", "termometr": "计ᵀ", "safran": "藏红花", "fonetik": "音ᶠ"}
PRESERVED = {"term": "热ᵀ", "metr": "米", "fonet": "音ᶠᴼ", "ik": "学ᴵ",
             "kambi": "汇ᴷ", "trat": "汇"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class TermometrTests(unittest.TestCase):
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
                        "termometr": [("热ᵀ", "term"), ("计ᴹ", "metr")],
                        "fonetikist": [(values["fonetik"], "fonetik"), ("家", "ist")],
                        "fonetist": [(values["fonet"], "fonet"), ("家", "ist")],
                        "fonetism": [(values["fonet"], "fonet"), ("主义", "ism")],
                        "promeskambi": [("诺", "promes"), ("汇ᴷ", "kambi")],
                    }
                    for key in ("safran", "fonetik", "kambi"):
                        ordinary[key] = [(values[key], key)]
                    rows, = (v for k, v in payload.items() if "final_list" in k)
                    thermometer, = (RUBY.sub(r"\1", text) for key, text, *_ in rows if key == "termometr")
                    self.assertEqual(thermometer, "热ᵀo计ᴹ")
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    if current:
                        self.check_saffron(app.parent, payload)
                    del payload

    def check_saffron(self, app, payload):
        spec = importlib.util.spec_from_file_location(
            f"termometr_{app.name}", app / "esp_text_replacement_module.py")
        rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rt)
        keys = {"safran", "Safran", "SAFRAN", "kolor", "KOLOR", "afrank", "or"}

        def convert(text, edition="current", reviewed=True, overrides=()):
            rows, = (v for k, v in payload.items() if "localized_string" in k)
            local = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows if k in keys]
            return rt.orchestrate_comprehensive_esperanto_text_replacement(
                text, [], local, [], list(overrides), [], "替换后文字列のみ(仅)保留(简单替换)",
                reviewed_local_decompositions=reviewed, assignment_edition=edition).strip()

        self.assertEqual(
            convert("safrankolora Safrankoloro SAFRANKOLORE @safrankolor@a "
                    "@safrankolorajn@ @safran@@kolor@a %safrankolora%"),
            "西红花色a 西红花色o 西红花色E 西红花色a 西红花色ajn 西红花色a safrankolora")
        self.assertEqual(convert("safrankolora", edition="legacy"), "safrankolora")
        self.assertEqual(convert("safrankolora", reviewed=False), "safrankolora")
        self.assertEqual(convert("xsafrankolora safrankoloraro"), "xsafrankolora safrankoloraro")
        self.assertEqual(convert("safrankolora", overrides=[("safrankolora", "USER", "$9000000$")]), "USER")


if __name__ == "__main__":
    unittest.main()
