"""Check six revised labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_mem6_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plants_mem6_runtime", app / "esp_text_replacement_module.py")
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



class ApprovedReadings(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(APPROVED, {
            "permeabl": "透ᴾ", "perfor": "穿ᴾᴿ", "centaŭri": "草ᶜᴺ",
            "litosperm": "石ᴸᵀ种ˢᴿ", "menisperm": "月种ˢᴿ", "melampir": "草ᴹᴾ",
        })
        words = {}
        for root, display in APPROVED.items():
            for ending in ("o", "oj", "on", "ojn"):
                for text in (root + ending, "@" + root + "@" + ending):
                    words[text] = display + ending
        words.update({ "%melampirojn%": "melampirojn"})
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig", newline="") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), words, PURE)
            for word, expected in words.items():
                self.assertEqual(result[word].strip(), expected, (lang, word))

    def test_root_glosses_and_deliberate_splits(self):
        stems = ("diferenci", "ferocian", "ganglion", "induktanc", "kapacitanc",
                 "rezistanc", "signifikanc", "varianc")
        cases = {
            "JA": ("微分する", "フェロシアン", "リンパ節", "インダクタンス",
                   "静電容量", "電気抵抗", "有意性", "分散"),
            "ZH": ("求微分", "亚铁氰酸盐", "淋巴结", "电感", "电容", "电阻", "显著性", "方差"),
            "KO": ("미분하다", "페로시안", "림프절", "인덕턴스",
                   "정전용량", "전기저항", "유의성", "분산"),
        }
        verb = {"JA": "異なる", "ZH": "不同", "KO": "다르다"}
        for lang, meanings in cases.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            expected = {}
            for stem, note in zip(stems, meanings):
                for text in ("@" + stem + "@o", "@" + stem + "ojn@", "@" + stem + "@"):
                    expected[text] = [(stem, note)]
            expected["diferencii"] = [("diferenci", meanings[0])]
            for text in ("diferenci", "@diferenc@i"):
                expected[text] = [("diferenc", verb[lang])]
            result = convert(app, load_runtime(app),
                             [*expected, "melampirojn", "melampiro", "@kapacit@@anc@o"], GLOSS)
            for text, pairs in expected.items():
                actual = result[text].replace("<br>", "")
                self.assertEqual(TAG.findall(actual), pairs, (lang, text))
                self.assertEqual(TAG.sub(r"\1", actual), text.replace("@", ""))
            self.assertNotIn("<ruby>kapacitanc<", result["@kapacit@@anc@o"])
            self.assertEqual(TAG.findall(result["melampirojn"]), TAG.findall(result["melampiro"]))


if __name__ == "__main__":
    unittest.main()
