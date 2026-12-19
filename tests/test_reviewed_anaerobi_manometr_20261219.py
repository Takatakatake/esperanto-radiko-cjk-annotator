"""Check nine assignments, measurement contexts and explicit boundaries."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class AnaerobiManometr(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "meteoro": "陨o", "@meteor@@ism@o": "陨主义o", "%meteorismo%": "meteorismo",
            "@man@o": "手o", "@man@o@metr@o": "压ᴹᴺo计ᴹo", "termometro": "热ᵀo计ᴹo",
            "sfigmomanometro": "脉ˢo压ᴹᴺo计ᴹo", "@sfigmomanometro@": "脉ˢo压ᴹᴺ计ᴹo",
            "kureti": "刮勺i", "kuretado": "刮勺行o",
        }
        for root, label in (
                ("anaerobi", "无ᴬ气生ᴮᴵ"),
                ("arkiteŭt", "鱼ᴬᴿᴷ"),
                ("kokotraŭst", "雀ᴷᴷ"),
                ("gip", "鹰ᴳᴾ"),
                ("brunfelsi", "茄ᴮᴿ"),
                ("cestr", "茄ᶜ"),
                ("meteorism", "鼓肠"),
                ("kuret", "刮勺"),
                ("manometr", "压ᴹᴺ计ᴹ")):
            for ending in (("a", "aj", "an", "ajn", "ojn") if root == "anaerobi"
                           else ("o", "oj", "on", "ojn")):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    plain = {"anaerobi": "无ᴬn气o生ᴮᴵ", "manometr": "压ᴹᴺo计ᴹ"}.get(root, label)
                    cases[stem + suffix] = (plain.upper() if stem.isupper() else plain) + suffix
                    for word in (f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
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

    def test_medical_annotations(self):
        for lang, disease, adjective in (
                ("JA", "鼓腸症", "嫌気性"), ("ZH", "鼓肠症", "厌氧"), ("KO", "고창증", "혐기성")):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_glosses", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                source = "meteorismo @meteorism@o @anaerobiajn@"
                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    source, [], [], [], [], [], "HTML格式_Ruby文字_大小调整",
                    reviewed_local_decompositions=True, assignment_edition="current")
                self.assertEqual("".join(re.findall(r"<rt[^>]*>(.*?)</rt>", result)),
                                 disease + disease + adjective)
                self.assertIn("meteorismo meteorismo anaerobiajn", RUBY.sub(r"\1", result))


if __name__ == "__main__":
    unittest.main()
