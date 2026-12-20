"""Owl names, grammatical homographs and explicit splits in bundled rules."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"


class SeedTwelveTests(unittest.TestCase):
    def test_endings_are_not_roots_and_manual_splits_win(self):
        # Deliberate competing local rules expose an accidental split even
        # if an unrelated dictionary update changes those rules in production.
        local = [
            ("strig", "枭", "@10001@"), ("otus", "待us", "@10002@"),
            ("noktu", "枭ᴺ", "@10003@"), ("nikte", "枭ᴺᴷ", "@10004@"),
            ("neĝ", "雪", "@10005@"), ("on", "分", "@10006@"),
            ("ed", "科ᴱ", "@10007@"), ("ot", "待", "@10008@"),
            ("nokt", "夜", "@10009@"), ("an", "员", "@10010@"),
        ]
        rules = [
            ("otuso", "枭ᴼo", "$20001$"), ("otus", "待us", "$20002$"),
            ("noktuo", "枭ᴺo", "$20003$"), ("noktu", "夜u", "$20004$"),
        ]
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            spec = importlib.util.spec_from_file_location(
                "seed_engine_" + lang, app / "esp_text_replacement_module.py")
            engine = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(engine)

            def render(source, edition="current", reviewed=True, extra=()):
                return engine.orchestrate_comprehensive_esperanto_text_replacement(
                    source, [], local, [], [*extra, *rules], [], PURE,
                    assignment_edition=edition, reviewed_local_decompositions=reviewed).strip()

            with self.subTest(lang=lang):
                self.assertEqual(render("@otus@ @otuso@ @otusan@ @otus@an"), "枭ᴼ 枭ᴼo 枭ᴼan 枭ᴼan")
                self.assertEqual(render("otus @ot@us noktu @nokt@u"), "待us 待us 夜u 夜u")
                self.assertEqual(render("otusan noktue"), "枭ᴼan 枭ᴺe")
                self.assertEqual(render("@strigon@ @strig@@on@ @neĝostrigon@"), "枭on 枭分 雪o枭on")
                self.assertEqual(render("@nikteon@ @noktuon@ %nikteo%"), "枭ᴺᴷon 枭ᴺon nikteo")
                self.assertEqual(render("@strigedoj@ @strig@edoj"), "枭科ᴱoj 枭科ᴱoj")
                self.assertEqual(render("otusa", extra=[("otusa", "manual", "$9100021$")]), "manual")
                for edition, reviewed in (("legacy", True), ("current", False)):
                    self.assertEqual(render("@otus@ @strigon@ otusa", edition, reviewed), "待us 枭分 待usa")


if __name__ == "__main__":
    unittest.main()
