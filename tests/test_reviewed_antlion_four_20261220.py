"""Check whole-root assignment and ordinary segmentation in each current dictionary."""
import gc
import gzip
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


APPROVED = {
    "goliat": "甲ᴳᴸ",
    "partenocis": "葡ᴾ",
    "mirmeleon": "蚁狮",
    "litops": "生石花",
}


class AntlionFour(unittest.TestCase):
    def test_goliat_preserves_name_and_includes_beetle(self):
        notes = {
            "JA": "ゴリアテ・甲虫",
            "ZH": "歌利亚·甲虫",
            "KO": "골리앗·딱정벌레",
        }
        names = {"JA": "ゴリアテ", "ZH": "歌利亚", "KO": "골리앗"}
        for lang, name in names.items():
            with self.subTest(language=lang):
                data = ROOT / ("Esperanto-Kanji-Ruby-" + lang) / "app_data"
                terms = json.loads((data / "word_anno.json").read_bytes())
                self.assertTrue(notes[lang].startswith(name))
                self.assertLessEqual(len(notes[lang]), 3 * len("goliat"))
                self.assertEqual(terms["goliat"], [["goliat", notes[lang]]])
                self.assertEqual(terms["goljat"], [["goljat", name]])
                if lang == "JA":
                    old = ROOT / "assignment_editions/legacy/JA/word_anno.json.gz"
                    previous = gzip.decompress(old.read_bytes())
                else:
                    old = data / ("frozen_" + lang.lower()) / "word_anno.json"
                    previous = old.read_bytes()
                self.assertEqual(json.loads(previous)["goliat"], [["goliat", name]])
                del terms

    def test_brief_readings(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            spec = importlib.util.spec_from_file_location(
                "test_brief", app / "esp_text_replacement_module.py")
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            for spelling, senses in rt._brief_ruby_notes().items():
                limit = 3 * sum(c.isalpha() for c in spelling)
                for long, brief in senses.items():
                    self.assertGreater(len(long), limit, (spelling, long))
                    self.assertTrue(0 < len(brief) <= limit, (spelling, brief))
                    fragment = f'<ruby>{spelling}<rt class="XXXS_S">{long}</rt></ruby>'
                    actual = rt._RUBY_PAIR.sub(rt._brief_ruby, fragment)
                    self.assertIn(">" + brief + "</rt>", actual.replace("<br>", ""))
                    self.assertEqual(rt._RUBY_PAIR.sub(rt._brief_ruby, actual), actual)
            other = '<ruby>it<rt class="L_L">another meaning</rt></ruby>'
            self.assertEqual(rt._RUBY_PAIR.sub(rt._brief_ruby, other), other)

    def test_current_stems(self):
        cases = {
            "bucero": "鸟ᴮᶜo", "bukorako": "鸟ᴮᴷo", "agapanto": "花ᴬᴳo",
            "kiraso": "甲o", "@geotrup@o": "甲ᴳo", "@vit@o": "葡o",
            "@ampelops@o": "葡ᴬo", "@labrusk@o": "葡ᴸo", "@uv@o": "葡ᵁo",
            "formiko": "蚁o", "leono": "狮o", "@formik@@leon@o": "蚁狮o",
            "%Goliato%": "Goliato", "%mirmeleono%": "mirmeleono",
            "%formikleono%": "formikleono", "%goliato%": "goliato",
        }
        for stem, mark in {**APPROVED, "formikleon": "蚁狮"}.items():
            cases["@" + stem + "@"] = mark
            for end in ("o", "oj", "on", "ojn", "a", "aj", "an", "ajn", "e", "en"):
                for form in (stem + end, "@" + stem + "@" + end, "@" + stem + end + "@"):
                    cases[form] = mark + end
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
