"""Reviewed soil, C4, country, and button senses in each bundled engine."""
from contextlib import contextmanager
import gc
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
KANJI = "HTML格式_Ruby文字_大小调整_汉字替换"
GLOSS = "HTML格式_Ruby文字_大小调整"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>", re.S)
LANGUAGES = {
    "JA": ("炭素4個", "土寄せ", "道具", "ブタン", "ブータン"),
    "ZH": ("四碳链", "培土", "工具", "丁烷", "不丹"),
    "KO": ("탄소 4개", "북주기", "도구", "뷰테인", "부탄"),
}


@contextmanager
def app_path(app):
    name = "esp_replacement_json_make_module"
    previous = sys.modules.pop(name, None)
    sys.path.insert(0, str(app))
    try:
        yield
    finally:
        sys.path.remove(str(app))
        sys.modules.pop(name, None)
        if previous is not None:
            sys.modules[name] = previous


def cases():
    table = {
        "but": "丁", "@but@": "丁", "@butan@": "丁an", "@but@an": "丁an",
        "butana": "丁ana", "@but@ana": "丁ana", "@butan@a": "丁ana",
        "Butano": "Butano", "@Butano@": "Butano", "@Butan@o": "Butano",
        "@But@ano": "丁ano", "@BUT@ANO": "丁ANO", "BUTANO": "BUTANO",
        "buton": "培on", "@buton@": "扣", "@but@on": "培on", "@buton@o": "扣o",
        "Butanano": "Butan员o", "Butananoj": "Butan员oj", "Butananojn": "Butan员ojn",
        "@Butan@ano": "Butan员o", "@Butan@@an@on": "Butan员on", "@Butanano@": "Butan员o",
        "%Butanano%": "Butanano", "%butilaj%": "butilaj", "%buton%": "buton",
        "butono": "扣o", "butero": "黄油o", "butiko": "店o", "buteo": "鹰ᴮo",
        "%butano%": "butano", "%@but@o%": "@but@o", "%butilo%": "butilo",
    }
    for end in ("as", "is", "os", "us", "i", "u"):
        for shape in ("but{}", "@but@{}", "@but{}@"):
            table[shape.format(end)] = "培" + end
    for end in ("o", "oj", "on", "ojn"):
        for stem, result in (
            ("but", "培"), ("butil", "培具"), ("butan", "丁an"), ("butanol", "丁anol"),
            ("butanon", "丁anon"), ("butadien", "丁adien"), ("buten", "丁en"),
            ("butin", "丁in"), ("izobutanol", "等ᴵ丁anol"),
            ("butilhidroksianizol", "丁基ᴵ水ᴴ氧果ᴬol"),
            ("butilhidroksitoluen", "丁基ᴵ水ᴴ氧toluen"),
        ):
            word = stem + end
            if word != "buton":  # button root or accusative but/o/n
                table[word] = table[f"@{word}@"] = result + end
            table[f"@{stem}@{end}"] = table[word.replace("but", "@but@")] = result + end
        table["@butan@ol" + end] = "丁anol" + end
        table["@but@@il@" + end] = "培具" + end
    for end in ("a", "aj", "an", "ajn"):
        for stem in ("butil", "@butil@", "@but@il", "@but@@il@"):
            table[stem + end] = "培具" + end
        table["@butil" + end + "@"] = "培具" + end
    return table


class ButSenses(unittest.TestCase):
    def test_languages(self):
        expected = cases()
        for lang, notes in LANGUAGES.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            spec = importlib.util.spec_from_file_location("but_engine", app / "esp_text_replacement_module.py")
            engine = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(engine)
            for mode, file in ((KANJI, "漢字"), (PURE, "漢字"), (GLOSS, "ルビ")):
                with self.subTest(language=lang, mode=mode), app_path(app):
                    data = json.loads((app / f"app_data/置換リスト_{file}.json").read_bytes())
                    local, rules, pairs = [
                        next(v for k, v in data.items() if name in k)
                        for name in ("localized_string", "final_list", "for_2char")
                    ]
                    if mode == PURE:
                        for rows in (local, rules, pairs):
                            for row in rows:
                                row[1] = RUBY.sub(r"\1", row[1])

                    def run(source, edition="current", reviewed=True, extra=()):
                        return engine.orchestrate_comprehensive_esperanto_text_replacement(
                            source, [], local, [], [*extra, *rules], pairs, mode,
                            reviewed_local_decompositions=reviewed, assignment_edition=edition).strip()

                    output = run("\n".join(expected)).replace("<br>", "")
                    actual = dict(zip(expected, output.splitlines(), strict=True))
                    for src, line in actual.items():
                        visible = RUBY.sub(r"\1", line).strip()
                        target = expected[src] if mode != GLOSS else (
                            src[1:-1] if src.startswith("%") else src.replace("@", ""))
                        self.assertEqual(visible, target, (lang, mode, src))
                    mixed = run("butilaj alkoholoj, butilaj. @but@@il@a klorido. butila acetato")
                    if mode != GLOSS:
                        shown = RUBY.sub(r"\1", mixed).replace("&nbsp;", " ")
                        self.assertEqual(shown.split()[:3:2], ["丁基aj", "培具aj."])
                        self.assertIn("培具a ", shown)
                        self.assertIn("丁基a ", shown)
                    if mode == GLOSS:
                        carbon, soil, tool, gas, country = notes
                        for term in ("@but@", "but"):
                            self.assertIn(carbon, actual[term])
                        for term in ("@but@o", "butas", "butilo", "@butilo@", "@but@ilo"):
                            self.assertIn(soil, actual[term])
                        for term in ("butilo", "@butilo@", "@but@ilo"):
                            self.assertIn(tool, actual[term])
                        for term in ("butano", "@but@ano", "@But@ano", "@butanolo@"):
                            self.assertIn(gas, actual[term])
                            self.assertNotIn(soil, actual[term])
                        self.assertIn(country, actual["Butano"])
                        self.assertIn(country, actual["Butanano"])
                        self.assertIn(tool, actual["butilaj"])
                        self.assertIn(soil, actual["buton"])
                        self.assertNotIn(soil, actual["@buton@"])
                        self.assertIn({"JA": "ブチル基", "ZH": "丁基", "KO": "뷰틸기"}[lang], mixed)
                    if mode == PURE:
                        self.assertEqual(run("butas", extra=[("butas", "manual", "$9100021$")]), "manual")
                        # Old and custom rules continue to govern these contexts.
                        for ed, bundled in (("legacy", True), ("current", False)):
                            self.assertEqual(run("@but@o", ed, bundled), "丁o")
                    del data, rules, local, pairs
                    gc.collect()


if __name__ == "__main__":
    unittest.main()
