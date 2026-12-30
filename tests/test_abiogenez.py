"""Marked abiogenez shares the ordinary meaning. Explicit abi remains a fir."""
import gzip
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")


class AbiogenezTest(unittest.TestCase):
    def test_meanings(self):
        for lang, life, origin, fir in [
            ("JA", "生命", "発生", "モミ"),
            ("ZH", "生命", "发生", "冷杉"),
            ("KO", "생명", "발생", "전나무"),
        ]:
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            path = app / "esp_text_replacement_module.py"
            spec = importlib.util.spec_from_file_location("marked_abiogenez", path)
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            forms = ["abiogenezo", "@abiogenez@o", "@abiogenezo@", "@abiogenez@ojn",
                     "@abi@o", "@abio@@genez@o", "%abiogenezo%"]
            for edition in ("current", "legacy"):
                if edition == "legacy":
                    archive = ROOT / "assignment_editions" / "legacy" / lang / "ruby.json.gz"
                    entries = json.loads(gzip.decompress(archive.read_bytes()))
                else:
                    entries = json.loads((app / "app_data" / "置換リスト_ルビ.json").read_bytes())

                def section(part):
                    table, = [v for k, v in entries.items() if part in k]
                    return table

                output = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "\n".join(forms), [], section("localized_string"), [],
                    section("final_list"), section("for_2char"), "HTML格式_Ruby文字_大小调整",
                    reviewed_local_decompositions=True, assignment_edition=edition)
                rows = output.replace("<br>", "").splitlines()
                self.assertEqual(len(rows), len(forms))
                if edition == "current":
                    for row in rows[:4]:
                        self.assertTrue(row.startswith("a<ruby>"))
                        self.assertEqual(TAG.findall(row), [("bio", life), ("genez", origin)])
                else:
                    self.assertIn(fir, rows[1])
                for row in rows[4:6]:
                    self.assertIn(fir, row)
                self.assertEqual(rows[-1], "abiogenezo")
                del entries


if __name__ == "__main__":
    unittest.main()
