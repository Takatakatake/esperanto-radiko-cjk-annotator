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
    (ROOT / "_analysis_20260625/reviewed_inherit9_20261228.json").read_bytes())["assignments"].items()}
NORMAL = {"uratemi": "ur盐ᴬ血ᴱ", "fibrinogen": "纤ino生ᴳ",
          "taoism": "tao主义", "taoist": "tao家"}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_inherit9_runtime", app / "esp_text_replacement_module.py")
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


class InheritedIdentifiers(unittest.TestCase):
    def test_independent_roots_and_learner_readings(self):
        self.assertEqual(len(APPROVED), 9)
        cases = {"bifenilojn": "二ᴮfen基ᴵojn", "Bifenilojn": "二ᴮfen基ᴵojn",
                 "BIFENILOJN": "二ᴮFEN基ᴵOJN", "magneton": "磁on", "@magnet@on": "磁on",
                 "butilo": "培具o", "@butil@o": "培具o", "butilaj": "培具aj",
                 "%dietilo%": "dietilo", "%bifenilojn%": "bifenilojn"}
        for root, value in APPROVED.items():
            for ending in ("o", "on", "oj", "ojn"):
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

    def test_chemical_glosses(self):
        for lang, expected in {
            "JA": ("ブチルヒドロキシ", "ジメトキシ", "ジエチル", "ビフェニル"),
            "ZH": ("丁基羟基", "二甲氧基", "二乙基", "联苯"),
            "KO": ("부틸하이드록시", "다이메톡시", "다이에틸", "바이페닐"),
        }.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            rules = json.loads((app / "app_data/置換リスト_ルビ.json").read_bytes())
            ordinary, = (v for k, v in rules.items() if "final_list" in k)
            words = ("butilhidroksi", "dimetoksi", "dietil", "bifenil")
            for word, gloss in zip(words, expected, strict=True):
                row = next(r for r in ordinary if r[0] == f" {word}ojn ")
                self.assertEqual(TAG.findall(row[1].replace("<br>", "")), [(word, gloss)])
                self.assertTrue(row[1].endswith("ojn "))
            local, = (v for k, v in rules.items() if "localized_string" in k)
            for form in ("dimetoksi", "Dimetoksi", "DIMETOKSI"):
                marked = next(r for r in local if r[0] in form)
                self.assertEqual(marked[0], form)
                self.assertEqual(TAG.findall(marked[1].replace("<br>", "")), [(form, expected[1])])
            del ordinary, local, rules
            gc.collect()
