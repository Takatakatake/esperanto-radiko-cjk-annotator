"""Verify seven reviewed assignments in each of the three public apps."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ReviewedReadings(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "@anti@@pati@o": "反ᴬᴺ情o", "@anti@@ciklon@o": "反ᴬᴺ气旋o",
            "antipatia": "反ᴬᴺ情a", "antikorpo": "反ᴬᴺ体o", "rotango": "棕ᴿo",
            "tragopogono": "菊ᵀᴬo", "moteo": "蛾o", "rafino": "精ᴿo",
            "cefalaspidoformaj": "头ᶜ甲o形aj", "cefalaspidomorfoj": "头ᶜ甲o形ᴹoj",
            "@cefalaspidomorf@oj": "头ᶜ甲形ᴹoj", "@cefalaspid@o@morf@oj": "头ᶜ甲o形ᴹoj",
            "%antipatio%": "antipatio", "%@rafi@o%": "@rafi@o",
        }
        for root, label in (
                ("anticiklon", "反ᴬᴺ气旋"),
                ("antipati", "反ᴬᴺ情"),
                ("cefalaspid", "头ᶜ甲"),
                ("cefalaspidomorf", "头ᶜ甲形ᴹ"),
                ("piral", "蛾ᴾ"),
                ("rafi", "棕ᴿᶠ"),
                ("topinambur", "菊芋")):
            for ending in ("o", "oj", "on", "ojn"):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    for word in (stem + suffix, f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
                        cases[word] = ("头ᶜ甲" + ("O" if stem.isupper() else "o") + "形ᴹ"
                                       if root == "cefalaspidomorf" and word[0] != "@" else label) + suffix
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
