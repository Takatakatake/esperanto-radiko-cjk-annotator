"""Regression checks for isolated roots and homographs in the bundled edition."""
import importlib.util
from pathlib import Path
import unittest


class BoundaryTests(unittest.TestCase):
    def test_current_and_protected_inputs(self):
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(lang=lang):
                path = (Path(__file__).resolve().parents[1] /
                        ("Esperanto-Kanji-Ruby-" + lang) / "esp_text_replacement_module.py")
                spec = importlib.util.spec_from_file_location("reviewed_" + lang, path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                atoms = mod._REVIEWED_ATOMS | mod._INFLECTED_ATOMS | {"but"}
                labels, _ = mod._explicit_canonical_assignment_data(atoms)
                self.assertEqual(len(labels), 29)
                local = [(word, "old" + str(i), f"@{i+8000}@")
                         for i, word in enumerate(sorted(atoms | {"iĝ"}, key=lambda w: (-len(w), w)))]
                prior = {word: old for word, old, _ in local}

                def run(s, edition="current", bundled=True, fmt="替换后文字列のみ(仅)保留(简单替换)"):
                    return mod.orchestrate_comprehensive_esperanto_text_replacement(
                        s, [], local, [], [], [], fmt,
                        reviewed_local_decompositions=bundled, assignment_edition=edition
                    ).strip()

                # Same marker, different readings in a single call.
                for stem in sorted(atoms):
                    end = "i" if stem == "but" else "o"
                    bare = labels[stem] if stem in mod._REVIEWED_ATOMS else prior[stem]
                    self.assertEqual(run(f"@{stem}@ ◆ @{stem}@{end} ◆ @{stem}{end}@"),
                                     f"{bare} ◆ {labels[stem]}{end} ◆ {labels[stem]}{end}")
                    self.assertEqual(run(f"@{stem}@{end}", "legacy"), prior[stem]+end)
                    self.assertEqual(run(f"@{stem}@{end}", bundled=False), prior[stem]+end)
                self.assertEqual(run("@igx@i"), prior["iĝ"]+"i")
                self.assertEqual(run("@but@as ◆ @but@an ◆ @butis@"), "培as ◆ "+prior["but"]+"an ◆ 培is")
                self.assertEqual(run("@metan@ojn ◆ @Metano@ ◆ @METANO@"), "沼气ojn ◆ 沼气o ◆ 沼气O")
                self.assertEqual(run("@tujon@o ◆ @dron@i ◆ @neornit@oj"), "侧柏ᵀᴼo ◆ 溺i ◆ 新ᴺᴱ鸟ᴼoj")
                self.assertEqual(run("%@metan@o% ◆ metano ◆ droni ◆ droneo"), "@metan@o ◆ metano ◆ droni ◆ droneo")
                for word, gloss in mod._MARKED_GLOSSES.items():
                    self.assertIn(gloss, run(f"@{word}@o", fmt="HTML格式_Ruby文字_大小调整"))
                local.extend([("is", "past", "@8200@"), ("as", "present", "@8201@")])
                self.assertEqual(run("@dronis@ + @butas@", fmt="HTML格式_Ruby文字_大小调整"),
                                 prior["dron"] + "past + " + prior["but"] + "present")
