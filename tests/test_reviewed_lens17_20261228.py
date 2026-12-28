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
    (ROOT / "_analysis_20260625/reviewed_lens17_20261228.json").read_bytes())["assignments"].items()}
NORMAL = {root: value.replace("镜", "o镜") for root, value in APPROVED.items() if root in (
    "bronkoskopi", "ezofagoskopi", "faringoskopi", "gastroskopi", "oftalmoskopi",
    "otoskopi", "rektumoskopi", "spektroskopi", "stomatoskopi")}
NORMAL["radiofoni"] = "射ᴿo声ᶠᴼi"
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_lens17_runtime", app / "esp_text_replacement_module.py")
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
        self.assertEqual(len(APPROVED), 17)
        cases = {"ekvizetopsidoj": "马ᴱ尾opsidoj", "%ekvizeto%": "ekvizeto",
                 "@stereofon@io": "立体声ᶠᴼio", "@hiper@@estez@io": "超感ᴱio"}
        for root, value in APPROVED.items():
            for ending in ("o", "on", "oj", "ojn", "a", "an", "aj", "ajn"):
                cases[root + ending] = NORMAL.get(root, value) + ending
                cases["@" + root + "@" + ending] = value + ending
            if root.endswith("i"):
                cases["@" + root[:-1] + "@io"] = value + "o"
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

if __name__ == "__main__":
    unittest.main()
