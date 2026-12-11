import csv
import gzip
import io
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PRESERVED = {"glir": "睡鼠", "ostr": "蚌", "bapt": "洗ᴮ", "student": "学ˢ", "koloid": "胶ᴷᴸ"}
CURRENT = {**PRESERVED, "muskarden": "睡鼠ᴹ", "anodont": "蚌ᴬ"}
LEGACY = {**PRESERVED, "muskarden": "鼠ᴹᴿ", "anodont": "贝ᴬ"}


class DormouseAndMusselTests(unittest.TestCase):
    def test_ordinary_and_explicit_roots(self):
        for language in ("JA", "ZH", "KO"):
            data = ROOT / f"Esperanto-Kanji-Ruby-{language}" / "app_data"
            legacy = ROOT / "assignment_editions" / "legacy" / language
            for expected, source, manual in (
                (CURRENT, data / "置換リスト_漢字.json", data / "世界语词根-汉字对应列表_参照2新割当_7791.csv"),
                (LEGACY, legacy / "kanji.json.gz", legacy / "kanji.csv"),
            ):
                with self.subTest(source=source):
                    rules = dict(csv.reader(io.StringIO(manual.read_text("utf-8-sig"))))
                    self.assertEqual({key: rules[key] for key in expected}, expected)
                    opener = gzip.open if source.suffix == ".gz" else open
                    with opener(source, "rt", encoding="utf8") as stream:
                        tables = json.load(stream)
                    for group, rows in tables.items():
                        if "2char" in group:
                            continue
                        localized = "localized_string" in group
                        seen = set()
                        for key, output, *_ in rows:
                            if key not in expected:
                                continue
                            seen.add(key)
                            pairs = [(k, r.replace("<br>", "")) for k, r in RUBY.findall(output)]
                            if key == "anodont" and not localized:
                                self.assertEqual(pairs, [("无ᴬ", "an")])
                                self.assertTrue(output.endswith("odont"), output)
                            else:
                                self.assertEqual(pairs, [(expected[key], key)])
                        self.assertEqual(seen, expected.keys())


if __name__ == "__main__":
    unittest.main()

