"""Small fail-closed tests for assignment migration and generator adapters."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import unittest

from reviewed_las_assignment import (
    ASSIGNMENTS, CSV_NAME, FORMAT, ROOT, load_formatter, migrate_csv,
    migrate_payload, migrate_root_map, migrate_word_pairs,
)


class ReviewedLasAssignmentTests(unittest.TestCase):
    def test_only_two_root_assignments_change_and_unknown_values_fail(self):
        before = {"las": "留", "emancip": "放", "impertinent": "放肆", "last": "末"}
        saved = deepcopy(before)
        updated = migrate_root_map(before)
        self.assertEqual(before, saved)
        self.assertEqual(updated, {**before, "las": "放", "emancip": "放ᴱ"})
        self.assertEqual(migrate_root_map(updated), updated)
        for bad in ({**before, "las": "止"}, {"las": "留"}):
            with self.assertRaises(ValueError):
                migrate_root_map(bad)

    def test_word_pairs_exact_root_match_and_no_source_mutation(self):
        before = {"for/las": [["for", "离"], ["las", "留"]],
                  "emancip": [["emancip", "放"]], "impertinent": [["impertinent", "放肆"]],
                  "lasagn": [["lasagn", "面条"]]}
        saved = deepcopy(before)
        updated = migrate_word_pairs(before)
        self.assertEqual(list(updated), list(before))
        self.assertEqual(updated["for/las"], [["for", "离"], ["las", "放"]])
        self.assertEqual(updated["emancip"], [["emancip", "放ᴱ"]])
        self.assertEqual(updated["impertinent"], before["impertinent"])
        self.assertEqual(updated["lasagn"], before["lasagn"])
        self.assertEqual(before, saved)
        self.assertEqual(migrate_word_pairs(updated), updated)

    def test_csv_preserves_endings_and_unrelated_characters(self):
        old = "#root,value\r\nlas,留\r\nemancip,放\r\nimpertinent,放肆\r\n".encode()
        new = "#root,value\r\nlas,放\r\nemancip,放ᴱ\r\nimpertinent,放肆\r\n".encode()
        self.assertEqual(migrate_csv(old), new)
        self.assertEqual(migrate_csv(new), new)
        for bad in ("las,留\n", "las,留\nlas,留\nemancip,放\n", "las,止\nemancip,放\n"):
            with self.assertRaises(ValueError):
                migrate_csv(bad.encode())

    def test_formatter_reuse_case_original_and_other_html_untouched(self):
        for lang in ("JA", "ZH", "KO"):
            formatter, widths = load_formatter(ROOT / f"Esperanto-Kanji-Ruby-{lang}")
            for spelling in ("las", "Las", "LAS", "emancip", "Emancip", "EMANCIP"):
                root = spelling.lower()
                before = {"group": [["source", "PREFIX" + formatter(
                    spelling, ASSIGNMENTS[root]["before"], FORMAT, widths)
                    + "<ruby>放肆<rt>impertinent</rt></ruby>SUFFIX", "$FIXED$"]]}
                saved = deepcopy(before)
                updated = migrate_payload(before, formatter, widths)
                self.assertEqual(updated["group"][0], ["source", "PREFIX" + formatter(
                    spelling, ASSIGNMENTS[root]["after"], FORMAT, widths)
                    + "<ruby>放肆<rt>impertinent</rt></ruby>SUFFIX", "$FIXED$"])
                self.assertEqual(before, saved)
                self.assertEqual(migrate_payload(updated, formatter, widths), updated)
            bad = {"group": [["las", "<ruby>止<rt>las</rt></ruby>", "$FIXED$"]]}
            with self.assertRaises(ValueError):
                migrate_payload(bad, formatter, widths)

    def test_normal_generation_entrypoints_keep_reviewed_assignment_stage(self):
        here = Path(__file__).resolve().parent
        required = {
            "resync_kanji_master.py": {"migrate_root_map", "migrate_word_pairs"},
            "apply_kanji_now.py": {"migrate_payload", "migrate_csv"},
        }
        for filename, functions in required.items():
            tree = ast.parse((here / filename).read_text(encoding="utf-8"))
            calls = {node.func.id for node in ast.walk(tree)
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
            self.assertTrue(functions <= calls)


if __name__ == "__main__":
    unittest.main()
