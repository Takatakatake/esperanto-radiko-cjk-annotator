"""Check las + it/at, preserving the independent sit/sat and fixed edition."""
import importlib.util
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = "HTML格式_Ruby文字_大小调整"
CASES = {
    **{"lasit" + ending: "放受" + ending for ending in ("aj", "ajn", "on", "oj", "ojn")},
    **{"lasat" + ending: "放被" + ending for ending in ("an", "aj", "ajn", "en", "on", "oj", "ojn")},
}


class LasParticiples(unittest.TestCase):
    def test_reviewed_forms(self):
        for app in ROOT.glob("Esperanto-Kanji-Ruby-??"):
            spec = importlib.util.spec_from_file_location("las_engine", app / "esp_text_replacement_module.py")
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            data = ROOT / "Esperanto-Kanji-Ruby-JA" / "app_data"
            rules = json.loads((data / "置換リスト_漢字_純粋置換.json").read_bytes())
            def selected(name):
                source = next(v for k, v in rules.items() if k.endswith("(" + name + ")"))
                return [r for r in source if r[0].strip().lower() in
                        {"lasit", "lasat", "sitaj", "sitajn", "sataj", "satajn", "las", "at", "it"}]
            normal = selected("replacements_final_list")
            local = selected("replacements_list_for_localized_string")
            def convert(text, edition="current", reviewed=True, overlay=()):
                return rt.orchestrate_comprehensive_esperanto_text_replacement(
                    text, [], local, [], [*overlay, *normal], [], PURE,
                    reviewed_local_decompositions=reviewed, assignment_edition=edition)
            with self.subTest(language=app.name):
                for word, value in CASES.items():
                    for form in (word, word.title(), word.upper()):
                        expected = value[:2] + form[5:]
                        self.assertEqual(convert(form), expected)
                        self.assertEqual(convert("@" + form + "@"), expected)
                self.assertEqual(convert("lasitaj, lasataj!"), "放受aj, 放被aj!")
                self.assertEqual(convert("lasitaj", "legacy"), "la鸟ˢᴵaj")
                self.assertEqual(convert("lasitaj", reviewed=False), "la鸟ˢᴵaj")
                self.assertEqual(convert("%lasitaj%"), "lasitaj")
                self.assertEqual(convert("sitaj"), "鸟ˢᴵaj")
                self.assertEqual(convert("@las@@it@ajn"), "放受ajn")
                for text in ("lasitaj", "@lasitaj@"):
                    self.assertEqual(convert(text, overlay=[("lasitaj", "custom", "$9000042$")]), "custom")
                for text in ("forlasitaj", "lasitaj@example.com", "lasitaj-a"):
                    self.assertEqual(convert(text), convert(text, reviewed=False))
            del rules
