"""Keep final i in the ordinary split; exact marked roots use their own labels."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"


class ExplicitFinalITests(unittest.TestCase):
    def test_stems_endings_and_guards(self):
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "final_i_" + lang, app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                labels = {"asistoli": "无ᴬ缩ˢ", "eŭfoni": "良ᴱ声ᶠᴼ"}
                global_rules = []
                for root, label in labels.items():
                    for case in (str.lower, str.capitalize, str.upper):
                        noun = case(root + "o")
                        key = "$%d$" % (len(global_rules) + 10001)
                        global_rules.append([noun, label + noun[-2:], key])
                global_rules.insert(0, ["foniojn", "unrelated", "$23100$"])

                def convert(text, enabled=True, edition="current", extra=(), fmt=PURE):
                    return rt.orchestrate_comprehensive_esperanto_text_replacement(
                        text, [], [], [], list(extra) + global_rules, [], fmt,
                        reviewed_local_decompositions=enabled,
                        assignment_edition=edition).strip()

                for root, label in labels.items():
                    for case in (str.lower, str.capitalize, str.upper):
                        stem = case(root)
                        self.assertEqual(convert(f"@{stem}@"), label)
                        for ending in ("o", "on", "oj", "ojn", "a", "an", "aj", "ajn", "e", "en"):
                            suffix = ending.upper() if stem.isupper() else ending
                            self.assertEqual(convert(stem + suffix), label + stem[-1] + suffix)
                            self.assertEqual(convert(f"@{stem}@{suffix}"), label + suffix)
                            self.assertEqual(convert(f"@{stem}{suffix}@"), label + suffix)
                self.assertEqual(convert("@eu^foni@ @eu^foni@o @eu^fonio@ eu^fonio"),
                                 "良ᴱ声ᶠᴼ 良ᴱ声ᶠᴼo 良ᴱ声ᶠᴼo 良ᴱ声ᶠᴼio")
                self.assertEqual(convert("EUXFONIOJN @EUXFONI@O"), "良ᴱ声ᶠᴼIOJN 良ᴱ声ᶠᴼO")
                self.assertEqual(convert("%@eŭfoni@o% %asistolio%"), "@eŭfoni@o asistolio")
                self.assertEqual(convert("eŭfoniojn", extra=[["eŭfoniojn", "own", "$9000001$"]]), "own")
                plain = "asistoli eŭfoni asistolitesto reeŭfoniojn @a@@sistol@io @eŭ@@fon@io"
                self.assertEqual(convert(plain), convert(plain, enabled=False))
                source = "eŭfoniojn @eŭfoni@o @asistoli@o"
                self.assertEqual(convert(source, edition="legacy"), convert(source, enabled=False))
                ruby = "HTML格式_Ruby文字_大小调整"
                self.assertEqual(convert(source, fmt=ruby), convert(source, enabled=False, fmt=ruby))


if __name__ == "__main__":
    unittest.main()
