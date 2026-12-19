"""Check whole-root assignment and ordinary segmentation in each current dictionary."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


APPROVED = {
    "ceratoni": "角豆ᶜ",
    "mangifer": "芒果ᴹᶠ",
    "kreks": "秧鸡ᴷ",
    "porfiri": "秧鸡ᴾ",
    "focen": "海豚ᶠ",
    "ortografi": "直ᴼ志ᴳ",
    "parget": "拼",
}


class OrtografiSeven(unittest.TestCase):
    def test_current_stems(self):
        cases = {
            "karobo": "角豆o", "mango": "芒果o", "kreko": "鸭ᴷᴷo",
            "porfiro": "斑岩o", "delfeno": "海豚o", "ralo": "秧鸡o",
            "galinolo": "秧鸡ᴳo", "galinulo": "秧鸡ᴳᵁo", "fuliko": "秧鸡ᶠo",
            "kakografio": "劣ᴷo志ᴳo", "@kakografi@o": "劣ᴷ志ᴳo",
            "@orto@@grafi@o": "直ᴼ志ᴳo", "marporko": "海猪o",
            "mangarbo": "芒果树o", "mangujo": "芒果器o",
            "pargetero": "拼粒o", "pargeteroj": "拼粒oj", "pargeti": "拼i",
            "@parget@ero": "拼粒o", "@pargetero@": "拼粒o",
            "%Porfirio%": "Porfirio", "%ortografio%": "ortografio",
            "%kreksajn%": "kreksajn", "Kreksajn": "秧鸡ᴷajn", "FOCENAJN": "海豚ᶠAJN",
        }
        for stem, mark in APPROVED.items():
            cases["@" + stem + "@"] = mark
            for end in ("o", "oj", "on", "ojn", "a", "aj", "an", "ajn", "e", "en"):
                for form in (stem + end, "@" + stem + "@" + end, "@" + stem + end + "@"):
                    cases[form] = mark + end
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_forms", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                data = json.loads((app / "app_data/置換リスト_漢字.json").read_bytes())

                def section(name):
                    rows, = (v for k, v in data.items() if name in k)
                    for row in rows:
                        row[1] = RUBY.sub(r"\1", row[1])
                    return rows

                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "\n".join(cases), [], section("localized_string"), [], section("final_list"),
                    section("for_2char"), PURE, reviewed_local_decompositions=True,
                    assignment_edition="current")
                for word, actual in zip(cases, result.strip().splitlines(), strict=True):
                    self.assertEqual(actual.strip(), cases[word], (lang, word))
                del data
                gc.collect()


if __name__ == "__main__":
    unittest.main()
