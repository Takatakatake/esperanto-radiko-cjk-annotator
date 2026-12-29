"""Regression checks for explicitly split measurements and the 75 exclusions."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads(Path(__file__).with_name("meter_boundaries_20261216.json").read_bytes())
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


def load(app):
    spec = importlib.util.spec_from_file_location(
        "test_measurements", app / "esp_text_replacement_module.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BoundaryTests(unittest.TestCase):
    def test_exact_scope(self):
        self.assertEqual(len(CASES), 204)
        self.assertEqual(sum(before != now for before, now in CASES.values()), 129)
        for before, now in CASES.values():
            if before != now:
                self.assertIn("米", before)
                self.assertIn("计ᴹ", now)
        examples = {key: now for key, (_, now) in CASES.items()}
        # Keep the 2026-12-16 exclusions intact. Only the preceding trigon
        # changed on 2026-12-29. The connecting o and metri stay unchanged.
        for ending in ("o", "a"):
            key = "@trigon@o@metri@" + ending
            self.assertEqual(examples[key], "三角ᵀᴿo计ᴹᵀ" + ending)
            examples[key] = "三角o计ᴹᵀ" + ending
        examples.update({
            "omometro": "omo计ᴹo", "omo@metr@o": "omo米o", "@metr@o": "米o",
            "@metri@o": "计ᴹᵀo", "@barometr@o": "压ᴮ计ᴹo", "barometro": "压ᴮo计ᴹo",
            "@Bar@o@metr@ojn": "压ᴮo计ᴹojn", "@BAR@O@METR@O": "压ᴮO计ᴹO",
            "@bar@o@metr@ajn": "压ᴮo计ᴹajn", "@bar@o@metr@e": "压ᴮo计ᴹe",
            "%@bar@o@metr@o%": "@bar@o@metr@o", "@term@o@metr@o": "热ᵀo计ᴹo",
            "@metr@o@logi@o": "计ᴹo学ᴸᴳo", "@kilo@@metr@o": "千ᴷ米o",
            "@kilo@@gram@@metr@o": "千ᴷ图ᴳᴹ米o", "@kilo@@metr@ilo": "千ᴷ计ᴹ具o",
        })
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                rt = load(app)
                data = json.loads((app / "app_data/置換リスト_漢字.json").read_bytes())

                def section(name):
                    rows, = (v for k, v in data.items() if name in k)
                    for row in rows:
                        row[1] = RUBY.sub(r"\1", row[1])
                    return rows

                local = section("localized_string")
                ordinary = section("final_list")
                pairs = section("for_2char")
                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "\n".join(examples), [], local, [], ordinary, pairs, PURE,
                    reviewed_local_decompositions=True, assignment_edition="current")
                for key, output in zip(examples, result.strip().splitlines(), strict=True):
                    self.assertEqual(output.strip(), examples[key], (lang, key))
                del data, local, ordinary, pairs
                gc.collect()

    def test_overrides_and_boundaries(self):
        for lang in ("JA", "ZH", "KO"):
            rt = load(ROOT / ("Esperanto-Kanji-Ruby-" + lang))
            rules = [["barometr", "custom", "$9000000$"], ["barometr", "default", "$1$"]]
            src = "@bar@o@metr@o"
            marks = rt._at_enclosed_matches(src)
            self.assertEqual(rt._measurement_spans(src, marks, rules)[1], {0: "custom"})
            # Never consume missing/suppressed email or protected boundaries.
            self.assertFalse(rt._measurement_spans(src, marks[1:], rules)[1])
            self.assertFalse(rt._measurement_spans(src, marks, [])[1])
            for text in ("x" + src, src + "x", "@baro@@metr@o", "@bar@o@metri@o",
                         "@metr@o", "omo@metr@o", "someone@metr.example"):
                marks = rt._at_enclosed_matches(text)
                self.assertFalse(rt._measurement_spans(text, marks, rules)[1])


if __name__ == "__main__":
    unittest.main()
