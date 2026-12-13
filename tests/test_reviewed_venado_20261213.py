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
CURRENT = {"fenik": "棕ᶠ", "metroksil": "棕ᴹ", "lori": "鹦ᴸ", "merĝ": "鸭ᴹ", "ljam": "驼ᴸ", "venad": "鹿ⱽ", "gvanak": "驼ᴳ", "kladik": "支ᴷ学ᴵ", "akumulator": "累具ᴬ", "geotermik": "地ᴳ热ᵀ学ᴵ", "sinonimik": "共ˢ名ᴼ学ᴵ", "epigrafik": "表ᴱ记ᴳ学ᴵ"}
LEGACY = {"fenik": "木ᶠᴺ", "metroksil": "木ᴹᴱ", "lori": "鸟ᴸᴿ", "merĝ": "鸟ᴹᴿ", "ljam": "兽ᴸᴶ", "venad": "兽ⱽᴺ", "gvanak": "兽ᴳⱽ", "kladik": "支学", "akumulator": "蓄电", "geotermik": "地热学", "sinonimik": "共名学", "epigrafik": "表记学"}
PRESERVED = {"ven": "来", "ad": "行", "merg": "沉"}


def select(payload, section, keys):
    rows, = (v for k, v in payload.items() if section in k)
    return {k: [(d, label.replace("<br>", "")) for d, label in RUBY.findall(text)]
            for k, text, *_ in rows if k in keys}


class VenadoTests(unittest.TestCase):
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
                    ordinary.update({
                        "venad": [("来", "ven"), ("行", "ad")],
                        "fenikac": [(values["fenik"], "fenik"), ("科ᴬ", "ac")],
                        "akumulator": [("累", "akumul"), ("具ᴬ", "ator")],
                        "kladik": [("支ᴷ", "klad"), ("学ᴵ", "ik")],
                        "geotermik": [("地ᴳ", "geo"), ("热ᵀ", "term"), ("学ᴵ", "ik")],
                        "sinonimik": [("共ˢ", "sin"), ("名ᴼ", "onim"), ("学ᴵ", "ik")],
                        "epigrafik": [("表ᴱ", "epi"), ("记ᴳ", "graf"), ("学ᴵ", "ik")],
                    })
                    self.assertEqual(select(payload, "final_list", ordinary), ordinary)
                    if current:
                        self.check_venado(app.parent, payload)
                    del payload

    def check_venado(self, app, payload):
        spec = importlib.util.spec_from_file_location(
            f"venado_{app.name}", app / "esp_text_replacement_module.py")
        rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rt)
        rows, = (v for k, v in payload.items() if "localized_string" in k)
        local = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows if k.lower() in ("anas", "geo", "venad")]
        rows, = (v for k, v in payload.items() if "final_list" in k)
        rules = [(k, RUBY.sub(r"\1", v), p) for k, v, p in rows
                 if k.lower() in ("venad", "venado", "venadoj", "venadon", "venadojn", "anaso", "anas", "geo")]

        def convert(text, edition="current", reviewed=True, overrides=()):
            return rt.orchestrate_comprehensive_esperanto_text_replacement(
                text, [], local, [], list(overrides) + rules, [], "替换后文字列のみ(仅)保留(简单替换)",
                reviewed_local_decompositions=reviewed, assignment_edition=edition).strip()

        self.assertEqual(convert("venado venadon venadoj venadojn Venado VENADOJN"),
                         "来行o 来行on 来行oj 来行ojn 来行o 来行OJN")
        self.assertEqual(convert("@venad@o @venad@on @venad@oj @venad@ojn"),
                         "鹿ⱽo 鹿ⱽon 鹿ⱽoj 鹿ⱽojn")
        self.assertEqual(convert("@anas@o @anaso@ @geo@ @geo@o anas geo"),
                         "鸭o 鸭o 地ᴳ 地ᴳo 员as 双o")
        self.assertEqual(convert("anasa anasan anasaj anasajn anase anasen Anasa ANASAJ"),
                         "鸭a 鸭an 鸭aj 鸭ajn 鸭e 鸭en 鸭a 鸭AJ")
        self.assertEqual(convert("venadas %venado% %anasa%"), "来行as venado anasa")
        self.assertEqual(convert("avenado venadoa"), "a鹿ⱽo 鹿ⱽoa")
        for options in ({"edition": "legacy"}, {"reviewed": False}):
            # Partial input rules are deliberately identical in this control.
            self.assertEqual(convert("venado @anas@o @geo@ anasa", **options),
                             "鹿ⱽo 员aso 双o 员asa")
        self.assertEqual(convert("venado", overrides=[("venado", "USER", "$9000000$")]), "USER")
        self.assertEqual(convert("venado anasa", overrides=[("venado anasa", "USER", "$9000000$")]), "USER")


if __name__ == "__main__":
    unittest.main()
