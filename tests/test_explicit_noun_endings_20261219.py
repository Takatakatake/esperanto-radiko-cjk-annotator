"""Check exact @noun@ boundaries and the current whole-stem antibiotic gloss."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOUNS = (
    "digitari cinozur holk lige alopekur mirmekofag haliker haliĥer kiti antibiotik "
    "antifraz antigen antikorpuskl antikorp antineŭtrin antinomi antipartikl "
    "antipod antiproton antiseps antitez antitoksin"
).split()
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = "HTML格式_Ruby文字_大小调整"
KANJI = RUBY + "_汉字替换"


class ExplicitNouns(unittest.TestCase):
    def test_complete_words_and_separate_endings(self):
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                path = ROOT / ("Esperanto-Kanji-Ruby-" + lang) / "esp_text_replacement_module.py"
                spec = importlib.util.spec_from_file_location("marked_nouns_" + lang, path)
                engine = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(engine)
                # Use distinct test atoms so dictionaries may change without fixing
                # their specific kanji or glosses here. An explicit @on@ remains valid.
                forms = [w for stem in NOUNS for w in (stem, stem.capitalize(), stem.upper())]
                labels = {word: "字" + str(i) for i, word in enumerate(forms)}
                labels.update({"on": "分", "ON": "分", "anti": "抗", "bio": "生", "tik": "布"})
                local = [(k, v, f"@{i+4000}@") for i, (k, v) in enumerate(labels.items())]
                glosses = {word: lang + str(i) for i, word in enumerate(forms)
                           if word.lower() in {"antibiotik", "antinomi", "antiproton"}}
                ordinary = [(k, v, "$%d$" % (i+8000)) for i, (k, v) in enumerate(glosses.items())]

                def render(text, fmt=PURE, enabled=True, edition="current"):
                    return engine.orchestrate_comprehensive_esperanto_text_replacement(
                        text, [], local, [], ordinary, [], fmt,
                        reviewed_local_decompositions=enabled, assignment_edition=edition
                    ).replace("&nbsp;", " ").strip()

                for fmt in (PURE, KANJI, RUBY):
                    cases = {}
                    for stem in forms:
                        atom = glosses.get(stem, labels[stem]) if fmt == RUBY else labels[stem]
                        for suffix in ("o", "on", "oj", "ojn"):
                            suffix = suffix.upper() if stem.isupper() else suffix
                            cases[f"@{stem}@{suffix}"] = atom + suffix
                            cases[f"@{stem}{suffix}@"] = atom + suffix
                    cases["@halihxeron@"] = labels["haliĥer"] + "on"
                    self.assertEqual(render(" ◆ ".join(cases), fmt), " ◆ ".join(cases.values()))
                    guards = ("@anti@@bio@@tik@o ◆ @on@ ◆ @lig@e ◆ %@antibiotikon@% ◆ "
                              "digitarion ◆ @bakterion@ ◆ @halikeron@a ◆ @antibiotikon@@on@")
                    self.assertEqual(render(guards, fmt), render(guards, fmt, enabled=False))
                    self.assertEqual(render("@anti@@bio@@tik@o", fmt), "抗生布o")
                    source = "@digitarion@ ◆ @antibiotik@o"
                    custom = labels["digitari"] + "分 ◆ " + labels["antibiotik"] + "o"
                    self.assertEqual(render(source, fmt, enabled=False), custom)
                    self.assertEqual(render(source, fmt, edition="legacy"), custom)


if __name__ == "__main__":
    unittest.main()
