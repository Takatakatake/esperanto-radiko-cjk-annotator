"""Guard the overlapping spellings of the electrode and the freshwater mussel."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = "全域替换用のリスト(列表)型配列(replacements_final_list)"
LOCAL = "局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"


class ElectrodeBoundaryTest(unittest.TestCase):
    def test_longer_anodont_precedes_anod_and_anod_precedes_nod_inflections(self):
        for lang in ("JA", "ZH", "KO"):
            path = ROOT / f"Esperanto-Kanji-Ruby-{lang}/app_data/置換リスト_漢字.json"
            rules = json.loads(path.read_bytes())
            for key, rows in ((GLOBAL, rules[GLOBAL]), (LOCAL, rules[LOCAL])):
                positions = {row[0]: i for i, row in enumerate(rows)}
                for ending in ("anod", "Anod", "ANOD"):
                    row = rows[positions[ending]]
                    self.assertIn("<ruby>阳ᴬ<rt", row[1])
                    self.assertLess(positions["Anodont"], positions[ending], (lang, key))
                    shorter = "nodoj" if key == GLOBAL else "nod"
                    self.assertLess(positions[ending], positions[shorter], (lang, key))
                self.assertIn("无ᴬ" if key == GLOBAL else "蚌ᴬ", rows[positions["anodont"]][1])


if __name__ == "__main__":
    unittest.main()

