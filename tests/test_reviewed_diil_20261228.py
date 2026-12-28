"""Preserve independent assignments while using chemical labels in 32 learner words."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCOPE = json.loads((ROOT / "_analysis_20260625/reviewed_diil_20261228.json").read_bytes())
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


# A later approval changes just three of the formerly retained roots.
RETAINED = dict(SCOPE["retained"])
for key, old, new in (("dietil", "二乙基", "二ᴰᴵ乙ᴱᵀ基ᴵ"),
                      ("dimetoksi", "二甲氧", "二ᴰᴵ甲ᴹᴱ氧"),
                      ("salikilat", "柳基盐ᴬ", "柳基ᴵ盐ᴬ")):
    if RETAINED[key] != old:
        raise ValueError(f"Unexpected pre-review label for {key}")
    RETAINED[key] = new


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_diil_runtime", app / "esp_text_replacement_module.py")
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


class DiilAssignment(unittest.TestCase):
    def test_learner_words_and_independent_assignments(self):
        words = SCOPE["words"]
        self.assertEqual(len(words), 32)
        self.assertEqual(sum(len(r["segments"]) for r in words.values()), 33)
        cases = {r["stem"] + "o": r["after"] for r in words.values()}
        cases.update({"@met@ilo": "甲ᴹᴱ基ᴵo", "%metilo%": "metilo",
                      "@di@etilo": "二ᴰᴵ乙ᴱᵀ基ᴵo", "@di@@metoksi@o": "二ᴰᴵ甲ᴹᴱ氧o"})
        for root, value in RETAINED.items():
            cases["@" + root + "@o"] = value + "o"
            if root in ("metil", "etil", "dietil", "dimetoksi"):
                cases["@" + root + "o@"] = value + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = {r[0]: r[1] for r in csv.reader(source) if len(r) == 2}
            for root, value in RETAINED.items():
                self.assertEqual(table[root], value, (lang, root))
            result = run(app, cases)
            for spelling, display in cases.items():
                self.assertEqual(result[spelling], display, (lang, spelling))
