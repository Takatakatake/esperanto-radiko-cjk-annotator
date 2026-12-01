"""Apply the approved fruit/priority assignments with a closed, root-labelled delta.

The original dictionaries and the three annotation tracks already contain the
independent prioritat root. Only its Kanji rendering and local rule are missing.
Historical inputs are normalized by the same functions used for deployment.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from reviewed_las_assignment import (
    BREAK, RUBY, FORMAT, CSV_NAME, load_formatter, pure_payload, atomic_bytes,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCOPE_PATH = HERE / "reviewed_fruit_priority_assignment_20261017.json"
SCOPE = json.loads(SCOPE_PATH.read_text(encoding="utf-8"))
ASSIGNMENTS = SCOPE["assignments"]
COARSE = SCOPE["derived_coarse_words"]
if SCOPE.get("schema_version") != 1 or ASSIGNMENTS != {
    "ananas": {"before": "菠萝", "after": "菠"},
    "jakv": {"before": "菠萝蜜", "after": "菠蜜"},
    "prioritat": {"before": None, "after": "优先"},
} or COARSE != {"ananassuk": {"before": "菠萝-汁", "after": "菠-汁"}}:
    raise ValueError("Reviewed fruit/priority scope changed")
VALUES = {**ASSIGNMENTS, **COARSE}
GLOBAL = "全域替换用のリスト(列表)型配列(replacements_final_list)"
LOCAL = "局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"


def approved_value(root, value):
    decision = VALUES[root]
    allowed = (decision["before"], decision["after"])
    if root == "prioritat":
        allowed += (root,)
    if value not in allowed:
        raise ValueError(f"Unexpected reviewed assignment: {root}={value!r}")
    return decision["after"]


def migrate_root_map(authority):
    result = dict(authority)
    for root in ASSIGNMENTS:
        if root != "prioritat" and root not in result:
            raise ValueError(f"Missing reviewed root: {root}")
        result[root] = approved_value(root, result.get(root))
    return result


def migrate_word_pairs(words):
    result = {
        key: [[root, approved_value(root, value)] if root in VALUES else list(pair)
              for pair in pairs for root, value in [pair]]
        for key, pairs in words.items()
    }
    if "prioritat" in result and result["prioritat"] != [["prioritat", "优先"]]:
        raise ValueError("Unexpected prioritat decomposition")
    result["prioritat"] = [["prioritat", "优先"]]
    return result


def migrate_csv(raw):
    text = raw.decode("utf-8")
    result, seen = [], set()
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        row = next(csv.reader([body]), [])
        if row and row[0] in ASSIGNMENTS:
            root = row[0]
            if root in seen or len(row) != 2 or body != ",".join(row):
                raise ValueError(f"Unexpected reviewed CSV row: {body!r}")
            seen.add(root)
            line = root + "," + approved_value(root, row[1]) + ending
        result.append(line)
    if not {"ananas", "jakv"} <= seen:
        raise ValueError("Reviewed fruit roots missing from CSV")
    if "prioritat" not in seen:
        ending = "\r\n" if "\r\n" in text else "\n"
        if result and not result[-1].endswith(("\r", "\n")):
            result[-1] += ending
        result.append("prioritat,优先" + ending)
    return "".join(result).encode("utf-8")


def migrate_payload(payload, formatter, widths):
    def render(spelling, display):
        return formatter(spelling, display, FORMAT, widths)

    result = {}
    forms = ("prioritat", "PRIORITAT", "Prioritat")
    for group, rows in payload.items():
        updated = []
        for row in rows:
            def replace(match):
                spelling = BREAK.sub("", match[2])
                root = spelling.lower()
                if root not in VALUES:
                    return match[0]
                return render(spelling, approved_value(root, match[1]))
            value = RUBY.sub(replace, row[1])
            # The pre-review global identity is deliberate Latin preservation,
            # not a prior/it/at decomposition. Keep the exact source and token.
            if row[0] in forms:
                expected = render(row[0], "优先")
                if value not in (row[0], expected):
                    raise ValueError(f"Unexpected prioritat rendering: {row!r}")
                value = expected
            updated.append([row[0], value, *row[2:]])
        result[group] = updated
    for group in (GLOBAL, LOCAL):
        selected = {word: [r for r in result[group] if r[0] == word] for word in forms}
        if any(len(rows) > 1 for rows in selected.values()):
            raise ValueError("Duplicate prioritat source")
        if group == GLOBAL:
            if any(not rows for rows in selected.values()):
                raise ValueError("Missing global prioritat identity/root anchor")
            continue
        additions = []
        used = {row[2] for rows in result.values() for row in rows}
        for index, word in enumerate(forms):
            if selected[word]:
                continue
            token = f"@R20261017C{index}@"
            if token in used:
                raise ValueError(f"Reviewed placeholder collision: {token}")
            additions.append([word, render(word, "优先"), token])
        if additions:
            # Local roots are processed in length order. In particular, the
            # independent prioritat must precede the shorter prior root.
            at = next((i for i, row in enumerate(result[group]) if len(row[0]) < 9),
                      len(result[group]))
            result[group][at:at] = additions
    return result


def _bytes(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    pending, details = [], []
    for language in ("JA", "ZH", "KO"):
        app = ROOT / f"Esperanto-Kanji-Ruby-{language}"
        formatter, widths = load_formatter(app)
        path = app / "app_data/置換リスト_漢字.json"
        before = path.read_bytes()
        data = json.loads(before)
        updated = migrate_payload(data, formatter, widths)
        if migrate_payload(updated, formatter, widths) != updated:
            raise AssertionError("Non-idempotent reviewed payload")
        pending.append((path, before, _bytes(updated)))
        groups = {}
        for group, rows in data.items():
            new_rows = {(row[0], row[2]): row for row in updated[group]}
            groups[group] = {"before": len(rows), "after": len(updated[group]),
                             "existing_changed": sum(row != new_rows[(row[0], row[2])] for row in rows)}
        details.append({"language": language, "groups": groups})
        csv_path = app / "app_data" / CSV_NAME
        raw = csv_path.read_bytes()
        pending.append((csv_path, raw, migrate_csv(raw)))
        if language == "JA":
            expected_pure = _bytes(pure_payload(updated))
    path = HERE / "out/kanji_root.csv"
    before = path.read_bytes()
    pending.append((path, before, migrate_csv(before)))
    path = HERE / "out/word_kanji.json"
    before = path.read_bytes()
    pending.append((path, before, _bytes(migrate_word_pairs(json.loads(before)))))
    pure_path = ROOT / "Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json"
    pending.append((pure_path, pure_path.read_bytes(), expected_pure))
    changes = [path for path, before, after in pending if before != after]
    if args.check and changes:
        raise SystemExit("Reviewed fruit/priority assignments are stale: " + ", ".join(
            path.relative_to(ROOT).as_posix() for path in changes))
    if args.write:
        for path, before, after in pending:
            if path != pure_path and before != after:
                atomic_bytes(path, after)
        subprocess.run([sys.executable, "-B", str(HERE / "derive_pure_kanji.py")], check=True)
        if pure_path.read_bytes() != expected_pure:
            raise ValueError("Canonical pure derivation differs")
    report = {"scope_sha256": hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(),
              "write": args.write, "changed_files": len(changes), "payloads": details,
              "files": [{"path": path.relative_to(ROOT).as_posix(),
                         "before_sha256": hashlib.sha256(before).hexdigest(),
                         "after_sha256": hashlib.sha256(after).hexdigest()}
                        for path, before, after in pending]}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"changed_files": len(changes), "checked_files": len(pending)}))


if __name__ == "__main__":
    main()
