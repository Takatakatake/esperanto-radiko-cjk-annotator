"""Two contextual ant(i) readings and ordinary compounds of ikon."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ReviewedReadings(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "@anthelion@": "反ᴬ日ᴴᴱon", "@antistrofon@": "反ᴬᴺ节ˢᵀon",
            "@ikonarton@": "像ᴵ艺on", "@IKONAJXO@": "像ᴵ物O", "ikon@art@o": "像ᴵ艺o",
            "ikon@aĵ@o": "像ᴵ物o", "@ikon@arten": "像ᴵ艺en",
            "@antheli@": "反ᴬ日ᴴᴱ", "@anthelio@": "反ᴬ日ᴴᴱo", "@antistrof@": "反ᴬᴺ节ˢᵀ",
            "@ant@": "在", "@anti@": "反ᴬᴺ", "@heli@o": "气ᴴo", "@strof@o": "节ˢᵀo",
            "@ant@@heli@o": "在气ᴴo", "@anti@@strof@o": "反ᴬᴺ节ˢᵀo",
            "antonimo": "反ᴬ名ᴼo", "antifrazio": "反ᴬᴺ句io", "antikorpo": "反ᴬᴺ体o",
            "antigeno": "反ᴬᴺ原ᴳo", "aĉetanto": "买在o", "kantantoj": "唱在oj",
            "@ik@on": "学ᴵon", "ikon": "学ᴵon", "@ik@onarto": "学ᴵon艺o",
            "@ik@onaĵo": "学ᴵon物o", "leksikono": "词典o", "cikonio": "鸟ᶜo",
            "@ikon@o": "像ᴵo", "ikona": "像ᴵa", "ikono": "像ᴵo",
            "%ikonarto%": "ikonarto", "%ikonaĵo%": "ikonaĵo", "%@antheli@o%": "@antheli@o",
        }
        for root, label in (
                ("antheli", "反ᴬ日ᴴᴱ"), ("@antheli@", "反ᴬ日ᴴᴱ"),
                ("antistrof", "反ᴬᴺ节ˢᵀ"), ("@antistrof@", "反ᴬᴺ节ˢᵀ"),
                ("ikonart", "像ᴵ艺"), ("ikonaĵ", "像ᴵ物"), ("ikonajx", "像ᴵ物"),
                ("@ikon@@art@", "像ᴵ艺"), ("@ikon@@aĵ@", "像ᴵ物"),
                ("@ikon@art", "像ᴵ艺"), ("@ikon@aĵ", "像ᴵ物")):
            for ending in ("o", "oj", "on", "ojn"):
                word = root + ending
                cases[word] = label + ending
                cases[word.upper()] = label + ending.upper()
                cases[word.replace(word.lstrip("@")[0], word.lstrip("@")[0].upper(), 1)] = label + ending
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
