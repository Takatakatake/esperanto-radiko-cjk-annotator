"""A generated buta correction must not erase the existing complete-word reading."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
KANJI = "HTML格式_Ruby文字_大小调整_汉字替换"
GLOSS = "HTML格式_Ruby文字_大小调整"


def engine(lang):
    path = ROOT / ("Esperanto-Kanji-Ruby-" + lang) / "esp_text_replacement_module.py"
    spec = importlib.util.spec_from_file_location("but_auto_" + lang, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render(rt, text, mode=PURE, extra=(), edition="current", bundled=True):
    # A minimal ordinary dictionary, plus the same space-padded overlays as
    # auto_overlay_entries and merge_overlay use on the second pass.
    gloss = mode == GLOSS
    rules = [
        [" Butan ", "COUNTRY" if gloss else "Butan", "$1234001$"],
        [" butan ", "GAS" if gloss else "丁an", "$1234002$"],
        [" ano ", "MEMBERo" if gloss else "员o", "$1234003$"],
        [" but ", "C4" if gloss else "丁", "$1234004$"],
        ["uta", "SONG", "$1234005$"],
    ]
    return rt.orchestrate_comprehensive_esperanto_text_replacement(
        text, [], [["butan", "MARKED", "@10001@"]], [], [*extra, *rules], [], mode,
        reviewed_local_decompositions=bundled, assignment_edition=edition).strip().replace("<br>", "")


AUTO = [(f" {word} ", " SOIL ", f" $911000{i}$") for i, word in enumerate(("buta", "BUTA", "Buta"))]


class ButaOverlay(unittest.TestCase):
    def test_generated_fragment_preserves_complete_reviewed_words(self):
        source = "buta\nButanano\nsakra butano\nbutana acido\n%Butanano%\n@butan@o\nButano"
        for lang in ("JA", "ZH", "KO"):
            rt = engine(lang)
            for mode in (PURE, KANJI, GLOSS):
                with self.subTest(language=lang, mode=mode):
                    first = render(rt, source, mode).splitlines()
                    second = render(rt, source, mode, AUTO).splitlines()
                    self.assertEqual(first[0], "bSONG")
                    self.assertEqual(second[0], "SOIL")
                    self.assertEqual(second[1:], first[1:])
                    self.assertEqual(second[1:], (
                        ["COUNTRYMEMBERo", "sakra GASo", "GASa acido", "Butanano", "GASo", "COUNTRYo"]
                        if mode == GLOSS else
                        ["Butan员o", "sakra 丁ano", "丁ana acido", "Butanano", "丁ano", "Butano"]
                    ))

    def test_manual_priority_and_unbundled_rules(self):
        for lang in ("JA", "ZH", "KO"):
            rt = engine(lang)
            for word in ("Butanano", "sakra butano", "butana acido"):
                manual = [(" " + word + " ", " USER ", " $9100012$")]
                self.assertEqual(render(rt, word, extra=manual + AUTO), "USER")
            for edition, bundled in (("legacy", True), ("current", False)):
                self.assertEqual(render(rt, "Butanano @butan@o", extra=AUTO,
                                        edition=edition, bundled=bundled), "BSONGnano MARKEDo")


if __name__ == "__main__":
    unittest.main()
