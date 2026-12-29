"""Check the approved horse, sulfur and triangle readings in all three apps."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_hipo9_20261229.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_hipo9_runtime", app / "esp_text_replacement_module.py")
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


class ReviewedHipoChecks(unittest.TestCase):
    def test_targeted_forms(self):
        cases = {
            "hipokastano": "木ᴴˢo", "@hipokastan@o": "木ᴴˢo",
            "hipokastanacoj": "马ᴴ栗科ᴬoj", "hipotezo": "亚题ᵀᶻo",
            "trigonelo": "豆ᵀo", "@trigon@o@metri@o": "三角o计ᴹᵀo",
            "%trigonometrio%": "trigonometrio", "%hipopotamo%": "hipopotamo",
        }
        self.assertEqual(len(APPROVED), 9)
        for stem, label in APPROVED.items():
            for ending in "o oj on ojn a aj an ajn".split():
                normal = label
                # Keep the existing connector and the scoped noun breakdowns.
                if stem == "trigonometri":
                    normal = "三角o计ᴹᵀ"
                elif ending.startswith("o") and stem in ("ditionat", "tetrationat"):
                    normal = ("二ᴰᴵ" if stem == "ditionat" else "四ᵀᴬ") + "tion盐ᴬ"
                cases[stem + ending] = normal + ending
                cases["@" + stem + "@" + ending] = label + ending
            cases["@" + stem + "o@"] = label + "o"
        for lang in ("JA", "ZH", "KO"):
            directory = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = directory / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = run(directory, cases)
            for word, expected in cases.items():
                self.assertEqual(result[word], expected, (lang, word))


if __name__ == "__main__":
    unittest.main()
