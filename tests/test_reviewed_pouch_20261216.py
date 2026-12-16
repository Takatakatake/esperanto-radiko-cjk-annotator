"""Check approved marsupial names, cowpox and Paleozoic across all current apps."""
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
            "didelfo": "鼠ᴰo", "oposumo": "鼠ᴼᴾo", "baktria kamelo": "双驼a 驼o",
            "marsupio": "袋ᴹo", "vombato": "袋ⱽo", "sako": "袋o", "poŝo": "袋ᴾo",
            "valabio": "袋鼠ⱽo", "kanguruo": "袋鼠ᴷo", "makropo": "袋鼠o",
            "koalicio": "盟ᴷᴸo", "@koalici@o": "盟ᴷᴸo", "paleolitiko": "古ᴾ石ᴸᵀ纪o",
            "@paleo@": "古ᴾ", "@paleo@@zoik@o": "古ᴾ兽ᶻ学ᴵo", "@ko@alo": "koalo",
            "falangeredoj": "袋ᶠ科ᴱoj", "@falanger@@ed@o": "袋ᶠ科ᴱo",
            "%koalo%": "koalo", "%@kironekt@o%": "@kironekt@o", "%kaŭpokso%": "kaŭpokso",
        }
        for root, label in (
                ("marsupial", "袋ᴹᴸ"), ("koal", "袋ᴷᴸ"), ("falanger", "袋ᶠ"),
                ("kironekt", "袋ᴷ"), ("ĥironekt", "袋ᴴ̂"), ("hxironekt", "袋ᴴ̂"),
                ("kaŭpoks", "牛痘"), ("kauxpoks", "牛痘"), ("paleozoik", "古ᴾ生")):
            for ending in ("o", "oj", "on", "ojn", "a", "an", "aj", "ajn", "e", "en"):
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
