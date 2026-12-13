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
CURRENT = {"tadorn": "鸭ᵀ", "somateri": "鸭ˢ", "melopsitak": "鹦ᴹ", "akantias": "鲨ᴬ", "falen": "蛾ᶠ", "zigen": "蛾ᶻ", "kopris": "甲ᴷᴾ", "saturni": "蛾ˢᵀ", "cicindel": "甲ᶜᶜ", "nekrofor": "甲ᴺ", "termoreguligil": "热ᵀ规使具"}
LEGACY = {"tadorn": "鸟ᵀᴰ", "somateri": "鸟ˢᴹ", "melopsitak": "鸟ᴹᴸ", "akantias": "鱼ᴬᴷ", "falen": "虫ᶠᴸ", "zigen": "虫ᶻ", "kopris": "虫ᴷᴾ", "saturni": "虫ˢᵀ", "cicindel": "虫ᶜᶜ", "nekrofor": "虫ᴺᴷ", "termoreguligil": "热规使具"}
PRESERVED = {"term": "热ᵀ", "regul": "规", "ig": "使", "il": "具"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class RegulTests(unittest.TestCase):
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
                    ordinary = {key: [(values[key], key)] for key in CURRENT}
                    ordinary["termoreguligil"] = [
                        ("热ᵀ", "term"), ("规", "regul"), ("使", "ig"), ("具", "il")]
                    rows, = (v for k, v in payload.items() if "final_list" in k)
                    regulator, = (RUBY.sub(r"\1", text) for key, text, *_ in rows if key == "termoreguligil")
                    self.assertEqual(regulator, "热ᵀo规使具")
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    if current:
                        self.check_somateri(app.parent, payload)
                    del payload

    def check_somateri(self, app, payload):
        spec = importlib.util.spec_from_file_location(
            f"regul_{app.name}", app / "esp_text_replacement_module.py")
        rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rt)
        rows, = (v for k, v in payload.items() if "localized_string" in k)
        local = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows if k == "somateri"]
        rows, = (v for k, v in payload.items() if "final_list" in k)
        rules = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows
                 if k.lower() in ("somateri", "materiojn")]

        def convert(text, edition="current", reviewed=True, overrides=()):
            return rt.orchestrate_comprehensive_esperanto_text_replacement(
                text, [], local, [], list(overrides) + rules, [], "替换后文字列のみ(仅)保留(简单替换)",
                reviewed_local_decompositions=reviewed, assignment_edition=edition).strip()

        self.assertEqual(convert("somaterio somaterion somaterioj somateriojn Somateriojn SOMATERIOJN"),
                         "鸭ˢo 鸭ˢon 鸭ˢoj 鸭ˢojn 鸭ˢojn 鸭ˢOJN")
        self.assertEqual(convert("@somateri@o @somateri@on @somateri@oj @somateri@ojn"),
                         "鸭ˢo 鸭ˢon 鸭ˢoj 鸭ˢojn")
        self.assertEqual(convert("somateria somateriaj somaterie %somateriojn%"),
                         "鸭ˢa 鸭ˢaj 鸭ˢe somateriojn")
        self.assertEqual(convert("somateriojn", edition="legacy"), "so质ᴹojn")
        self.assertEqual(convert("somateriojn", reviewed=False), "so质ᴹojn")
        self.assertEqual(convert("asomateriojn somateriojna materiojn"), "aso质ᴹojn so质ᴹojna 质ᴹojn")
        self.assertEqual(convert("somateriojn", overrides=[("somateriojn", "USER", "$9000000$")]), "USER")


if __name__ == "__main__":
    unittest.main()
