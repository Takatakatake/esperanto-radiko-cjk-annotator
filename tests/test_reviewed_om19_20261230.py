"""Check the medical om family, inherited identifiers and separate explicit roots."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_om19_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_om19_runtime", app / "esp_text_replacement_module.py")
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
    def test_identifiers_and_current_readings(self):
        self.assertEqual(len(APPROVED), 19)
        self.assertEqual(sum(x.endswith("瘤ᴼᴹ") for x in APPROVED.values()), 13)
        expected = {
            "mioman": "肌瘤ᴼᴹan", "miomajn": "肌瘤ᴼᴹajn", "lipomajn": "脂ᴸᴵ瘤ᴼᴹajn",
            "fibromajn": "纤瘤ᴼᴹajn", "ostoman": "骨瘤ᴼᴹan", "%lipomajn%": "lipomajn",
            "ornitorinko": "鸟ᴼo嘴ᴿo", "sialogena": "唾ˢᴵo生ᴳa", "endosmozo": "内ᴱᴰ渗o",
            "citrato": "柑ᶜᴵ盐ᴬo", "provincialismo": "省ᴾ主义o", "eŭroparlamentano": "欧议会员o",
            "@rinkocefaloj@": "嘴ᴿo头ᶜoj", "@sialore@o": "唾ˢᴵoreo", "@sial@o": "硅铝o",
            "@citral@o": "柑ᶜᴵalo", "@citr@o": "琴ᶜo", "@citr@@at@o": "琴ᶜ被o",
            "@Mi amas vin.@": "我 堆 酒.", "limfangiomo": "淋ᴸ脉ᴬᴺ瘤ᴼᴹo",
            "granulomozo": "粒ᴳᴺ瘤ᴼᴹ症ᴼo", "papilomozo": "papil瘤ᴼᴹ症ᴼo",
            "@papilomozo@": "乳头瘤ᴼᴹ症ᴼo", "vaginismo": "阴道主义o",
            "@ortognat@a": "直ognata", "@hemolizin@o": "血ᴴ解ᴸino", "@om@o": "omo",
            "@fibr@@om@o": "纤omo", "@ksantom@o": "黄瘤o", "@sarkom@o": "肉瘤o",
        }
        for stem, label in APPROVED.items():
            expected["@" + stem + "@"] = label
            expected["@" + stem + "@o"] = label + "o"
            expected["@" + stem + "o@"] = label + "o"
            expected["%" + stem + "o%"] = stem + "o"
            expected.setdefault(stem + "o", {"papilom": "papil瘤ᴼᴹ", "sialogen": "唾ˢᴵo生ᴳ"}.get(stem, label) + "o")
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), expected, PURE)
            for word, reading in expected.items():
                self.assertEqual(result[word], reading, (lang, word))

    def test_technical_glosses(self):
        for lang, citrate, fibroma, regional, hemolysin, spasm, lysine, ohm in (
            ("JA", "クエン酸塩", "繊維腫", "地方なまり", "溶血素", "膣けいれん", "リシン", "オーム"),
            ("ZH", "柠檬酸盐", "纤维瘤", "地方口音", "溶血素", "阴道痉挛", "赖氨酸", "欧姆"),
            ("KO", "시트르산염", "섬유종", "지방 사투리", "용혈소", "질경련", "라이신", "옴"),
        ):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            lip, muscle, bone = {
                "JA": ("脂肪腫", "筋腫", "骨腫"), "ZH": ("脂肪瘤", "肌瘤", "骨瘤"),
                "KO": ("지방종", "근종", "골종"),
            }[lang]
            expected = {"@om@o": ohm, "lizino": lysine, "mioman": muscle, "miomajn": muscle,
                        "lipomajn": lip, "fibromajn": fibroma, "ostoman": bone}
            for root, note in (("citrat", citrate), ("fibrom", fibroma), ("provincialism", regional),
                               ("hemolizin", hemolysin), ("vaginism", spasm)):
                for form in (root + "o", "@" + root + "@o", "@" + root + "ojn@"):
                    expected[form] = note
            result = convert(app, load_runtime(app), expected, GLOSS)
            for word, note in expected.items():
                matched = TAG.findall(result[word].replace("<br>", ""))
                self.assertEqual("".join(text for _, text in matched), note, (lang, word))


if __name__ == "__main__":
    unittest.main()
