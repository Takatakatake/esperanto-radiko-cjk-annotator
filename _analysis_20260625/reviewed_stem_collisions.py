"""Final, narrowly reviewed stem-collision repair for the deployed JSON tracks.

This is a final generation stage, after historical fixed-row-count gates.
Only the nine source keys in the companion scope file may differ. Existing
renderings supply every glyph, gloss, ruby class and case; no lexical mapping
or general adjective/agent-suffix precedence is changed.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from atomic_json import atomic_json_dump

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GLOBAL = "全域替换用のリスト(列表)型配列(replacements_final_list)"
LOCAL = "局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"
TWOCHAR = "二文字词根替换用のリスト(列表)型配列(replacements_list_for_2char)"
SCOPE = json.loads((HERE / "reviewed_stem_collisions_20261016.json").read_text(encoding="utf-8"))
ADDED = frozenset(SCOPE["added_sources"])
MODIFIED = frozenset(SCOPE["modified_sources"])


def _case_forms(word):
    return word, word.capitalize(), word.upper()


def _without_final_o(value, uppercase):
    ending = "O" if uppercase else "o"
    if not value.endswith(ending):
        raise ValueError(f"reviewed anchor has no literal final {ending!r}: {value!r}")
    return value[:-1]


def apply_reviewed_stem_collisions(payload):
    """Mutate only GLOBAL, fail closed on unexpected anchors; return changed keys.

    Reapplying is a no-op. Unrelated rows (including their order/placeholders),
    the localized list and the two-character-root list are left untouched.
    """
    rows = payload[GLOBAL]
    anchors = set()
    for root in ("semajn", "semajno", "semo", "ŝak", "isto"):
        anchors.update(_case_forms(root))
    selected = {}
    for row in rows:
        if row[0] in anchors | ADDED:
            if row[0] in selected:
                raise ValueError(f"duplicate reviewed source: {row[0]!r}")
            selected[row[0]] = row
    missing = anchors - selected.keys()
    if missing:
        raise ValueError(f"missing reviewed anchors: {sorted(missing)}")

    expected_added = {}
    root_renderings = {}
    for variant in range(3):
        semajn = _case_forms("semajn")[variant]
        root = _without_final_o(selected[_case_forms("semajno")[variant]][1], variant == 2)
        adjective = _without_final_o(selected[_case_forms("semo")[variant]][1], variant == 2)
        adjective += "AJN" if variant == 2 else "ajn"
        if selected[semajn][1] not in (root, adjective):
            raise ValueError(f"unexpected semajn collision rendering: {semajn!r}")
        root_renderings[semajn] = root
        bounded = f" {semajn} "
        # Keep the marker's letter runs shorter than any global root: SEM/SAK
        # in a token would themselves be replaced by later dictionary rows.
        expected_added[bounded] = [bounded, f" {adjective} ", f" $R20261016A{variant}$ "]

        stem = _case_forms("ŝakist")[variant]
        # A title-case word capitalizes only its first component.
        ist_anchor = "ISTO" if variant == 2 else "isto"
        agent = _without_final_o(selected[ist_anchor][1], variant == 2)
        chess = selected[_case_forms("ŝak")[variant]][1]
        expected_added[stem] = [stem, chess + agent, f"$R20261016B{variant}$"]

    existing_cores = {row[2].strip(" "): row[0] for row in rows}
    for source, expected in expected_added.items():
        if source in selected and selected[source] != expected:
            raise ValueError(f"conflicting reviewed row: {source!r}")
        owner = existing_cores.get(expected[2].strip(" "))
        if owner is not None and owner != source:
            raise ValueError(f"reviewed placeholder collision: {owner!r}, {source!r}")

    base = []
    changed = []
    for row in rows:
        if row[0] in ADDED:
            continue
        if row[0] in root_renderings and row[1] != root_renderings[row[0]]:
            row = [row[0], root_renderings[row[0]], *row[2:]]
            changed.append(row[0])
        base.append(row)

    # Preserve all earlier explicit whole-word decisions. Guard the standalone
    # adjective before the existing productive semajn row at its original place.
    insert_at = next(i for i, row in enumerate(base) if row[0] in MODIFIED)
    bounded_rows = [expected_added[f" {word} "] for word in _case_forms("semajn")]
    base[insert_at:insert_at] = bounded_rows

    # kistojn is longer than the new stem, so sorting merely by key length would
    # reproduce the original defect. Precede only this family's known conflicts.
    conflicts = {form for word in SCOPE["ŝakist"]["precede_sources"] for form in _case_forms(word)}
    insert_at = next(i for i, row in enumerate(base) if row[0] in conflicts)
    chess_rows = [expected_added[word] for word in _case_forms("ŝakist")]
    base[insert_at:insert_at] = chess_rows

    if [row for row in rows if row[0] not in ADDED | MODIFIED] != [
        row for row in base if row[0] not in ADDED | MODIFIED
    ]:
        raise AssertionError("unreviewed replacement delta")
    changed.extend(source for source in SCOPE["added_sources"] if source not in selected)
    if base != rows:
        payload[GLOBAL] = base
        if not changed:
            changed.append("reviewed row placement")
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    track = parser.add_mutually_exclusive_group(required=True)
    track.add_argument("--ruby-only", action="store_true")
    track.add_argument("--all-tracks", action="store_true")
    args = parser.parse_args()
    names = ["置換リスト_ルビ.json"]
    if args.all_tracks:
        names.append("置換リスト_漢字.json")
    failures = []
    for language in ("JA", "ZH", "KO"):
        for name in names:
            path = ROOT / f"Esperanto-Kanji-Ruby-{language}" / "app_data" / name
            payload = json.loads(path.read_text(encoding="utf-8"))
            changes = apply_reviewed_stem_collisions(payload)
            if apply_reviewed_stem_collisions(payload):
                raise AssertionError(f"non-idempotent repair: {path}")
            if changes and args.write:
                atomic_json_dump(path, payload)
            elif changes:
                failures.append(str(path))
            print(f"{language} {name}: {len(changes)} changed source keys", flush=True)
            del payload
    if args.write and args.all_tracks:
        subprocess.run([sys.executable, "-B", str(HERE / "derive_pure_kanji.py")], check=True)
    if failures:
        raise SystemExit("reviewed collision repair is missing: " + ", ".join(failures))


if __name__ == "__main__":
    main()
