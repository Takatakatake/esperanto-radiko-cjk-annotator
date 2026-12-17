"""Protect whole-root readings, split compounds and both senses of tetra."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ParticlesAndBirds(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "tetra": "四ᵀᴬ", "tetrao": "野鸡ᵀo", "tetraon": "野鸡ᵀon",
            "@tetra@": "四ᵀᴬ", "@tetra@on": "野鸡ᵀon", "@tetraon@": "松鸡",
            "tetragramo": "四ᵀᴬ字ᴳᴹo", "tetraonedoj": "松鸡科ᴱoj",
            "bonazio": "野鸡o", "poliplektro": "野鸡ᴾo", "pinkoko": "松鸡o",
            "rokperdriko": "岩野鸡ᴾᴿo", "kantaridino": "甲ᴷᴺino",
            "tabanedoj": "蝇ᵀ科ᴱoj", "telekopiilo": "远复ᴷ具o",
            "@fot@o": "拍o", "@on@o": "分o", "@fot@@on@o": "拍分o",
            "@prot@@on@o": "质子分o", "@elektr@@on@o": "电分o",
            "@tele@@kopi@o": "远复ᴷo", "%tetraono%": "tetraono",
            "@indikator@o": "指ᴵ具ᴬo", "@naŭtik@o": "航ᴺᴬ学ᴵo",
        }
        for root, label in (
                ("lolig", "鱼ᴸᴸ"),
                ("telekopi", "远复ᴷ"),
                ("ip", "甲ᴵ"),
                ("kantarid", "甲ᴷᴺ"),
                ("proton", "质子子ᴼ"),
                ("elektron", "电子ᴼ"),
                ("foton", "光ᶠ子ᴼ"),
                ("taban", "蝇ᵀ"),
                ("perdrik", "野鸡ᴾᴿ"),
                ("frankolin", "野鸡ᶠᴿ"),
                ("tetraon", "松鸡")):
            for ending in ("o", "oj", "on", "ojn"):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    for word in (stem + suffix, f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
                        cases[word] = label + suffix
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_forms", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                data = json.loads((app / "app_data/置換リスト_漢字.json").read_bytes())

                def section(name):
                    rows, = (v for k, v in data.items() if name in k)
                    for row in rows:
                        row[1] = RUBY.sub(r"\1", row[1])
                    return rows

                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "\n".join(cases), [], section("localized_string"), [], section("final_list"),
                    section("for_2char"), PURE, reviewed_local_decompositions=True,
                    assignment_edition="current")
                for word, actual in zip(cases, result.strip().splitlines(), strict=True):
                    self.assertEqual(actual.strip(), cases[word], (lang, word))
                del data
                gc.collect()


if __name__ == "__main__":
    unittest.main()
