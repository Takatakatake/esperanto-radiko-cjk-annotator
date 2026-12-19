"""Check reviewed bird and language terms and the aerobic/anaerobic boundary."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class BonvolFive(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "bonvolu": "良愿u", "@bonvol@u": "良愿u", "@bonvolu@": "良愿u",
            "@bon@@vol@u": "良愿u", "bonvole": "良愿e", "volo": "愿o",
            "cirkuli": "环ᶜᴿi", "@sxterno@": "鸥ˢ̂o",
            "anaerobia": "无ᴬ气生ᴮᴵa", "@anaerobi@a": "无ᴬ气生ᴮᴵa", "%anaerobia%": "anaerobia",
            "aerobia": "气o生ᴮᴵa", "@aerobi@a": "气生ᴮᴵa", "@aerobia@": "气生ᴮᴵa",
            "malaerobia": "反气o生ᴮᴵa", "neaerobia": "不气o生ᴮᴵa",
            "manometro": "压ᴹᴺo计ᴹo", "@manometr@o": "压ᴹᴺ计ᴹo",
        }
        for root, label in (
                ("kakofoni", "劣ᴷ声ᶠᴼ"), ("ŝtern", "鸥ˢ̂"),
                ("cirkaet", "鹰ᶜᵀ"), ("cirku", "鹰ᶜ")):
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

    def test_oxygen_annotations(self):
        for lang, aerobic, anaerobic in (
                ("JA", "好気性", "嫌気性"), ("ZH", "好氧", "厌氧"), ("KO", "호기성", "혐기성")):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_glosses", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                source = "anaerobia @anaerobi@a anaerobiajn @aerobi@a @aerobia@"
                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    source, [], [], [], [], [], "HTML格式_Ruby文字_大小调整",
                    reviewed_local_decompositions=True, assignment_edition="current")
                self.assertEqual(re.findall(r"<rt[^>]*>(.*?)</rt>", result),
                                 [anaerobic] * 3 + [aerobic] * 2)
                self.assertIn(source.replace("@", ""), RUBY.sub(r"\1", result))


if __name__ == "__main__":
    unittest.main()
