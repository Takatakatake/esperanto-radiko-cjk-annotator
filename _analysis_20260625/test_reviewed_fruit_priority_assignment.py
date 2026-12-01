"""Fail-closed and regeneration-source regression tests for reviewed assignments."""
import json
from pathlib import Path
import unittest

from reviewed_fruit_priority_assignment import (
    GLOBAL, LOCAL, ROOT, migrate_csv, migrate_payload, migrate_root_map,
    migrate_word_pairs, load_formatter,
)


class ReviewedFruitPriorityTests(unittest.TestCase):
    def test_source_cells_and_word_parts_only(self):
        old = b'ananas,' + '菠萝\r\njakv,菠萝蜜\r\nprior,院长ᴾ\r\nother,菠萝蜜\r\n'.encode()
        expected = 'ananas,菠\r\njakv,菠蜜\r\nprior,院长ᴾ\r\nother,菠萝蜜\r\nprioritat,优先\r\n'.encode()
        self.assertEqual(migrate_csv(old), expected)
        self.assertEqual(migrate_csv(expected), expected)
        roots = {"ananas": "菠萝", "jakv": "菠萝蜜", "other": "菠萝蜜", "prior": "院长ᴾ"}
        revised = migrate_root_map(roots)
        self.assertEqual(revised, {**roots, "ananas": "菠", "jakv": "菠蜜", "prioritat": "优先"})
        self.assertEqual(migrate_root_map(revised), revised)
        words = {"ananas/frukt": [["ananas", "菠萝"], ["frukt", "果"]],
                 "ananassuk": [["ananassuk", "菠萝-汁"]], "other": [["other", "菠萝蜜"]]}
        new = migrate_word_pairs(words)
        self.assertEqual(new["ananas/frukt"], [["ananas", "菠"], ["frukt", "果"]])
        self.assertEqual(new["ananassuk"], [["ananassuk", "菠-汁"]])
        self.assertEqual(new["other"], words["other"])
        self.assertEqual(new["prioritat"], [["prioritat", "优先"]])
        self.assertEqual(migrate_word_pairs(new), new)
        self.assertEqual(words["ananas/frukt"][0][1], "菠萝")

    def test_unreviewed_values_and_decompositions_rejected(self):
        with self.assertRaises(ValueError):
            migrate_root_map({"ananas": "果", "jakv": "菠萝蜜"})
        with self.assertRaises(ValueError):
            migrate_csv('ananas,菠萝\nananas,菠萝\njakv,菠萝蜜\n'.encode())
        with self.assertRaises(ValueError):
            migrate_word_pairs({"prioritat": [["prior", "院长ᴾ"], ["it", "已"], ["at", "被"]]})

    def test_payload_non_target_identity_and_local_order(self):
        app = ROOT / "Esperanto-Kanji-Ruby-JA"
        formatter, widths = load_formatter(app)
        payload = {GLOBAL: [[s, s, f"${i}$"] for i, s in enumerate(("prioritat", "PRIORITAT", "Prioritat"))],
                   LOCAL: [["prior", "unchanged", "@999@"]], "other": [["x", "菠萝蜜", "$999$"]]}
        new = migrate_payload(payload, formatter, widths)
        self.assertEqual(new["other"], payload["other"])
        self.assertEqual(new[LOCAL][-1], payload[LOCAL][0])
        self.assertEqual(len(new[LOCAL]), 4)
        self.assertEqual(migrate_payload(new, formatter, widths), new)
        new[LOCAL][-1][2] = "@R20261017C0@"
        del new[LOCAL][0]
        with self.assertRaises(ValueError):
            migrate_payload(new, formatter, widths)

    def test_generation_hooks_and_ruby_only_exclusion(self):
        here = Path(__file__).resolve().parent
        resync = (here / "resync_kanji_master.py").read_text(encoding="utf-8")
        self.assertIn("authority = migrate_fruit_priority_roots(authority)", resync)
        self.assertIn("wk_new = migrate_fruit_priority_words(wk_new)", resync)
        apply = (here / "apply_kanji_now.py").read_text(encoding="utf-8")
        self.assertIn("combined = migrate_fruit_priority_payload(combined, formatter, widths)", apply)
        self.assertIn("word_kanji = migrate_fruit_priority_words(word_kanji)", apply)
        regen = (here / "regenerate_all.py").read_text(encoding="utf-8")
        excluded = regen.split("KANJI_WRITE_SCRIPTS = frozenset({", 1)[1].split("})", 1)[0]
        self.assertIn('"reviewed_fruit_priority_assignment.py"', excluded)


if __name__ == "__main__":
    unittest.main(verbosity=2)
