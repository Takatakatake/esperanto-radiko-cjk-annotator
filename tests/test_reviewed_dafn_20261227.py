"""The dafn assignment keeps the boundary with dafni and all neighbouring identifiers."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {"dafn": "木ᴰᶠ"}
RETAINED = {"gnidi": "木ᴳᴵ", "mezere": "木ᴹᶻ", "dafni": "虾ᴰ", "dalbergi": "木ᴰᴮ",
            "damar": "木ᴰᴹ", "dileni": "木ᴰᴸ", "dipterik": "木ᴰᴾ",
            "drimis": "木ᴰᴿ", "duri": "木ᴰᵁ"}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_dafn_runtime", app / "esp_text_replacement_module.py")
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


class DafnAssignment(unittest.TestCase):
    def test_public_roots_and_selected_boundaries(self):
        cases = {"@dafno@": "木ᴰᶠo", "@dafnio@": "虾ᴰo"}
        for root, value in {**APPROVED, **RETAINED}.items():
            for ending in ("o", "on", "oj", "ojn"):
                cases[root + ending] = value + ending
                cases["@" + root + "@" + ending] = value + ending
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = {r[0]: r[1] for r in csv.reader(source) if len(r) == 2}
            for root, value in {**APPROVED, **RETAINED}.items():
                self.assertEqual(table[root], value, (lang, root))
            result = run(app, cases)
            for spelling, display in cases.items():
                self.assertEqual(result[spelling], display, (lang, spelling))
