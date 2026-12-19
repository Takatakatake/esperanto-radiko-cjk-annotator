"""Check the six reviewed root displays and linked anticiklon in ordinary and explicitly delimited conversion tables."""
import gc
import gzip
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
GLOBAL = "全域替换用のリスト(列表)型配列(replacements_final_list)"
LOCAL = "局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
DISPLAYS = {
    'kriptomeri': ('木ᴷᴿᴵ', '杉ᴷ'),
    'kubeb': ('木ᴷᴱ', '椒ᴷ'),
    'bagatel': ('琐', '小事'),
    'ciklon': ('旋ᶜ', '气旋'),
    'kairin': ('鸟ᴷᴺ', '鸭ᴷᴬ'),
    'haliaet': ('鸟ᴴᴸ', '海雕'),
    'anticiklon': ('抗旋', '反ᴬᴺ气旋'),
}


class SixAndAnticiklonTests(unittest.TestCase):
    def test_displays_and_root_readings_in_both_editions(self):
        for language in ("JA", "ZH", "KO"):
            for edition in ("current", "legacy"):
                with self.subTest(language=language, edition=edition):
                    if edition == "current":
                        path = ROOT / f"Esperanto-Kanji-Ruby-{language}/app_data/置換リスト_漢字.json"
                        with path.open(encoding="utf-8") as stream:
                            data = json.load(stream)
                        index = 1
                    else:
                        path = ROOT / "assignment_editions/legacy" / language / "kanji.json.gz"
                        with gzip.open(path, "rt", encoding="utf-8") as stream:
                            data = json.load(stream)
                        index = 0
                    for group in (GLOBAL, LOCAL):
                        expected = {root: [(values[index], root)] for root, values in DISPLAYS.items()}
                        if group == GLOBAL:
                            # The plain accusative of ciklo and the established
                            # anti/ciklon decomposition keep their priority.
                            expected["ciklon"] = [("环ᶜ", "cikl")]
                            expected["anticiklon"] = [("抗ᴬ" if edition == "legacy" else "反ᴬᴺ", "anti"), (DISPLAYS["ciklon"][index], "ciklon")]
                        readings = {}
                        for key, output, _ in data[group]:
                            if key in expected:
                                readings[key] = RUBY.findall(output.replace("<br>", ""))
                        self.assertEqual(readings, expected)
                    del data
                    gc.collect()


if __name__ == "__main__":
    unittest.main()
