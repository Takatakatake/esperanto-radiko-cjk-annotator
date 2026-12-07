"""Check the two approved animal roots across both editions and all forward languages."""
import csv
import gzip
import io
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {"dromi": "蟹ᴰ", "triceratop": "三角龙", "krab": "蟹", "dromice": "鸟ᴰᴿ"}
LEGACY = {**CURRENT, "dromi": "虾ᴰᴿ", "triceratop": "龙ᵀ"}


class DromiTriceratopTests(unittest.TestCase):
    def test_ordinary_and_explicit_roots(self):
        for lang in ("JA", "ZH", "KO"):
            current = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            legacy = ROOT / "assignment_editions" / "legacy" / lang
            for expected, source, csv_path in (
                (CURRENT, current / "置換リスト_漢字.json", current / "世界语词根-汉字对应列表_参照2新割当_7791.csv"),
                (LEGACY, legacy / "kanji.json.gz", legacy / "kanji.csv"),
            ):
                with self.subTest(language=lang, source=source.name):
                    mapping = dict(csv.reader(io.StringIO(csv_path.read_text("utf-8-sig"))))
                    self.assertEqual({root: mapping[root] for root in expected}, expected)
                    raw = source.read_bytes()
                    tables = json.loads(gzip.decompress(raw) if source.suffix == ".gz" else raw)
                    for group, rows in tables.items():
                        if "2char" in group:
                            continue
                        found = set()
                        for key, text, *_ in rows:
                            if key.lower() not in expected:
                                continue
                            pairs = [(base, label.replace("<br>", "")) for base, label in RUBY.findall(text)]
                            self.assertEqual(pairs, [(expected[key.lower()], key)], (group, key))
                            found.add(key)
                        for root in expected:
                            self.assertTrue({root, root.upper(), root.title()} <= found, (group, root))


if __name__ == "__main__":
    unittest.main()
