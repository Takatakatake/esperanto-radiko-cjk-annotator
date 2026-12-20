"""The six approvals, ordinary gastronom(y), family suffixes and existing exceptions."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = "HTML格式_Ruby文字_大小调整"
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")
APPROVED = {
    "nucifrag": "鸦ᴺ", "perisore": "鸦ᴾ", "pirokorak": "鸦ᴾᴷ", "krakt": "鸦ᴷᴷ",
    "kameciparis": "柏ᴷᴹ", "gastronomi": "胃ᴳ学ᴺ",
}


def run(app, inputs, mode):
    spec = importlib.util.spec_from_file_location(
        "reviewed_forms", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    path = "置換リスト_漢字.json" if mode == PURE else "置換リスト_ルビ.json"
    data = json.loads((app / "app_data" / path).read_bytes())

    def section(name):
        rows, = (v for k, v in data.items() if name in k)
        if mode == PURE:
            for row in rows:
                row[1] = TAG.sub(r"\1", row[1])
        return rows

    result = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), mode, reviewed_local_decompositions=True,
        assignment_edition="current")
    del data
    gc.collect()
    return dict(zip(inputs, result.replace("<br>", "").strip().splitlines(), strict=True))


class RhinoSix(unittest.TestCase):
    def test_allocations_and_stems(self):
        cases = {
            "trilobito": "三叶ᴸ虫o", "rinoangulo": "鼻ᴿo角o", "tapiro": "犀ᵀo",
            "kupreso": "柏ᴷo", "kraktinti": "啪鸣i", "@kraktinti@": "啪鸣i",
            "@gastr@@o@@nomi@o": "胃ᴳo学ᴺo", "@astronomi@o": "星ᴬ学ᴺo",
            "@rinocer@@ed@oj": "犀科ᴱoj", "@rinocer@edojn": "犀科ᴱojn",
            "%rinocero%": "rinocero", "%gastronomio%": "gastronomio",
        }
        for stem, label in {**APPROVED, "gastronom": "胃ᴳ学ᴺᴼ",
                            "rinocer": "犀", "rinocered": "犀科ᴱ"}.items():
            for end in ("o", "on", "oj", "ojn", "a", "aj", "an", "ajn", "e", "en"):
                cases[stem + end] = label.replace("胃ᴳ", "胃ᴳo") + end
                cases["@" + stem + "@" + end] = label + end
                cases["@" + stem + end + "@"] = label + end
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                results = run(ROOT / ("Esperanto-Kanji-Ruby-" + lang), cases, PURE)
                for word, actual in results.items():
                    self.assertEqual(actual.strip(), cases[word], (lang, word, actual))

    def test_correct_glosses(self):
        scope = ROOT / "_analysis_20260625" / "reviewed_rhino_six_20261220.json"
        for lang, notes in json.loads(scope.read_bytes())["glosses"].items():
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                words = json.loads((app / "app_data/word_anno.json").read_bytes())
                cases = {}
                for stem, note in notes.items():
                    self.assertLessEqual(len(note), 3 * len(stem))
                    self.assertEqual(words[stem], [[stem, note]])
                    cases["@" + stem + "@o"] = note
                    cases["@" + stem + "on@"] = note
                cases["@rinoceredoj@"] = words["rinocered"][0][1]
                del words
                results = run(app, cases, RUBY)
                for word, actual in results.items():
                    self.assertEqual(TAG.sub(r"\1", actual), word.replace("@", ""))
                    self.assertEqual(re.findall(r"<rt[^>]*>(.*?)</rt>", actual), [cases[word]])


if __name__ == "__main__":
    unittest.main()
