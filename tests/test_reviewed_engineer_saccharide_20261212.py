"""Guard independent marked roots, ordinary analyses and fixed legacy data."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
ENGINEER = {"current": "技师", "legacy": "技ᴵ"}
SUGAR = {"current": "蔗子", "legacy": "糖ˢᴰ"}
COUNTS = {"mono": "单", "di": "二ᴰᴵ", "tri": "三", "poli": "多ᴾ"}
GLOSSES = {"sakar": "サトウキビ属。複合語では糖", "sakarid": "糖類（単糖・二糖・多糖など）"}


def pairs(html):
    return [(base.replace("<br>", ""), note.replace("<br>", "")) for base, note in RUBY.findall(html)]


class EngineerAndSaccharideTests(unittest.TestCase):
    def test_marked_and_compound_boundaries(self):
        for lang in ("JA", "ZH", "KO"):
            current = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            legacy = ROOT / "assignment_editions/legacy" / lang
            for edition, csv_path, source in [
                ("current", current / "世界语词根-汉字对应列表_参照2新割当_7791.csv", current / "置換リスト_漢字.json"),
                ("legacy", legacy / "kanji.csv", legacy / "kanji.json.gz"),
            ]:
                with self.subTest(lang=lang, edition=edition):
                    marked = {"inĝenier": ENGINEER[edition], "sakarid": SUGAR[edition],
                              "mirakl": "奇ᴹ", "sakar": "蔗", "id": "子", "teknik": "技", "majstr": "师"}
                    with csv_path.open(encoding="utf-8-sig", newline="") as f:
                        table = dict(csv.reader(f))
                    self.assertEqual({r: table[r] for r in marked}, marked)
                    if edition == "current":
                        for prefix, glyph in COUNTS.items():
                            self.assertEqual(table[prefix + "sakarid"], glyph + "蔗子")
                    opener = open if edition == "current" else gzip.open
                    with opener(source, "rt", encoding="utf-8") as f:
                        payload = json.load(f)
                    ordinary = {"inĝenier": [(ENGINEER[edition], "inĝenier")],
                                "ĉefinĝenier": [("首", "ĉef"), (ENGINEER[edition], "inĝenier")],
                                "sakarid": [("蔗", "sakar"), ("子", "id")]}
                    for prefix, glyph in COUNTS.items():
                        ordinary[prefix + "sakarid"] = [(glyph, prefix)] + ordinary["sakarid"]
                    for group, expected in (("final_list", ordinary),
                                            ("localized_string", {r: [(g, r)] for r, g in marked.items()})):
                        rows, = (rows for key, rows in payload.items() if group in key)
                        seen = set()
                        for key, text, *_ in rows:
                            if key in expected:
                                self.assertEqual(pairs(text), expected[key], key)
                                seen.add(key)
                        self.assertEqual(seen, set(expected))
                    del payload

    def test_exact_glosses_allow_partial_dictionaries(self):
        import importlib.util
        path = ROOT / "Esperanto-Kanji-Ruby-JA" / "esp_text_replacement_module.py"
        spec = importlib.util.spec_from_file_location("ja_sugar_probe", path)
        rt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rt)
        marked = ["sakaroz", "Sakaroz", "SAKAROZ", "sakarid", "monosakarid",
                  "disakarid", "trisakarid", "polisakarid", "sakar", "id", "xsakaroz"]
        self.assertEqual(rt._current_sugar_renderings(marked, []), {})
        sugar = ["sakarid", "<ruby>sakarid<rt>糖類</rt></ruby>", "$1$"]
        sucrose = [" sakarozo ", " <ruby>sakaroz<rt>ショ糖</rt></ruby>o ", " $2$ "]
        self.assertEqual(rt._current_sugar_renderings(marked, [sugar]), {"sakarid": sugar[1]})
        expected = {stem: f"<ruby>{stem}<rt>ショ糖</rt></ruby>" for stem in marked[:3]}
        self.assertEqual(rt._current_sugar_renderings(marked, [sucrose]), expected)
        self.assertEqual(rt._current_sugar_renderings(marked, [["sakarozo", "CUSTOM", "$3$"]]), {})
        for stem in marked[3:8]:
            self.assertEqual(rt._current_sugar_renderings(marked, [[stem, "CUSTOM", "$3$"]]),
                             {stem: "CUSTOM"})

    def test_japanese_glosses(self):
        app = ROOT / "Esperanto-Kanji-Ruby-JA" / "app_data"
        legacy = ROOT / "assignment_editions/legacy/JA"
        with (app / "エスペラント語根-日本語訳ルビ対応リスト.csv").open(encoding="utf-8-sig", newline="") as f:
            table = dict(row for row in csv.reader(f) if row and row[0] in GLOSSES)
        self.assertEqual({k: table[k] for k in GLOSSES}, GLOSSES)
        current = json.loads((app / "word_anno.json").read_bytes())
        previous = json.loads(gzip.decompress((legacy / "word_anno.json.gz").read_bytes()))
        for k, old in (("sakar", "糖"), ("sakarid", "糖類")):
            self.assertEqual(current[k], [[k, GLOSSES[k]]])
            self.assertEqual(previous[k], [[k, old]])
        for key in ["sakarin", "@typed:sakarozo:0", *[p + "/sakarid" for p in COUNTS]]:
            self.assertEqual(current[key], previous[key], key)
        self.assertEqual(current["sakarin"], [["sakarin", "サッカリン"]])
        self.assertEqual(current["@typed:sakarozo:0"], [["sakaroz", "ショ糖"]])


if __name__ == "__main__":
    unittest.main()
