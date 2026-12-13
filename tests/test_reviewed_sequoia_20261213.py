"""Verify ordinary vs explicit forms, preserving labels and the fixed edition."""
import csv
import importlib.util
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {"sekvojadendr": "巨杉", "pterodaktil": "翅指ᴰ"}
LEGACY = {"sekvojadendr": "木ˢᴶ", "pterodaktil": "龙ᴾᴰ"}
PRESERVED = {"eg": "巨", "abi": "杉", "embaras": "窘", "kondiĉ": "件", "id": "子"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class SequoiaTests(unittest.TestCase):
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
                        "sekvojadendr": [(values["sekvojadendr"], "sekvojadendr")],
                        "pterodaktil": [("翅", "pter"), ("指ᴰ", "daktil")],
                    }
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    if current:
                        self.check_compounds(app.parent, payload)
                    del payload

    def check_compounds(self, app, payload):
        spec = importlib.util.spec_from_file_location(
            f"sequoia_{app.name}", app / "esp_text_replacement_module.py")
        rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rt)
        rows, = (v for k, v in payload.items() if "localized_string" in k)
        local = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows if k.lower() in ("anas", "id", "eg", "abi")]
        rules = []

        def convert(text, edition="current", reviewed=True, overrides=()):
            return rt.orchestrate_comprehensive_esperanto_text_replacement(
                text, [], local, [], list(overrides) + rules, [], "替换后文字列のみ(仅)保留(简单替换)",
                reviewed_local_decompositions=reviewed, assignment_edition=edition).strip()

        self.assertEqual(convert("anasido anasidon anasidoj anasidojn Anasido ANASIDOJN"),
                         "鸭子o 鸭子on 鸭子oj 鸭子ojn 鸭子o 鸭子OJN")
        self.assertEqual(convert("egabio egabion egabioj egabiojn Egabio EGABIOJN"),
                         "巨杉o 巨杉on 巨杉oj 巨杉ojn 巨杉o 巨杉OJN")
        self.assertEqual(convert("@anas@@id@o @anas@ido @anasido@ @anasid@o"),
                         "鸭子o 鸭子o 鸭子o 鸭子o")
        self.assertEqual(convert("@eg@@abi@o @eg@abio @egabio@ @egabi@o"),
                         "巨杉o 巨杉o 巨杉o 巨杉o")
        self.assertEqual(convert("egabios %anasido% %egabio% banasido"), "egabios anasido egabio banasido")
        for options in ({"edition": "legacy"}, {"reviewed": False}):
            self.assertEqual(convert("anasido egabio", **options), "anasido egabio")
        self.assertEqual(convert("anasido", overrides=[("anasido", "USER", "$9000000$")]), "USER")
        self.assertEqual(convert("anasido egabio", overrides=[("anasido egabio", "USER", "$9000000$")]), "USER")


if __name__ == "__main__":
    unittest.main()
