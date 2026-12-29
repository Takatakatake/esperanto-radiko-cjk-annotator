"""The photo and light senses, ne/ornit and isolated numeric glosses."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_photo3_20261229.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"
GLOSS = "HTML格式_Ruby文字_大小调整"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "photo3_runtime", app / "esp_text_replacement_module.py")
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


class PhotoAndNumberTests(unittest.TestCase):
    def test_current_roots_and_original_boundaries(self):
        self.assertEqual(APPROVED, {"fotograf": "拍记ᴳ", "ilumin": "照", "neornit": "新ᴺᴱ鸟ᴼ"})
        cases = {
            "fotografo": "拍o记ᴳo", "fotografisto": "拍o记ᴳ家o",
            "fotografi": "拍o记ᴳi", "fotografio": "拍o志ᴳo",
            "@fotografi@o": "拍志ᴳo", "@fotograf@i": "拍记ᴳi",
            "fotografitaj": "拍记ᴳ受aj", "iluminis": "照is",
            "iluminacio": "照ᴵᶜo", "@iluminaci@o": "照ᴵᶜo",
            "neornitoj": "新ᴺᴱ鸟ᴼoj", "@ne@": "不", "%neornitoj%": "neornitoj",
            "@di@": "二ᴰᴵ", "@di@o": "神o", "@tetra@": "四ᵀᴬ", "@tetra@o": "野鸡ᵀo",
        }
        for stem, label in APPROVED.items():
            for ending in ("", "o", "oj", "ojn", "a", "i"):
                cases["@" + stem + "@" + ending] = label + ending
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), cases, PURE)
            for word, expected in cases.items():
                self.assertEqual(result[word], expected, (lang, word))

    def test_numeric_gloss_is_scoped_to_the_selected_occurrence(self):
        for lang, two, four, deity, bird in (
                ("JA", "二", "四", "神", "エゾライチョウ"),
                ("ZH", "二", "四", "神", "雷鸟"),
                ("KO", "이", "사", "신", "들꿩")):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            expected = {
                "@di@": two, "@Di@": two, "(@DI@)": two,
                "@tetra@": four, "@Tetra@": four, "(@TETRA@)": four,
                "@di@etilo": two, "@di@@metoksi@o": two,
                "@di@@tionat@o": two, "@tetra@@tionat@o": four,
                "@tetra@gramo": four, "@di@a": deity,
            }
            for ending in ("o", "oj", "on", "ojn"):
                expected["@di@" + ending] = deity
                expected["@tetra@" + ending] = bird
            protected = "%@di@ @tetra@%"
            rt = load_runtime(app)
            result = convert(app, rt, [*expected, protected], GLOSS)
            for word, gloss in expected.items():
                self.assertEqual(TAG.search(result[word])[2].replace("<br>", ""), gloss, (lang, word))
            self.assertNotIn("<ruby>", result[protected])
            for edition, enabled in (("legacy", True), ("current", False)):
                test = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "@di@", [], [["di", "local", "@10000@"]], [],
                    [["ditionat", '<ruby>di<rt>2</rt></ruby><ruby>tionat<rt>X</rt></ruby>', "$10000$"]],
                    [], GLOSS, reviewed_local_decompositions=enabled, assignment_edition=edition)
                self.assertEqual(test.strip(), "local")


if __name__ == "__main__":
    unittest.main()
