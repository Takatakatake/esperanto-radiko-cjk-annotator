"""Both forward editions must preserve root boundaries and reserve legacy boac."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {
    "mazam": "鹿ᴹ", "gvemul": "鹿ᴳ", "blastocer": "鹿ᴮᴸ",
    "barbaden": "蔓ᴮ", "dikotom": "二ᴰᴷ切ᵀᴼ", "boac": "驯鹿ᴮ",
}
LEGACY = {
    "mazam": "兽ᴹᶻ", "gvemul": "兽ᴳᴹ", "blastocer": "兽ᴮˢ",
    "barbaden": "西番莲", "dikotom": "叉ᴰ", "boac": "鹿ᴮ",
}


class DeerVineTests(unittest.TestCase):
    def check_tables(self, displays, manual, source):
        with manual.open(encoding="utf-8-sig", newline="") as stream:
            by_root = dict(csv.reader(stream))
        self.assertEqual({r: by_root[r] for r in displays}, displays)

        opener = gzip.open if source.suffix == ".gz" else open
        with opener(source, "rt", encoding="utf-8") as stream:
            tables = json.load(stream)
        single = {r: [(display, r)] for r, display in displays.items()}
        ordinary = {
            **single,
            "barbadenber": single["barbaden"] + [("浆果", "ber")],
            "dikotomec": single["dikotom"] + [("性", "ec")],
        }
        for group, expected in (("replacements_final_list", ordinary),
                                ("replacements_list_for_localized_string", single)):
            rows, = (data for name, data in tables.items() if group in name)
            seen = set()
            for key, output, *_ in rows:
                if key in expected:
                    pairs = [(k, r.replace("<br>", "")) for k, r in RUBY.findall(output)]
                    self.assertEqual(pairs, expected[key], key)
                    seen.add(key)
            self.assertEqual(seen, set(expected))

    def test_current_and_legacy_three_languages(self):
        for language in ("JA", "ZH", "KO"):
            data = ROOT / f"Esperanto-Kanji-Ruby-{language}" / "app_data"
            legacy = ROOT / "assignment_editions" / "legacy" / language
            with self.subTest(language=language, edition="current"):
                self.check_tables(CURRENT,
                                  data / "世界语词根-汉字对应列表_参照2新割当_7791.csv",
                                  data / "置換リスト_漢字.json")
            with self.subTest(language=language, edition="legacy"):
                self.check_tables(LEGACY, legacy / "kanji.csv", legacy / "kanji.json.gz")


if __name__ == "__main__":
    unittest.main()
