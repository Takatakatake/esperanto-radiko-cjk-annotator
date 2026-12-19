"""Verify the eight approved readings and their root boundaries across all current dictionaries."""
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
            "@anti@": "反ᴬᴺ", "@fon@": "底ᶠᴼ", "@anti@@fon@o": "反ᴬᴺ底ᶠᴼo",
            "antikorpo": "反ᴬᴺ体o", "antipatio": "反ᴬᴺ情o", "antistrofo": "反ᴬᴺ节ˢᵀo",
            "lagrio": "甲ᴸo", "@lagri@o": "甲ᴸo", "@bi@": "生ᴮᴵ", "@bio@": "生ᴮᴼ",
            "@psik@": "心ᴾˢ", "@dialog@o": "话ᴰo", "dialogo": "通ᴰ话ᴸo",
            "makropo": "袋鼠o", "kanguruo": "袋鼠ᴷo", "valabio": "袋鼠ⱽo",
            "psikologia": "心ᴾˢo学ᴸᴳa", "zoologia": "兽ᶻo学ᴸᴳa",
            "zoologiisto": "兽ᶻo学ᴸᴳ家o", "ekologiisto": "境ᴱ学ᴸᴳ家o",
            "biogeografio": "生ᴮᴼ地ᴳ志ᴳo", "mikrobiologio": "微生ᴮᴼ学ᴸᴳo",
            "infanpsikologio": "童心ᴾˢo学ᴸᴳo", "tifonojn": "风ᵀᶠojn",
            "%antifonojn%": "antifonojn", "%antifono%": "antifono",
            "%@geografi@o%": "@geografi@o",
        }
        plain = {"psikologi": "心ᴾˢo学ᴸᴳ", "zoologi": "兽ᶻo学ᴸᴳ"}
        for root, label in (
                ("antifon", "反ᴬᴺ声ᶠᴼ"),
                ("leptinotars", "甲ᴸᴾ"),
                ("dendrolag", "袋鼠ᴰ"),
                ("biologi", "生ᴮᴼ学ᴸᴳ"),
                ("geografi", "地ᴳ志ᴳ"),
                ("psikologi", "心ᴾˢ学ᴸᴳ"),
                ("zoologi", "兽ᶻ学ᴸᴳ"),
                ("ekologi", "境ᴱ学ᴸᴳ")):
            for ending in ("o", "oj", "on", "ojn"):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    for word in (stem + suffix, f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
                        value = label if word.startswith("@") else plain.get(root, label)
                        cases[word] = (value.replace("o", "O") if stem.isupper() else value) + suffix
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
