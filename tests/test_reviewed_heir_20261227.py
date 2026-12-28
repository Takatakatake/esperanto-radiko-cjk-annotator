"""Inherit existing identifiers and omit word-specific ad hoc identifiers."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {'metodik': '法ᴹ学ᴵ', 'metoksi': '甲ᴹᴱ氧', 'etoksi': '乙ᴱᵀ氧', 'eritropoezin': '红ᴱ生ᴾ素', 'hermafrodit': '两性', 'vulkaniz': '硫化'}
NORMAL = {'eritropoezin': '红ᴱo生ᴾin'}
RETAINED = {'vulkan': '火山', 'afrodit': '虫ᴬᴰ', 'metod': '法ᴹ'}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_heir_runtime", app / "esp_text_replacement_module.py")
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


class HeirAssignment(unittest.TestCase):
    def test_public_roots_and_selected_boundaries(self):
        cases = {"vulkanizi": "硫化i", "vulkanizilo": "硫化具o", "hermafroditeco": "两性性o",
                 "pseŭdohermafroditeco": "伪ᴾ两性性o", "hermafroditflora": "两性花a"}
        for root, value in {**APPROVED, **RETAINED}.items():
            for ending in ("o", "on", "oj", "ojn"):
                cases[root + ending] = NORMAL.get(root, value) + ending
                cases["@" + root + "@" + ending] = value + ending
            cases["@" + root + "o@"] = value + "o"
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


    def test_local_glosses_reuse_ordinary_senses(self):
        stems = ("heliograf", "heliografi", "magneton", "ditionat", "tetrationat", "vulkaniz")
        expected = {
            "JA": ("記す", "記述", "磁子", "ジチオン酸塩", "テトラチオン酸塩", "加硫する"),
            "ZH": ("书写", "记述", "磁子", "连二硫酸盐", "连四硫酸盐", "硫化"),
            "KO": ("쓰다", "기술", "마그네톤", "디티온산염", "테트라티온산염", "가황하다"),
        }
        for lang, glosses in expected.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            obj = json.loads((app / "app_data/置換リスト_ルビ.json").read_bytes())
            ordinary, = (v for k, v in obj.items() if "final_list" in k)
            local, = (v for k, v in obj.items() if "localized_string" in k)
            for stem, gloss in zip(stems, glosses, strict=True):
                for form in (stem, stem.upper(), stem.capitalize()):
                    row = next(r for r in local if r[0] in form)
                    self.assertEqual(row[0], form)
                    self.assertEqual(TAG.findall(row[1].replace("<br>", ""))[-1][1], gloss)
            for form in ("vulkaniz", "vulkanizil"):
                row = next(r for r in ordinary if r[0] == form)
                pieces = TAG.findall(row[1].replace("<br>", ""))[:2]
                self.assertEqual([s for s, _ in pieces], ["vulkan", "iz"])
                self.assertEqual("".join(v for _, v in pieces), glosses[-1])
            for form in (" metoksioj ", " metoksion ", " metoksiojn "):
                row = next(r for r in ordinary if r[0] == form)
                self.assertEqual([s for s, _ in TAG.findall(row[1])], ["metoksi"])
                self.assertTrue(row[1].endswith(form[8:]))
            del obj, ordinary, local
            gc.collect()
