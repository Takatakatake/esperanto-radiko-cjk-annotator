"""Reuse the bundled examination glosses only inside exact current markers."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = "HTML格式_Ruby文字_大小调整"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExplicitExamTests(unittest.TestCase):
    def test_two_nouns_and_existing_boundaries(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            rt = load(app / "esp_text_replacement_module.py", "exam_" + lang)
            data = json.loads((app / "app_data/置換リスト_ルビ.json").read_bytes())
            rows, = (v for k, v in data.items() if "final_list" in k)
            roots = ("endoskopi", "mikroskopi")
            selected = [row for row in rows if row[0].strip() in {word + "o" for word in roots}]
            del rows, data
            self.assertEqual(len(selected), 2)
            source = " ◆ ".join(f"@{word}@o" for word in roots)
            expected = " ◆ ".join(
                next(row[1].strip() for row in selected if row[0].strip() == word + "o")
                for word in roots)
            local = [[word, "custom", f"@{i+20000}@"] for i, word in enumerate(roots)]

            def render(text, enabled=True, edition="current"):
                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    text, [], local, [], selected, [], RUBY,
                    reviewed_local_decompositions=enabled, assignment_edition=edition)
                return result.replace("&nbsp;", " ").strip()

            self.assertEqual(render(source), expected)
            self.assertEqual(render(source, False), "customo ◆ customo")
            self.assertEqual(render(source, edition="legacy"), "customo ◆ customo")
            guards = "@endos@ @kopi@ @endos@@kopi@o @mikroskop@i @fotografi@o @telefoni@o %x @endoskopi@ y%"
            self.assertEqual(render(guards), render(guards, False))
            self.assertEqual(rt._current_exam_renderings(roots, []), {})
            self.assertEqual(rt._current_exam_renderings(roots, [["endoskopio", "custom", "X"]]), {})


if __name__ == "__main__":
    unittest.main()
