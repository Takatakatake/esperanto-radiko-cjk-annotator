"""Inherit existing identifiers and omit word-specific ad hoc identifiers."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_short16_20261228.json").read_bytes())["assignments"].items()}
# The later review shortened the inherited psik mark, keeping the final i.
APPROVED.update(psikiatr="心ᴾ医", psikiatri="心ᴾ医i")
NORMAL = {"bibliofili": "经o爱ᶠi", "organizaci": "器ᴼ化态ᴬ",
          "iktiosaŭr": "鱼ᴵᴷ爬虫", "iĥtiosaŭr": "鱼ᴵᴴ̂爬虫"}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_short16_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    payload = json.loads((app / "app_data" / "置換リスト_漢字.json").read_bytes())

    def section(name):
        rows, = (v for k, v in payload.items() if name in k)
        for row in rows:
            row[1] = TAG.sub(r"\1", row[1])
        return rows

    output = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), PURE, reviewed_local_decompositions=True,
        assignment_edition="current")
    del payload
    gc.collect()
    return dict(zip(inputs, output.splitlines(), strict=True))


class ShortIAndInheritedIdentifiers(unittest.TestCase):
    def test_independent_roots_and_learner_readings(self):
        self.assertEqual(len(APPROVED), 16)
        cases = {"telefonis": "远声ᶠᴼis", "@telefon@i": "远声ᶠᴼi", "%telefoni%": "telefoni",
                 "bibliofilo": "经o爱ᶠo", "dodekafonismo": "十二声ᶠᴼ主义o",
                 "radiotelefonia": "射ᴿo远声ᶠᴼia", "teozofio": "神ᵀ智io",
                 "@psikiatr@io": "心ᴾ医io", "psikiatrie": "心ᴾ医ie"}
        for root, value in APPROVED.items():
            for ending in ("o", "on", "oj", "ojn", "a", "an", "aj", "ajn"):
                cases[root + ending] = NORMAL.get(root, value) + ending
                cases["@" + root + "@" + ending] = value + ending
            cases["@" + root + "o@"] = value + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = {r[0]: r[1] for r in csv.reader(source) if len(r) == 2}
            for root, value in APPROVED.items():
                self.assertEqual(table[root], value, (lang, root))
            result = run(app, cases)
            for spelling, display in cases.items():
                self.assertEqual(result[spelling], display, (lang, spelling))

    def test_reviewed_senses_without_reassigning_the_standalone_parts(self):
        terms = ("telefoni", "dodekafoni", "bibliofili", "dekalog", "psikiatri", "dakriocistit")
        for lang, labels, readings in (
            ("JA", ("電話通信", "十二音技法", "愛書趣味", "十戒", "精神医学", "涙嚢炎"),
             ("音", "書物", "戒め", "精神科医", "神智学")),
            ("ZH", ("电话通信", "十二音技法", "爱书", "十诫", "精神医学", "泪囊炎"),
             ("音", "书", "诫", "精神科医生", "神智学")),
            ("KO", ("전화 통신", "12음기법", "애서 취미", "십계명", "정신의학", "눈물주머니염"),
             ("음", "책", "계명", "정신과의", "신지학")),
        ):
            path = ROOT / ("Esperanto-Kanji-Ruby-" + lang) / "app_data/置換リスト_ルビ.json"
            rules = json.loads(path.read_bytes())
            ordinary, = (v for k, v in rules.items() if "final_list" in k)
            marked, = (v for k, v in rules.items() if "localized_string" in k)
            for root, value in zip(terms, labels, strict=True):
                row = next(r for r in marked if r[0] in root)
                self.assertEqual(TAG.findall(row[1].replace("<br>", "")), [(root, value)])
            sample = {
                "dodekafoni": ("fon", readings[0]), "dodekafonism": ("fon", readings[0]),
                "bibliofili": ("bibli", readings[1]), "bibliofil": ("bibli", readings[1]),
                "dekalog": ("log", readings[2]), "psikiatr": ("psikiatr", readings[3]),
                " teozofio ": ("teozofi", readings[4]), " psikiatrio ": ("psikiatri", labels[4]),
                " psikiatria ": ("psikiatri", labels[4]), " telefonio ": ("telefoni", labels[0]),
            }
            for word, reading in sample.items():
                row = next(r for r in ordinary if r[0] == word)
                self.assertIn(reading, TAG.findall(row[1].replace("<br>", "")), (lang, word))


if __name__ == "__main__":
    unittest.main()
