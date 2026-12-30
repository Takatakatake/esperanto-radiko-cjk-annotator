"""Check current medical and plant identifiers and narrowly marked glosses."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_om8_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_om8_runtime", app / "esp_text_replacement_module.py")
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



class ComponentTests(unittest.TestCase):
    def test_current_identifiers(self):
        self.assertEqual(APPROVED, {
            "sarkom": "肉瘤ᴼᴹ", "ksantom": "黄瘤ᴼᴹ", "hesperid": "草ᴴᴾ",
            "hidrastid": "草ᴴᴰ", "hidrokarit": "草ᴴᴵ", "hormin": "草ᴴᴼ", "cinar": "菊ᶜᴵ", "saponari": "皂草",
        })
        expected = {
            "@Mi amas vin.@": "我 堆 酒.", "@hipurid@o": "马ᴴ尾o",
            "miosarkomo": "肌o肉瘤ᴼᴹo", "@lipom@o": "脂ᴸᴵ瘤ᴼᴹo",
            "sapherbo": "皂草o", "@sap@@herb@o": "皂草o", "sapozido": "皂糖ᴼ子o",
            # Subsequent review reuses the marker released by saponari.
            "stratioto": "草ˢᴼo", "strelicio": "草ˢᵀᴿo",
            "cinerario": "菊ᶜᴺo", "centaŭreo": "菊ᶜo", "cirsio": "菊ᶜᴿo",
            "@sark@@om@o": "耘omo", "@abiogenez@o": "无ᴬ生ᴮᴼ源ᴳo", "%cinarajn%": "cinarajn",
        }
        for stem, label in APPROVED.items():
            for end in ("o", "oj", "on", "ojn", "a", "aj", "an", "ajn"):
                expected[stem + end] = expected["@" + stem + "@" + end] = label + end
            expected["@" + stem + "o@"] = label + "o"
            expected["%" + stem + "o%"] = stem + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))

    def test_marked_glosses(self):
        for lang, life, origin, plant in (
            ("JA", "生命", "発生", "チョウセンアザミ"),
            ("ZH", "生命", "发生", "菜蓟属"),
            ("KO", "생명", "발생", "아티초크속"),
        ):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            words = ["abiogenezo", "@abiogenez@o", "@abiogenezo@", "@a@@bio@@genez@o",
                     "cinarajn", "%abiogenezo%", "sapherbo", "@sap@@herb@o",
                     "saponario", "@saponari@o", "@saponario@"]
            result = convert(app, load_runtime(app), words, GLOSS)
            for word in words[:4]:
                self.assertEqual(TAG.findall(result[word].replace("<br>", "")),
                                 [("bio", life), ("genez", origin)])
                self.assertTrue(result[word].startswith("a<ruby>"))
            self.assertEqual(TAG.findall(result["cinarajn"].replace("<br>", "")),
                             [("cinar", plant)])
            self.assertEqual(result["%abiogenezo%"].replace("<br>", ""), "abiogenezo")
            # A shared spelling must keep the original one-root and two-root glosses.
            for sample, parts in (("sapherbo", ["sap", "herb"]), ("saponario", ["saponari"])):
                self.assertEqual([r for r, note in TAG.findall(result[sample].replace("<br>", ""))],
                                 parts)
            self.assertEqual(result["sapherbo"], result["@sap@@herb@o"])
            for marked in ("@saponari@o", "@saponario@"):
                self.assertEqual(result["saponario"].removesuffix("<br>"),
                                 result[marked].removesuffix("<br>"))


if __name__ == "__main__":
    unittest.main()
