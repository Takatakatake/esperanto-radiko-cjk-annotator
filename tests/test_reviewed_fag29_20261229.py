"""Check inherited identifiers, joining vowels, and distinct medical and biological senses."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_fag29_20261229.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"
GLOSS = "HTML格式_Ruby文字_大小调整"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "fag29_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def convert(app, rt, inputs, fmt):
    fname = "置換リスト_ルビ.json" if fmt == GLOSS else "置換リスト_漢字.json"
    payload = json.loads((app / "app_data" / fname).read_bytes())

    def section(name):
        rows, = (v for k, v in payload.items() if name in k)
        if fmt == PURE:
            for row in rows:
                row[1] = TAG.sub(r"\1", row[1])
        return rows

    output = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), fmt, reviewed_local_decompositions=True,
        assignment_edition="current")
    del payload
    gc.collect()
    return dict(zip(inputs, output.splitlines(), strict=True))



class FagUriAssignmentTests(unittest.TestCase):
    def test_current_roots_and_preserved_readings(self):
        self.assertEqual(len(APPROVED), 29)
        joined = {
            "bakteriofag": "菌ᴮo吞ᶠᴳ", "fagocit": "吞ᶠᴳo胞ᶜᴵ", "antropofag": "人ᴬo吞ᶠᴳ",
            "fototipi": "拍o型i", "elektrotipi": "电o型i", "neŭrokirurgi": "神经ᴺᵁ̆o外科i",
        }
        expected = {
            "fago": "树ᶠo", "sangofago": "血o树ᶠo", "urio": "鸟ᵁᴿo",
            "@uri@": "鸟ᵁᴿ", "@fag@": "树ᶠ", "faĝo": "吞ᶠo", "bakteriofaĝo": "菌ᴮo吞ᶠo",
            "acetonurio": "aceton尿ᵁᴿo", "hemoglobinurio": "hemoglobin尿ᵁᴿo",
            "antropofagismo": "人ᴬo吞ᶠᴳ主义o", "fagociti": "吞ᶠᴳo胞ᶜᴵi",
            "fagocitado": "吞ᶠᴳo胞ᶜᴵ行o", "fagocitozo": "吞ᶠᴳo胞ᶜᴵ症ᴼo",
            "mirmekofagedoj": "蚁吞ᶠᴳ科ᴱoj", "%mirmekofago%": "mirmekofago",
            "Filozofion": "哲ion", "pedagogiojn": "教ᴾiojn",
        }
        for stem, label in APPROVED.items():
            expected["@" + stem + "@"] = label
            for ending in ("o", "oj", "on", "ojn"):
                expected["@" + stem + "@" + ending] = label + ending
                expected[stem + ending] = joined.get(stem, label) + ending
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))


    def test_explicit_biological_glosses(self):
        for lang, eating, cell in (
                ("JA", "食", "細胞"),
                ("ZH", "食", "细胞"),
                ("KO", "식", "세포")):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            cases = ["@fag@", "@cit@", "%@fagocit@%"]
            pairs = []
            for stem in ("bakteriofag", "antropofag", "makrofag", "fagocit"):
                for base in (stem, stem.capitalize(), stem.upper()):
                    for form in ("o", "oj", "on", "ojn", "a", "an", "aj", "ajn", "e", "en", "i", "u", "as", "is", "os", "us"):
                        tail = form.upper() if base.isupper() else form
                        group = (base + tail, "@" + base + "@" + tail, "@" + base + tail + "@")
                        cases.extend(group)
                        pairs.append(group)
            result = convert(app, load_runtime(app), cases, GLOSS)
            for plain, marked, complete in pairs:
                def tags(word):
                    return [(r, g.replace("<br>", "")) for r, g in TAG.findall(result[word])]
                # An ending outside the markers is not part of the marked span.
                main = tags(plain)[:2]
                self.assertEqual(tags(marked), main, (lang, marked))
                self.assertEqual(tags(complete), tags(plain), (lang, complete))
                readings = {r.lower(): g for r, g in tags(marked)}
                self.assertEqual(readings["fag"], eating)
                if plain.lower().startswith("fagocit"):
                    self.assertEqual(readings["cit"], cell)
            self.assertNotIn("<ruby>", result["%@fagocit@%"])
            self.assertNotEqual(TAG.search(result["@fag@"])[2], eating)
            self.assertNotEqual(TAG.search(result["@cit@"])[2], cell)


if __name__ == "__main__":
    unittest.main()
