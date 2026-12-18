"""The seaplanes keep their connecting vowels and context-specific glosses."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
KANJI = "HTML格式_Ruby文字_大小调整_汉字替换"
GLOSS = "HTML格式_Ruby文字_大小调整"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
ROOTS = {"karduel": "雀ᴷᴰ", "serin": "雀ˢ", "elani": "鹰ᴱ",
         "aeroplan": "气翼", "hidroplan": "水ᴴ翼", "hidroaeroplan": "水ᴴ气翼"}
ORDINARY = {"aeroplan": "气o翼", "hidroplan": "水ᴴo翼", "hidroaeroplan": "水ᴴo气o翼"}


class AircraftAndFinches(unittest.TestCase):
    def test_current_forms(self):
        for lang, water, wing in (("JA", "水", "翼面"), ("ZH", "水", "翼面"), ("KO", "수", "날개면")):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            spec = importlib.util.spec_from_file_location("aircraft_" + lang, app / "esp_text_replacement_module.py")
            runtime = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(runtime)
            with self.subTest(lang=lang, mode="kanji"):
                cases = {
                    "akvoplaneo": "水o翼o", "ĉefplaneo": "首翼o", "plano": "划o", "planeo": "翼o",
                    "@plan@o": "划o", "@hidr@o@plan@o": "水ᴴo划o", "@aer@o@plane@o": "气o翼o",
                    "monoplano": "单翼o", "biplano": "二ᴮ翼o", "elani": "冲ᴱi",
                    "%hidroplano%": "hidroplano", "@kardel@o": "雀ᴷᴿo", "@kanari@o": "雀ᴷo",
                    "@milv@o": "鹰ᴹo",
                }
                for root, label in ROOTS.items():
                    for tail in ("o", "oj", "on", "ojn"):
                        for stem in (root, root.capitalize(), root.upper()):
                            suffix = tail.upper() if stem.isupper() else tail
                            plain = ORDINARY.get(root, label)
                            cases[stem + suffix] = (plain.replace("o", "O") if stem.isupper() else plain) + suffix
                            cases[f"@{stem}@{suffix}"] = label + suffix
                            cases[f"@{stem}{suffix}@"] = label + suffix
                converted = self.convert(app, runtime, KANJI, cases)
                for word, value in converted.items():
                    self.assertEqual(RUBY.sub(r"\1", value), cases[word], (lang, word))
                for root in ROOTS:
                    self.assertEqual(len(RUBY.findall(converted[root + "o"])), ORDINARY.get(root, "").count("o") + 1)
                    self.assertEqual(len(RUBY.findall(converted[f"@{root}@o"])), 1)
            with self.subTest(lang=lang, mode="gloss"):
                forms = [word for word in cases if "hidro" in word.lower() and "%" not in word]
                converted = self.convert(app, runtime, GLOSS, forms)
                for word, value in converted.items():
                    labels = [gloss.replace("<br>", "") for base, gloss in RUBY.findall(value)]
                    self.assertEqual((labels[0], labels[-1]), (water, wing), (lang, word, value))
                for root in ("hidroplan", "hidroaeroplan"):
                    for suffix in ("o", "oj", "on", "ojn"):
                        self.assertEqual(converted[root + suffix], converted[f"@{root}@{suffix}"])
                        self.assertEqual(converted[root + suffix], converted[f"@{root}{suffix}@"])

    @staticmethod
    def convert(app, runtime, mode, forms):
        name = "置換リスト_漢字.json" if mode == KANJI else "置換リスト_ルビ.json"
        data = json.loads((app / "app_data" / name).read_bytes())

        def section(part):
            rows, = (rows for key, rows in data.items() if part in key)
            return rows

        body = runtime.orchestrate_comprehensive_esperanto_text_replacement(
            "\n".join(forms), [], section("localized_string"), [], section("final_list"),
            section("for_2char"), mode, reviewed_local_decompositions=True, assignment_edition="current")
        del data
        gc.collect()
        return dict(zip(forms, [line.removesuffix("<br>").strip() for line in body.strip().splitlines()], strict=True))


if __name__ == "__main__":
    unittest.main()
