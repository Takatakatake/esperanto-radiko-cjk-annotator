"""Check the eight component spellings, lipid senses and explicit roots."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_lip8_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_lip8_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def convert(app, rt, inputs, fmt):
    fname = "置換リスト_漢字.json"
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



class ComponentTests(unittest.TestCase):
    def test_context_and_marked_notes(self):
        for lang, saliva, record, spasm, pen in (
            ("JA", "唾液", "記す", "膣けいれん", "ペン"),
            ("ZH", "唾液", "书写", "阴道痉挛", "笔"),
            ("KO", "침", "쓰다", "질경련", "펜"),
        ):
            engine = load_runtime(ROOT / ("Esperanto-Kanji-Ruby-" + lang))
            self.assertEqual(engine._reading_hint("plum", "Mi skribas per ", "."), "pen")
            self.assertIsNone(engine._reading_hint("plum", "La ", " de la birdo"))
            self.assertEqual(engine._READING_NOTES["pen"], pen)
            for stem, note in (("sialogen", saliva), ("kardiograf", record), ("vaginism", spasm)):
                self.assertIn(note, dict(engine._COMPONENT_GLOSSES[stem]).values())

    def test_component_identifiers_and_current_readings(self):
        self.assertEqual(APPROVED, {'hipurid': '马ᴴ尾', 'pirakant': '火ᴾ刺ᴬ', 'lipoliz': '脂ᴸᴵ解ᴸ', 'lipoprotein': '脂ᴸᴵ蛋白', 'lipom': '脂ᴸᴵ瘤', 'kardiografi': '心ᴷᴰ记ᴳi', 'lingvistik': '语学ᴵ', 'interlingvistik': '间语学ᴵ'})
        # Later medical om approval supersedes just the final component.
        latest = dict(APPROVED, lipom="脂ᴸᴵ瘤ᴼᴹ")
        expected = {
            "mikrostrukturo": "微构o", "reeniri": "再内往i", "deeksteraj": "从外ᴱaj",
            "iuspeca": "某u种ˢᴾa", "taoismo": "道ᵀ主义o", "reeniris": "再内往is",
            "%reeniri%": "reeniri", "elektrokardiografio": "电o心ᴷᴰo记ᴳio",
            "lipo": "唇o", "@lip@o": "唇o", "graso": "脂o",
            "lipazo": "脂ᴸᴵazo", "@lipaz@o": "脂ᴸᴵazo", "@lipazo@": "脂ᴸᴵazo",
            "fosfolipazo": "磷ᶠᴼ脂ᴸᴵazo", "@rinkocefaloj@": "嘴ᴿo头ᶜoj",
            "@sialore@o": "唾ˢᴵoreo", "@sial@o": "硅铝o", "@Mi amas vin.@": "我 堆 酒.",
        }
        for stem, label in latest.items():
            word = stem + "o"
            expected["@" + stem + "@"] = label
            expected["@" + stem + "@o"] = label + "o"
            expected["@" + word + "@"] = label + "o"
            expected["%" + word + "%"] = word
            expected[word] = {"kardiografi": "心ᴷᴰo记ᴳi", "lipoliz": "脂ᴸᴵo解ᴸ",
                              "lipoprotein": "脂ᴸᴵo蛋白"}.get(stem, label) + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in latest}, latest)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))


if __name__ == "__main__":
    unittest.main()
