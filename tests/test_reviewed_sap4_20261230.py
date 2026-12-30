"""Check four revised labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_sap4_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_sap4_runtime", app / "esp_text_replacement_module.py")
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



class ComponentTests(unittest.TestCase):
    def test_current_identifiers(self):
        self.assertEqual(APPROVED, {
            "sapind": "皂树", "ksifi": "剑鱼", "stratiot": "草ˢᴼ", "strelici": "草ˢᵀᴿ",
        })
        expected = {
            "sapherbo": "皂草o", "saponario": "皂草o", "saparbo": "皂树o",
            "@sap@@arb@o": "皂树o", "spadfiŝo": "剑ˢ鱼o", "@spad@@fiŝ@o": "剑ˢ鱼o",
            "glavfiŝo": "剑鱼o", "@glav@@fiŝ@o": "剑鱼o", "glavofiŝo": "剑o鱼o",
        }
        for stem, label in APPROVED.items():
            for end in ("o", "oj", "on", "ojn", "a", "aj", "an", "ajn"):
                expected[stem + end] = expected["@" + stem + "@" + end] = label + end
            expected["@" + stem + "o@"] = label + "o"
            expected["%" + stem + "o%"] = stem + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))

    def test_marked_glosses(self):
        # Matching kanji must retain distinct one-root and two-root glosses.
        samples = [
            ("sapindo", ["sapind"], "@sapind@o"),
            ("saparbo", ["sap", "arb"], "@sap@@arb@o"),
            ("ksifio", ["ksifi"], "@ksifi@o"),
            ("glavfiŝo", ["glav", "fiŝ"], "@glav@@fiŝ@o"),
            ("spadfiŝo", ["spad", "fiŝ"], "@spad@@fiŝ@o"),
            ("stratioto", ["stratiot"], "@stratiot@o"),
            ("strelicio", ["strelici"], "@strelici@o"),
        ]
        words = [text for literal, _, marked in samples for text in (literal, marked)]
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            result = convert(app, load_runtime(app), words, GLOSS)
            for literal, expected, marked in samples:
                # Some localized component notes use a longer synonym.
                for word in (literal, marked):
                    parts = TAG.findall(result[word].replace("<br>", ""))
                    self.assertEqual([root for root, _ in parts], expected, (lang, word))
                    self.assertTrue(all(note for _, note in parts))
                if len(expected) == 1:
                    self.assertEqual(result[literal].removesuffix("<br>"),
                                     result[marked].removesuffix("<br>"), (lang, marked))


if __name__ == "__main__":
    unittest.main()
