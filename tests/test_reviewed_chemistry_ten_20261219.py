"""Carbon prefixes, words with explicit stems and ordinary non-chemical uses."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ChemistryTen(unittest.TestCase):
    def test_current_stems(self):
        cases = {
            "ikneŭmono": "蜂ᴵo", "@ikneuxmon@o": "蜂ᴵo", "@ikneŭmono@": "蜂ᴵo",
            "angiomo": "脉ᴬᴺ瘤ᴼᴹo", "@angiom@o": "脉ᴬᴺ瘤ᴼᴹo", "@angiomo@": "脉ᴬᴺ瘤ᴼᴹo",
            "granulomo": "粒ᴳᴺ瘤ᴼᴹo", "@granulom@o": "粒ᴳᴺ瘤ᴼᴹo", "@granulomo@": "粒ᴳᴺ瘤ᴼᴹo",
            "@ikneŭmonon@": "蜂ᴵon", "@angiomon@": "脉ᴬᴺ瘤ᴼᴹon", "@granulomon@": "粒ᴳᴺ瘤ᴼᴹon",
            "limfangiomo": "淋ᴸ脉ᴬᴺ瘤ᴼᴹo", "granulomozo": "粒ᴳᴺ瘤ᴼᴹ症ᴼo",
            "@metan@o": "沼气o", "@metano@": "沼气o", "metilo": "甲ᴹᴱ基ᴵo",
            "@metil@o": "甲ᴹo", "@etil@o": "乙o", "@propil@o": "丙o",
            "@izopropil@o": "等丙o", "@met@ilo": "甲ᴹᴱ基ᴵo",
            "etilo": "乙ᴱᵀ基ᴵo", "propilo": "丙ᴾᴿ基ᴵo", "izopropilo": "等ᴵ丙ᴾᴿ基ᴵo",
            "metanolo": "甲ᴹᴱanolo", "etanolo": "乙ᴱᵀanolo", "2-propanolo": "2-丙ᴾᴿanolo",
            "1,2,3-propantriolo": "1,2,3-propan三olo", "tujono": "侧柏ono",
            "@tujol@o": "侧柏olo", "@tujolo@": "侧柏olo", "@tujolon@": "侧柏olon",
            "tujolo": "侧柏olo", "@tujan@o": "侧柏o", "tujano": "侧柏ano",
            "@tujon@o": "侧柏ᵀᴼo", "metileno": "亚甲o", "meteno": "亚甲ᴹᴺo",
            "@met@i": "置i", "@met@": "置", "@met@o": "置o", "metita": "置受a",
            "@et@a": "小a", "@heks@a": "六ᴴa", "@prop@": "丙ᴾᴿ", "%metano%": "metano",
        }
        for stem, mark in (("met", "甲ᴹᴱ"), ("et", "乙ᴱᵀ"), ("prop", "丙ᴾᴿ"), ("heks", "己ᴴ")):
            for end in ("o", "oj", "on", "ojn"):
                forms = [stem + "an" + end, "@" + stem + "@an" + end]
                if stem != "met":
                    forms += ["@" + stem + "an@" + end, "@" + stem + "an" + end + "@"]
                for form in forms:
                    cases[form] = mark + "an" + end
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
