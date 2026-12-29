"""Check the five approved labels and three reassigned tree identifiers."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_naut30_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_naut30_runtime", app / "esp_text_replacement_module.py")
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



class PlantAndFishTests(unittest.TestCase):
    def test_tree_identifiers_and_current_readings(self):
        self.assertEqual(APPROVED, {
            "hematoksil": "血ᴴᵀ木ᴷ", "eritroksil": "红ᴱ木ᴷ", "podokarp": "足ᴾᴼ果",
            "latimeri": "矛尾鱼ᴸ", "artokarp": "面包果", "hortensi": "木ᴴᵀ",
            "eŭkalipt": "木ᴱᴷ", "palisandr": "木ᴾᴰ",
        })
        expected = {
            "hematoksilino": "血ᴴᵀ木ᴷino", "hematoksilinojn": "血ᴴᵀ木ᴷinojn",
            "pterokarpo": "翅果o", "dipterokarpo": "二ᴰᴵ翅果o",
        }
        for stem, label in APPROVED.items():
            expected["@" + stem + "@"] = label
            for ending in ("o", "oj", "on", "ojn"):
                word = stem + ending
                expected[word] = label + ending
                # Inside @...@, on is itself a root. Keep the ending outside
                # the markers to obtain the ordinary accusative spelling.
                expected["@" + word + "@"] = label + ("分" if ending == "on" else ending)
                expected["@" + stem + "@" + ending] = label + ending
                expected["%" + word + "%"] = word
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))


if __name__ == "__main__":
    unittest.main()
