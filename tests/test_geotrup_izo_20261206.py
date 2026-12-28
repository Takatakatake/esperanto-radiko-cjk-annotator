"""Check ordinary, marked and annotated readings against the accepted assignments."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
EXPECTED_GLOSSES = {
    "izo": ("等", "【接頭】等しい・同じ。化学では異性体を示す"),
    "meta": ("後・超", "【接頭】対象を包括する・その範囲を越える。化学ではメタ位などを示す"),
    "leŭcin": ("ロイシン", "【化】ロイシン（必須アミノ酸）"),
}


def annotated_parts(text):
    return [(base.replace("<br>", ""), note.replace("<br>", "")) for base, note in RUBY.findall(text)]


class GeotrupAndIso(unittest.TestCase):
    def test_ordinary_and_explicit_readings(self):
        ordinary = {
            "geotrup": [("甲ᴳ", "geotrup")],
            "geotruped": [("甲ᴳ", "geotrup"), ("科ᴱ", "ed")],
            "izopropil": [("等ᴵ", "izo"), ("丙ᴾᴿ", "prop"), ("基ᴵ", "il")],
            "izoleŭcin": [("等ᴵ", "izo"), ("亮ᴸ", "leŭcin")],
            "metastabil": [("超ᴹ", "meta"), ("稳", "stabil")],
            "kalmar": [("鱼ᴷᴹ", "kalmar")],
        }
        ordinary["izopropilbenzen"] = ordinary["izopropil"]
        marked = {"geotrup":"甲ᴳ", "izopropil":"等丙", "izo":"等ᴵ", "fremd":"异",
                  "metastabil":"超ᴹ稳", "izoleŭcin":"等ᴵ亮ᴸ", "kalmar":"鱼ᴷᴹ"}
        for language in ("JA", "ZH", "KO"):
            data = ROOT / f"Esperanto-Kanji-Ruby-{language}" / "app_data"
            with (data / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig", newline="") as stream:
                roots = dict(csv.reader(stream))
            self.assertEqual({key: roots[key] for key in marked}, marked)
            for group, rows in json.loads((data / "置換リスト_漢字.json").read_bytes()).items():
                if "replacements_list_for_2char" in group:
                    continue
                expected = ordinary if "replacements_final_list" in group else {
                    key: [(value, key)] for key, value in marked.items()}
                seen = set()
                for key, html, *_ in rows:
                    if key.lower() not in expected:
                        continue
                    actual = [(base, root.lower()) for base, root in annotated_parts(html)]
                    self.assertEqual(actual, expected[key.lower()], (language, group, key))
                    seen.add(key)
                self.assertTrue(all({key, key.title(), key.upper()} <= seen for key in expected))

    def test_japanese_glosses_for_both_editions(self):
        current = ROOT / "Esperanto-Kanji-Ruby-JA" / "app_data"
        legacy = ROOT / "assignment_editions/legacy/JA"
        for edition, raw, words in [
            ("current", (current / "置換リスト_ルビ.json").read_bytes(), (current / "word_anno.json").read_bytes()),
            ("legacy", gzip.decompress((legacy / "ruby.json.gz").read_bytes()),
             gzip.decompress((legacy / "word_anno.json.gz").read_bytes())),
        ]:
            expected = {key: gloss[edition == "current"] for key, gloss in EXPECTED_GLOSSES.items()}
            heads = json.loads(words)
            for key, gloss in expected.items():
                self.assertEqual(heads[key], [[key, gloss]])
            self.assertEqual(heads["izo/leŭcin"], [["izo","等"],["leŭcin","ロイシン"]])
            self.assertEqual(heads["@typed:METa:0"], [["METa", "[略称]"]])
            for group, rows in json.loads(raw).items():
                if "replacements_list_for_2char" in group:
                    continue
                seen = set()
                for key, text, *_ in rows:
                    word = key.strip()
                    if word == "METa":
                        self.assertEqual(annotated_parts(text), [("METa", "[略称]")])
                        continue
                    root = "leŭcin" if re.fullmatch(r"leŭcinoj?n?", word, re.I) else word.lower()
                    if root in expected:
                        self.assertEqual([v for _, v in annotated_parts(text)], [expected[root]], (edition, key))
                        seen.add(root)
                self.assertEqual(seen, expected.keys())


if __name__ == "__main__":
    unittest.main()
