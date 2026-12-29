"""Archaeal plurals share the exact boundaries of the kanji rows."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>')


def selected(path, part):
    payload = json.loads(path.read_bytes())
    table, = (rows for key, rows in payload.items() if part in key)
    return {word: (RUBY.findall(text), marker) for word, text, marker in table
            if word.lower() in {" arkeoj ", "arkeoj", "arkeojn", "arke", "arkeo"}}


class ReviewedArkeGlossTests(unittest.TestCase):
    def test_ordinary_archaea_and_ark(self):
        for lang, archaea, ark in (
            ("JA", "古細菌", "箱船"), ("ZH", "古菌", "方舟"), ("KO", "고세균", "방주")
        ):
            directory = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            kanji = selected(directory / "置換リスト_漢字.json", "final_list")
            ordinary = selected(directory / "置換リスト_ルビ.json", "final_list")
            marked = selected(directory / "置換リスト_ルビ.json", "localized_string")
            for word in (" arkeoj ", " Arkeoj ", " ARKEOJ "):
                stem = word[1:5]
                self.assertEqual(kanji[word][0], [("菌ᴬ", stem)])
                self.assertEqual(ordinary[word][0], [(stem, archaea)])
                self.assertNotIn(word, marked)
            for word in ("arke", "arkeo", "arkeoj", "arkeojn"):
                self.assertEqual(ordinary[word][0], [("arke", ark)])
            self.assertEqual(marked["arke"][0], [("arke", ark)])


if __name__ == "__main__":
    unittest.main()
