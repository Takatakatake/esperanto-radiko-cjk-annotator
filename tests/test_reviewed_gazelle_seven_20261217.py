"""Check the antelope, beetle and dietik readings and distinguish two ambiguous nouns."""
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
    def test_noun_selection_does_not_override_user_rules_or_legacy(self):
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_noun_" + lang, app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                local = [["metil", "甲ᴹ", "@12000@"], ["hipokastan", "木ᴴˢ", "@12001@"]]
                normal = [["metil", "甲基", "$1234567$"], ["hipokastan", "马栗", "$1234568$"]]

                def render(text, enabled=True, edition="current", fmt=PURE, extra=()):
                    return rt.orchestrate_comprehensive_esperanto_text_replacement(
                        text, [], local, [], list(extra) + normal, [], fmt,
                        reviewed_local_decompositions=enabled, assignment_edition=edition).strip()

                sample = "metilo, hipokastano"
                self.assertEqual(render(sample), "甲基o, 木ᴴˢo")
                self.assertEqual(render(sample, enabled=False), "甲基o, 马栗o")
                self.assertEqual(render(sample, edition="legacy"), "甲基o, 马栗o")
                self.assertEqual(render(sample, fmt="HTML格式_Ruby文字_大小调整"), "甲基o, 马栗o")
                self.assertEqual(render(sample, extra=[["metilo", "custom", "$9000001$"]]),
                                 "custom, 木ᴴˢo")
                self.assertEqual(render(sample, extra=[[sample, "override", "$9000002$"]]),
                                 "override")
                controls = "metilalkoholo hipokastanacoj etmetilo metilojx hipokastanoj2"
                self.assertEqual(render(controls), render(controls, enabled=False))

    def test_readings_and_explicit_boundaries(self):
        cases = {
            "melo": "鼠ᴹᴸo", "@mel@o": "鼠ᴹᴸo", "melomanio": "melo狂o",
            "BRAHXINO": "甲ᴮᴴ̂O", "brahxino": "甲ᴮᴴ̂o", "@brahxin@o": "甲ᴮᴴ̂o",
            "melolonto": "甲ᴹᴸo", "bupresto": "甲ᴮᴿo", "antilopo": "羚ᴬo",
            "lagrio": "甲ᴸo", "leptinotarso": "甲ᴸᴾo",
            "dietikisto": "节学ᴵ家o", "@diet@@ik@o": "节学ᴵo",
            "@indikator@o": "指ᴵ具ᴬo", "@naŭtik@o": "航ᴺᴬ学ᴵo",
            "indikilo": "指ᴵ具o", "@indik@@ator@o": "指ᴵ具ᴬo",
            "@naŭt@o": "航ᴺᴬo", "@naŭt@@ik@o": "航ᴺᴬ学ᴵo",
            "@NAUXTIK@O": "航ᴺᴬ学ᴵO", "@NAUXTIKON@": "航ᴺᴬ学ᴵON",
            "nauxtiko": "航ᴺᴬ学ᴵo", "@nau^tik@o": "航ᴺᴬ学ᴵo",
            "hipokaŝtano": "马ᴴ栗o", "metilo, hipokastano.": "甲ᴹᴱ基ᴵo, 木ᴴˢo.",
            "%metilo%": "metilo", "%hipokastano%": "hipokastano",
        }
        for root, label in (
                ("indikator", "指ᴵ具ᴬ"),
                ("naŭtik", "航ᴺᴬ学ᴵ"),
                ("alcelaf", "羚ᴬᴸ"),
                ("boselaf", "羚ᴮ"),
                ("tragelaf", "羚ᵀ"),
                ("brakin", "甲ᴮᴷ"),
                ("braĥin", "甲ᴮᴴ̂"),
                ("melo", "甲ᴹᴼ"),
                ("dietik", "节学ᴵ"),
                ("metil", "甲ᴹ"),
                ("hipokastan", "木ᴴˢ")):
            for ending in ("o", "oj", "on", "ojn"):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    for word in (stem + suffix, f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
                        normal = root == "metil" and not word.startswith("@")
                        cases[word] = ("甲ᴹᴱ基ᴵ" if normal else label) + suffix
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
