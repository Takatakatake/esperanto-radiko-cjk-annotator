"""Check marked nautical roots and context-sensitive ordinary readings."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"
GLOSS = "HTML格式_Ruby文字_大小调整"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "naut30_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def convert(app, rt, inputs, fmt):
    fname = "置換リスト_ルビ.json" if fmt == GLOSS else "置換リスト_漢字.json"
    payload = json.loads((app / "app_data" / fname).read_bytes())

    def section(name):
        rows, = (v for k, v in payload.items() if name in k)
        if fmt == PURE:
            for row in rows:
                row[1] = TAG.sub(r"\1", row[1])
        return rows

    output = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), fmt, reviewed_local_decompositions=True,
        assignment_edition="current")
    del payload
    gc.collect()
    return dict(zip(inputs, output.splitlines(), strict=True))



class KyotoReadingTests(unittest.TestCase):
    def test_nautical_and_ordinary_readings(self):
        exact = {
            "@naŭt@": "航ᴺᴬ", "@naŭt@o": "航ᴺᴬo", "naŭtiko": "航ᴺᴬ学ᴵo",
            "naŭto": "九to", "naŭtilo": "鹦螺o",
            "pandemio": "pandemio", "ekscepta": "ekscepta", "escepta": "除a",
            "informatika": "informatika", "informatikon": "informatikon",
            "magnata": "magnata", "poloo": "马球o", "polo": "马球",
            "dudekan": "二十an", "premi-ceremonio": "奖-式ᶜo", "premi": "压i",
        }
        gloss = {
            "JA": ["航海", "九度", "ホウ素", "ポップス", "地雷・機雷", "振込", "振り込む", "個室", "加圧セル"],
            "ZH": ["航海", "九度", "硼", "流行乐", "地雷·水雷", "转账", "转账", "单间", "加压腔"],
            "KO": ["항해", "9도", "붕소", "팝 음악", "지뢰·기뢰", "이체", "이체하다", "독방", "가압 셀"],
        }
        phrases = ["koninda polo kaj poloo", "Sporto estas polo.",
                   "vestaĵojn kiel jukata", "premi-ceremonio kaj premi"]
        cues = [
            ("@naŭt@", "naŭt"), ("naŭto", "naŭt"), ("la kvanto de boro", "bor"),
            ("K-popo", "pop"), ("kanono, tanko, mino, toksgaso", "min"),
            ("banka ĝiro", "ĝir"), ("ĝiri monon al konto", "ĝir"),
            ("por ĉiu fratulino restis aparta ĉelo", "ĉel"),
            ("ĉelo estas fermita ene de hidraŭlikaj premiloj", "ĉel"),
        ]
        for lang, meanings in gloss.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            rt = load_runtime(app)
            pure = convert(app, rt, list(exact) + phrases, PURE)
            for phrase, expected in exact.items():
                self.assertEqual(pure[phrase], expected, (lang, phrase))
            self.assertIn(" polo ", pure[phrases[0]])
            self.assertTrue(pure[phrases[0]].endswith("马球o"))
            self.assertTrue(pure[phrases[1]].endswith("马球."))
            self.assertTrue(pure[phrases[2]].endswith(" jukata"))
            self.assertTrue(pure[phrases[3]].endswith(" 压i"))
            mixed = ["@naŭt@ kaj naŭton", "K-popo kaj la ortodoksa popo"]
            output = convert(app, rt, [s for s, _ in cues] + mixed, GLOSS)

            def notes(phrase, stem):
                return [g.replace("<br>", "") for root, g in TAG.findall(output[phrase])
                        if root == stem]

            for (phrase, stem), expected in zip(cues, meanings):
                self.assertEqual(notes(phrase, stem), [expected], (lang, phrase))
            self.assertEqual(notes(mixed[0], "naŭt"), meanings[:2])
            pop = notes(mixed[1], "pop")
            self.assertEqual(pop[0], meanings[3])
            self.assertNotEqual(pop[1], meanings[3])


if __name__ == "__main__":
    unittest.main()
