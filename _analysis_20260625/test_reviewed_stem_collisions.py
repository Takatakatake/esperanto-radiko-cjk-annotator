"""Focused runtime and closed-delta checks for the two reviewed stem families.

Optional --baseline-ref compares every JSON row and the exact control outputs
with a Git snapshot. Both data sets run through the same current runtime, so
this comparison isolates the data correction from independent runtime edits.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reviewed_stem_collisions import (
    ADDED, GLOBAL, LOCAL, MODIFIED, ROOT, SCOPE, TWOCHAR,
    apply_reviewed_stem_collisions,
)

BASELINE_REF = None
RUBY_ONLY = False
REPORT = {"data_only_comparison": True, "results": [], "json_deltas": []}
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>", re.S)
TAGS = re.compile(r"<[^>]*>")
MODES = {
    "ruby": ("置換リスト_ルビ.json", "HTML格式_Ruby文字_大小调整"),
    "kanji": ("置換リスト_漢字.json", "HTML格式_Ruby文字_大小调整_汉字替换"),
    "pure": ("置換リスト_漢字_純粋置換.json", "替换后文字列のみ(仅)保留(简单替换)"),
}


def flat(rendering):
    return TAGS.sub("", re.sub(r"<rt[^>]*>.*?</rt>", "", rendering, flags=re.S))


def roots(rendering, mode):
    index = 0 if mode == "ruby" else 1
    return [TAGS.sub("", match[index]).lower() for match in RUBY.findall(rendering)]


def reconstructed(rendering, mode):
    index = 1 if mode == "ruby" else 2
    return TAGS.sub("", RUBY.sub(lambda match: TAGS.sub("", match[index]), rendering))


def baseline(path):
    repository = ROOT.parent
    relative = path.relative_to(repository).as_posix()
    raw = subprocess.run(
        ["git", "show", f"{BASELINE_REF}:{relative}"], cwd=repository,
        check=True, stdout=subprocess.PIPE,
    ).stdout
    return json.loads(raw)


def runtime(language):
    app = ROOT / f"Esperanto-Kanji-Ruby-{language}"
    spec = importlib.util.spec_from_file_location(
        f"stem_runtime_{language}", app / "esp_text_replacement_module.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    skip = module.import_placeholders(str(app / "app_data" / "placeholders_skip.txt"))
    local = module.import_placeholders(str(app / "app_data" / "placeholders_localcapture.txt"))
    return module, skip, local


def render(module, skip, local, payload, words, format_type):
    separator = " ◆ "
    output = module.orchestrate_comprehensive_esperanto_text_replacement(
        separator.join(words), skip, payload[LOCAL], local,
        payload[GLOBAL], payload[TWOCHAR], format_type,
    )
    parts = [part.strip() for part in output.split("◆")]
    if len(parts) != len(words):
        raise AssertionError(f"batch alignment failed: {len(words)} -> {len(parts)}")
    return dict(zip(words, parts))


class ReviewedStemTests(unittest.TestCase):
    def test_closed_json_delta_idempotence_and_pure_derivation(self):
        kanji_payload = None
        for language in ("JA", "ZH", "KO"):
            for mode in (("ruby",) if RUBY_ONLY else ("ruby", "kanji", "pure")):
                if mode == "pure" and language != "JA":
                    continue
                with self.subTest(language=language, mode=mode):
                    path = ROOT / f"Esperanto-Kanji-Ruby-{language}" / "app_data" / MODES[mode][0]
                    payload = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual(apply_reviewed_stem_collisions(payload), [])
                    if mode == "kanji" and language == "JA":
                        kanji_payload = payload
                    if mode == "pure":
                        for key, rows in kanji_payload.items():
                            self.assertEqual(payload[key], [
                                [row[0], flat(row[1]), *row[2:]] for row in rows
                            ])
                        kanji_payload = None
                    if BASELINE_REF:
                        before = baseline(path)
                        for key in (LOCAL, TWOCHAR):
                            self.assertEqual(before[key], payload[key])
                        old_by_key = {row[0]: row for row in before[GLOBAL]}
                        new_by_key = {row[0]: row for row in payload[GLOBAL]}
                        self.assertEqual(set(new_by_key) - set(old_by_key), ADDED)
                        self.assertEqual(set(old_by_key) - set(new_by_key), set())
                        changed = {key for key in old_by_key if old_by_key[key] != new_by_key[key]}
                        self.assertEqual(changed, MODIFIED)
                        self.assertEqual(
                            [row for row in before[GLOBAL] if row[0] not in MODIFIED],
                            [row for row in payload[GLOBAL] if row[0] not in ADDED | MODIFIED],
                        )
                        for key in MODIFIED:
                            self.assertEqual(old_by_key[key][2:], new_by_key[key][2:])
                        self.assertEqual(set(apply_reviewed_stem_collisions(before)), ADDED | MODIFIED)
                        self.assertEqual(before, payload)
                        self.assertEqual(apply_reviewed_stem_collisions(before), [])
                        REPORT["json_deltas"].append({
                            "language": language, "mode": mode,
                            "before_global_rows": len(before[GLOBAL]),
                            "after_global_rows": len(payload[GLOBAL]),
                            "modified": sorted(changed), "added": sorted(ADDED),
                            "unrelated_rows_and_order_unchanged": True,
                            "localized_and_twochar_unchanged": True,
                            "idempotent": True,
                            "baseline_reapplication_equals_deployed": True,
                        })
                        del before

    def test_runtime_families_controls_case_and_boundaries(self):
        week = SCOPE["week_targets"]
        chess = SCOPE["chess_targets"]
        controls = SCOPE["controls"]
        base_words = list(dict.fromkeys(week + chess + controls))
        words = list(dict.fromkeys(
            form for word in base_words for form in (word, word.capitalize(), word.upper())
        ))
        repeated = [
            "semajn semajn", " ".join(["semajn"] * 17),
            "Semajn semajn SEMAJN semajn Semajn", "semajn, semajn; semajn.",
            "semajn\nsemajn", "semajn\tsemajn", "(semajn) [semajn]",
            "semajn semajntago semajn semajnlaboro semajn",
        ]
        local_words = ["@semajn@", "@Semajn@", "@SEMAJN@", "@semajntago@"]
        words += repeated + local_words
        REPORT["inputs_per_mode"] = len(words)
        for language in ("JA", "ZH", "KO"):
            module, skip, local = runtime(language)
            kanji_output = None
            active_modes = {"ruby": MODES["ruby"]} if RUBY_ONLY else MODES
            for mode, (filename, format_type) in active_modes.items():
                print(f"runtime {language} {mode}: {len(words)} inputs", flush=True)
                owner = "JA" if mode == "pure" else language
                path = ROOT / f"Esperanto-Kanji-Ruby-{owner}" / "app_data" / filename
                payload = json.loads(path.read_text(encoding="utf-8"))
                outputs = render(module, skip, local, payload, words, format_type)
                before_outputs = None
                if BASELINE_REF:
                    before = baseline(path)
                    before_outputs = render(module, skip, local, before, words, format_type)
                    del before
                for word in words:
                    with self.subTest(language=language, mode=mode, word=word):
                        output = outputs[word]
                        self.assertNotRegex(output, r"\$[^$]+\$|@")
                        if mode != "pure":
                            self.assertEqual(reconstructed(output, mode), word.strip("@"))
                        lower = word.lower()
                        if lower in week and mode != "pure":
                            self.assertIn("semajn", roots(output, mode))
                            self.assertNotIn("sem", roots(output, mode))
                        if lower in chess and mode != "pure":
                            self.assertEqual(roots(output, mode)[:2], ["ŝak", "ist"])
                            self.assertNotIn("kist", roots(output, mode))
                            self.assertNotIn("is", roots(output, mode))
                        if lower in controls and before_outputs is not None:
                            self.assertEqual(output, before_outputs[word])
                        if word in repeated and mode != "pure":
                            self.assertEqual(roots(output, mode).count("sem"), lower.split().count("semajn")
                                if word == repeated[-1] else len(re.findall(r"\bsemajn\b", lower)))
                        if word in local_words and mode != "pure":
                            self.assertIn("semajn", roots(output, mode))
                            self.assertNotIn("sem", roots(output, mode))
                        if mode == "pure":
                            self.assertEqual(output, flat(kanji_output[word]))
                    REPORT["results"].append({
                        "language": language, "mode": mode, "input": word,
                        "before": None if before_outputs is None else before_outputs[word],
                        "after": output,
                    })
                if mode == "kanji":
                    kanji_output = outputs
                del payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--report", type=Path)
    tracks = parser.add_mutually_exclusive_group()
    tracks.add_argument("--ruby-only", action="store_true")
    tracks.add_argument("--all-tracks", action="store_true")
    args = parser.parse_args()
    BASELINE_REF = args.baseline_ref
    RUBY_ONLY = args.ruby_only
    REPORT["baseline_ref"] = BASELINE_REF
    REPORT["track"] = "ruby-only" if RUBY_ONLY else "all-tracks"
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ReviewedStemTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    REPORT["passed"] = result.wasSuccessful()
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raise SystemExit(0 if result.wasSuccessful() else 1)
