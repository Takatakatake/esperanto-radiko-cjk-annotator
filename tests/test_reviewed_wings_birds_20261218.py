"""Guard eight current readings, grammatical endings and explicit split markers."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class WingsAndBirds(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "sekvoj": "随oj",
            "sekvojn": "随ojn",
            "@sekv@oj": "随oj",
            "sekvojadendro": "巨杉o",
            "sekvojadendrojn": "巨杉ojn",
            "@sekvojadendr@o": "巨杉o",
            "@pirol@o": "雀ᴾᴿo",
            "@gipaet@o": "鹰ᴳo",
            "@bi@@plan@o": "生ᴮᴵ划o",
            "@mono@@plan@o": "单划o",
            "@delt@@oid@o": "三角洲似ᴼo",
            "@bi@o": "生ᴮᴵo",
            "@oid@o": "似ᴼo",
            "@delt@o": "三角洲o",
            "@plan@o": "划o",
            "@plane@o": "翼o",
            "planoj": "划oj",
            "planeojn": "翼ojn",
            "ĉefplaneo": "首翼o",
            "delto": "三角洲o",
            "deltoj": "三角洲oj",
            "trigonoj": "三角ᵀᴿoj",
            "@tetraon@o": "松鸡o",
            "@perdrik@o": "野鸡ᴾᴿo",
            "@frankolin@o": "野鸡ᶠᴿo",
            "@bonazi@o": "野鸡o",
            "%biplano%": "biplano",
            "%monoplano%": "monoplano",
            "%sekvojo%": "sekvojo",
            "%deltoido%": "deltoido",
        }
        for root, label in (
                ("alektor", "野鸡ᴬ"),
                ("sekvoj", "杉ˢ"),
                ("pirul", "雀ᴾᵁ"),
                ("neofron", "鹰ᴺᶠ"),
                ("pinikol", "松雀"),
                ("monoplan", "单翼"),
                ("biplan", "二ᴮ翼"),
                ("deltoid", "三角似ᴼ")):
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
