"""Transfer existing identifiers by sense, keeping the word boundaries intact."""
import json
import re
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
MANUAL = tuple(SCOPE["manual"])
SEGMENTS = {(r, old): new for r, old, new in SCOPE["segments"]}
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "heir-20261227":
    raise ValueError("Unexpected heir scope")


def migrate_root_map(authority):
    selected = {k: v for k, v in VALUES.items() if k not in MANUAL or k in authority}
    return migration.migrate_root_map(authority, assignments=selected)


def migrate_csv(raw, *, assignments=VALUES):
    # The manually completed application table also includes vulkaniz.
    selected = {k: v for k, v in assignments.items()
                if k not in MANUAL or re.search(rb"(?m)^" + k.encode() + b",", raw)}
    return migration.migrate_csv(raw, assignments=selected)


def migrate_word_pairs(words, *, assignments=VALUES):
    output = migration.migrate_word_pairs(words, assignments=assignments)
    for pairs in output.values():
        for pair in pairs:
            pair[1] = SEGMENTS.get(tuple(pair), pair[1])
    return output


def protect_metoksi(rows):
    """Use the existing stem only in whole inflections shadowed by etoksi."""
    stems = ("metoksi", "METOKSI", "Metoksi")
    values = {r[0]: r[1] for r in rows if r[0] in stems}
    additions = []
    for stem in stems:
        for ending in ("ojn", "on", "oj"):
            ending = ending.upper() if stem.isupper() else ending
            token = f" $H85M{len(additions):05d}$ "
            additions.append([f" {stem}{ending} ", f" {values[stem]}{ending} ", token])
    keys = {r[0] for r in additions}
    markers = {r[2] for r in additions}
    present = [r for r in rows if r[0] in keys or r[2] in markers]
    if present and present != additions:
        raise ValueError(f"Conflicting metoksi rule {present!r}")
    if not present:
        rows[:0] = additions


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    after = migration.migrate_payload(payload, formatter, widths, assignments=assignments)

    def change(m):
        root = migration.BREAK.sub("", m[2])
        new = SEGMENTS.get((root.lower(), m[1]))
        return m[0] if new is None else formatter(root, new, migration.FORMAT, widths)

    ordinary, = (v for k, v in after.items() if "final_list" in k)
    for row in ordinary:
        row[1] = migration.RUBY.sub(change, row[1])

    protect_metoksi(ordinary)

    # Give each completed manual stem its own entry in the marked dictionary.
    # Previously this could read vulkan/iz as 火山化 when the ending was inside @.
    local, = (v for k, v in after.items() if "localized_string" in k)
    tokens = {row[2] for row in local}
    for i, stem in enumerate(MANUAL):
        forms = (stem, stem.upper(), stem.capitalize())
        expected = {form: formatter(form, assignments[stem]["after"], migration.FORMAT, widths)
                    for form in forms}
        existing = [r for r in local if r[0].lower() == stem]
        if existing:
            if len(existing) != 3 or {r[0]: r[1] for r in existing} != expected:
                raise ValueError(f"Unexpected marked label for {stem}")
            continue
        rows = [[form, expected[form], f"@85{3 * i + j:06d}@"] for j, form in enumerate(forms)]
        if tokens.intersection(row[2] for row in rows):
            raise ValueError("Occupied marked placeholder")
        index = next(j for j, row in enumerate(local) if row[0].lower() in stem)
        local[index:index] = rows
    return after


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)
