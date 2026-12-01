"""Check all approved mushroom root labels in ordinary and explicitly delimited conversion tables."""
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
    "truf": ("菌ᵀ", "茸ᵀ"),
    "agarik": ("菌ᴬᴳ", "茸"),
    "helvel": ("菌ᴴᴸ", "茸ᴴᴸ"),
    "hidn": ("菌ᴴ", "茸ᴴ"),
    "micen": ("菌ᴹᴺ", "茸ᴹᴺ"),
    "astre": ("菌ᴬ", "茸ᴬ"),
    "klatr": ("菌ᴷ", "茸ᴷ"),
    "peziz": ("菌ᴾ", "茸ᴾ"),
    "plute": ("菌ᴾᴸ", "茸ᴾᴸ"),
    "rusul": ("菌ᴿ", "茸ᴿ"),
    "foliot": ("菌ᶠᴸ", "茸ᶠᴸ"),
    "geastr": ("菌ᴳ", "茸ᴳ"),
    "inocib": ("菌ᴵ", "茸ᴵ"),
    "kolibi": ("菌ᴷᴮ", "茸ᴷᴮ"),
    "kopren": ("菌ᴷᴾ", "茸ᴷᴾ"),
    "lakari": ("菌ᴸ", "茸ᴸ"),
    "lepiot": ("菌ᴸᴾ", "茸ᴸᴾ"),
    "lepist": ("菌ᴸˢ", "茸ᴸˢ"),
    "meruli": ("菌ᴹᴸ", "茸ᴹᴸ"),
    "paksil": ("菌ᴾᴷ", "茸ᴾᴷ"),
    "tremel": ("菌ᵀᴹ", "茸ᵀᴹ"),
    "boviste": ("菌ᴮⱽ", "茸ᴮⱽ"),
    "entolom": ("菌ᴱᴺ", "茸ᴱᴺ"),
    "hifolom": ("菌ᴴᶠ", "茸ᴴᶠ"),
    "klavari": ("菌ᴷⱽ", "茸ᴷⱽ"),
    "kortici": ("菌ᴷᴿ", "茸ᴷᴿ"),
    "laktari": ("菌ᴸᴿ", "茸ᴸᴿ"),
    "marasmi": ("菌ᴹˢ", "茸ᴹˢ"),
    "pleŭrot": ("菌ᴾᵁ̆", "茸ᴾᵁ̆"),
    "polipor": ("菌ᴾᴾ", "茸ᴾᴾ"),
    "armilari": ("菌ᴬᴿ", "茸ᴬᴿ"),
    "fistulin": ("菌ᶠᵀ", "茸ᶠᵀ"),
    "giromitr": ("菌ᴳᴿ", "茸ᴳᴿ"),
    "higrocib": ("菌ᴴᴳ", "茸ᴴᴳ"),
    "higrofor": ("菌ᴴᴿ", "茸ᴴᴿ"),
    "klitocib": ("菌ᴷᴸ", "茸ᴷᴸ"),
    "kraterel": ("菌ᴷᵀ", "茸ᴷᵀ"),
    "likoperd": ("菌ᴸᴷ", "茸ᴸᴷ"),
    "strofari": ("菌ˢᵀ", "茸ˢᵀ"),
    "trikolom": ("菌ᵀᴷ", "茸ᵀᴷ"),
    "ĉampinjon": ("菌ᶜ̂", "茸ᶜ̂"),
    "kortinari": ("菌ᴷᴼ", "茸ᴷᴼ"),
    "volvariel": ("菌ⱽᴸ", "茸ⱽᴸ"),
    "ŝitak": ("菌ˢ̂", "茸ˢ̂"),
    "morkel": ("菌ᴹᴷ", "茸ᴹᴷ"),
    "macutak": ("菌ᴹᵀ", "松茸"),
    "bolet": ("菇", "茸ᴮ"),
    "kantarel": ("鸡油菌", "茸ᴷᴺ"),
    "amanit": ("鹅膏", "茸ᴬᴹ"),
    "fung": ("菌", "菌"),
    "serpul": ("菌ˢ", "菌ˢ"),
    "aŭrikulari": ("菌ᴬᵁ̆", "木耳"),
    "hif": ("菌丝", "菌丝"),
    "miceli": ("菌ᴹᴱ", "菌丝体"),
}


class MushroomRootDisplayTests(unittest.TestCase):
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
                            # These bare forms have existing compound analyses. Marking the
                            # whole root or supplying the noun ending selects the mushroom.
                            expected["foliot"] = [("叶", "foli"), ("待", "ot")]
                            expected["bolet"] = [("沸", "bol"), ("小", "et")]
                        readings = {}
                        for key, output, _ in data[group]:
                            if key in expected:
                                readings[key] = RUBY.findall(output.replace("<br>", ""))
                        self.assertEqual(readings, expected)
                    del data
                    gc.collect()


if __name__ == "__main__":
    unittest.main()
