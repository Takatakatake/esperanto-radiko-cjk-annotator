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
    (ROOT / "_analysis_20260625/reviewed_free114_20261229.json").read_bytes())["assignments"].items()}
# The 2026-12-30 review reassigns the former podokarp code to palisandr.
APPROVED["palisandr"] = "木ᴾᴰ"
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_free114_runtime", app / "esp_text_replacement_module.py")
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



class CurrentIdentifierChecks(unittest.TestCase):
    def test_targeted_forms(self):
        cases = {
            "bi": "二ᴮ", "@bi@": "生ᴮ", "@bio@": "生ᴮᴼ",
            "tamen": "却", "kilo": "龙骨o", "kilometro": "千ᴷ米o",
            "telegramo": "远图ᴳᴹo", "anaerobia": "无ᴬ气生ᴮa",
            "emu": "倾u", "@em@u": "倾u", "@emuo@": "鸟ᴱo",
            "psikologio": "心ᴾo学ᴸᴳo", "bicepso": "二ᴮ头肌o",
            "dero": "豆ᴰᴿo", "kalamakoro": "木ᴷᴬ草ᴬᴼo", "kalam-akoro": "木ᴷᴬ-草ᴬᴼo",
            "couderc": "couderc", "nefrito": "肾ᴺ炎ᵀo", "%feministojn%": "feministojn",
        }
        for stem, endings in {
            'anter': 'an ajn',
            'fonet': 'o oj on ojn a aj an ajn e en',
            'foni': 'an ajn en',
            'eki': 'a aj an ajn e en',
            'emu': 'a aj an ajn e en',
            'galag': 'ajn',
            'karpen': 'ajn',
            'katalp': 'ajn',
            'mant': 'an ajn en',
            'meli': 'aj ajn en',
            'tam': 'ajn',
            'tipul': 'ajn',
            'kalam': 'en',
            'filant': 'ajn',
            'kvasi': 'ajn',
            'arum': 'aj an ajn en',
            'fikari': 'ajn',
            'biont': 'aj an ajn en',
            'feminist': 'ojn ajn',
        }.items():
            for ending in endings.split():
                cases[stem + ending] = APPROVED[stem] + ending
        for ending in "o oj on ojn a aj an ajn e en".split():
            cases["katederal" + ending] = "katederal" + ending
        self.assertEqual(len(APPROVED), 113)
        for stem, label in APPROVED.items():
            cases["@" + stem + "@o"] = label + "o"

        for lang in ("JA", "ZH", "KO"):
            directory = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = directory / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            data = json.loads((directory / "app_data/explicit_occurrence_senses.json").read_bytes())
            mineral, = (x for x in data["senses"] if x["sense_key"] == "nefrit.mineral")
            self.assertEqual(mineral["display"], "软玉")
            self.assertEqual(mineral["default_display"], "肾ᴺ炎ᵀ")
            note = ("生物体", "生物体", "생물체")[("JA", "ZH", "KO").index(lang)]
            glosses = json.loads((directory / "app_data/置換リスト_ルビ.json").read_bytes())
            local, = (v for k, v in glosses.items() if "localized_string" in k)
            terms = {r: TAG.findall(v.replace("<br>", "")) for r, v, _ in local
                     if r in {"biont", "Biont", "BIONT", "biontologi", "ont"}}
            for spelling in ("biont", "Biont", "BIONT"):
                self.assertEqual(terms[spelling], [(spelling, note)])
            self.assertEqual([k for k, _ in terms["biontologi"]], ["bi", "ont", "logi"])
            self.assertNotEqual(terms["ont"][0][1], terms["biontologi"][1][1])
            del glosses, local
            result = run(directory, cases)
            for word, expected in cases.items():
                self.assertEqual(result[word], expected, (lang, word))


if __name__ == "__main__":
    unittest.main()
