"""The nine approved labels keep the existing roots and their boundaries."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {
    "guf": "枭ᴳ", "flog": "棕ᶠᴸ", "gnidi": "木ᴳᴵ", "plural": "复ᴾᴸ",
    "biceps": "二ᴮ头肌", "diod": "二ᴰᴵ极管", "mikoz": "菌ᴹ症ᴼ",
    "konioz": "尘症ᴼ", "pneŭmonokonioz": "肺ᴾᴺ尘症ᴼ",
}
RETAINED = {"fenik": "棕ᶠ", "paŭs": "复ᴾ", "dafn": "木ᴰᶠ", "dual": "双ᴰ",
            "singular": "单ˢ", "mono": "单", "ripet": "复", "mezere": "木ᴹᶻ"}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_nine_runtime", app / "esp_text_replacement_module.py")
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


class NineRootAssignments(unittest.TestCase):
    def test_public_roots_and_selected_boundaries(self):
        cases = {
            "pluralismo": "复ᴾᴸ主义o", "braka bicepso": "臂a 二ᴮ头肌o",
            "femura bicepso": "股ᶠa 二ᴮ头肌o", "aktinomikozo": "射ᴬo菌ᴹ症ᴼo",
            "lumeliganta diodo": "光出使在a 二ᴰᴵ极管o",
            "@pneŭmon@@konioz@o": "肺ᴾᴺ尘症ᴼo",
            "@pneŭmon@o@konioz@o": "肺ᴾᴺo尘症ᴼo",
        }
        for root, value in APPROVED.items():
            loose = "肺ᴾᴺo尘症ᴼ" if root == "pneŭmonokonioz" else value
            for ending in ("o", "oj", "on", "ojn"):
                cases[root + ending] = loose + ending
                cases["@" + root + "@" + ending] = value + ending
        for root in ("fenik", "paŭs", "dafn", "dual", "singular", "mezere"):
            cases[root + "o"] = RETAINED[root] + "o"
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
