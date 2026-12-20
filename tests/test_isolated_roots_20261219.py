"""Only reviewed bare markers receive the independent root reading."""
import importlib.util
import unittest
from pathlib import Path


class IsolatedRoots(unittest.TestCase):
    def test_marker_context_and_editions(self):
        for language in ("JA", "ZH", "KO"):
            app = Path(__file__).resolve().parents[1] / ("Esperanto-Kanji-Ruby-" + language)
            spec = importlib.util.spec_from_file_location("isolated_" + language, app / "esp_text_replacement_module.py")
            engine = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(engine)
            known = engine._ISOLATED_ROOTS
            self.assertEqual(len(known), 25)
            self.assertIn("otus", known)
            self.assertLessEqual(known, engine._MARKED_NOUN_ROOTS)
            labels, _ = engine._explicit_canonical_assignment_data(known)
            roots = sorted(known | {"di", "met", "tetra", "tujon", "milion", "anon", "aloj"}, key=lambda r: (-len(r), r))
            local = [(r, "old" + str(i), f"@{i+9000}@") for i, r in enumerate(roots)]
            old = {s: t for s, t, _ in local}

            def run(s, edition="current", bundled=True, fmt="替换后文字列のみ(仅)保留(简单替换)"):
                return engine.orchestrate_comprehensive_esperanto_text_replacement(
                    s, [], local, [], [], [], fmt, reviewed_local_decompositions=bundled,
                    assignment_edition=edition).strip().replace("&nbsp;", " ")

            source = " ◆ ".join(f"@{r}@" for r in roots)
            previous = " ◆ ".join(old[r] for r in roots)
            self.assertEqual(run(source), " ◆ ".join(labels.get(r, old[r]) for r in roots))
            self.assertEqual(run(source, "legacy"), previous)
            self.assertEqual(run(source, bundled=False), previous)
            self.assertEqual(run("(@meten@) %@meten@% @meten@a @meten@o"),
                             "(亚甲ᴹᴺ) @meten@ " + old["meten"] + "a 亚甲ᴹᴺo")
            guarded = " ◆ ".join(f"x@{r}@ @{r}@i @{r}@-x z-@{r}@ @{r}@@a@ @{r}@’" for r in sorted(known))
            self.assertEqual(run(guarded), run(guarded, bundled=False))
            self.assertEqual(set(engine._ISOLATED_GLOSSES), {"kromiat", "vulkaniz", "nan", "sapozid"})
            for r, gloss in engine._ISOLATED_GLOSSES.items():
                for ending in ("", "o", "on", "oj", "ojn"):
                    marker = f"@{r}@" + ending
                    fmt = "HTML格式_Ruby文字_大小调整"
                    self.assertIn(gloss, run(marker, fmt=fmt))
                    self.assertNotIn(gloss, run(marker, "legacy", fmt=fmt))
                    self.assertNotIn(gloss, run(marker, bundled=False, fmt=fmt))


if __name__ == "__main__":
    unittest.main()
