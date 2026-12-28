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
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "inherit9-20261228":
    raise ValueError("Unexpected inherit9 scope")


def migrate_root_map(authority):
    selected = {k: v for k, v in VALUES.items() if k not in MANUAL or k in authority}
    return migration.migrate_root_map(authority, assignments=selected)


def migrate_csv(raw, *, assignments=VALUES):
    # The manually completed application table also includes four independent entries.
    selected = {k: v for k, v in assignments.items()
                if k not in MANUAL or re.search(rb"(?m)^" + k.encode() + b",", raw)}
    return migration.migrate_csv(raw, assignments=selected)


def migrate_word_pairs(words, *, assignments=VALUES):
    output = migration.migrate_word_pairs(words, assignments=assignments)
    for pairs in output.values():
        for pair in pairs:
            pair[1] = SEGMENTS.get(tuple(pair), pair[1])
    return output


# Preserve the learner divisions already used by the longer chemical names.
NORMAL = {
    "butilhidroksi": (("but", "丁"), ("il", "基ᴵ"), ("hidr", "水ᴴ"), ("oksi", "氧")),
    "dimetoksi": (("di", "二ᴰᴵ"), ("met", "甲ᴹᴱ"), ("oksi", "氧")),
    "dietil": (("di", "二ᴰᴵ"), ("et", "乙ᴱᵀ"), ("il", "基ᴵ")),
}
ENDINGS = ("ojn", "oj", "on", "o", "ajn", "aj", "an", "a")


def shapes(stem):
    return stem, stem.upper(), stem.capitalize()


def protect_words(rows, stem_values):
    added = []
    for stem, value in stem_values.items():
        for ending in (("ojn",) if stem.lower() == "bifenil" else ENDINGS):
            suffix = ending.upper() if stem.isupper() else ending
            added.append([f" {stem}{suffix} ", f" {value}{suffix} ", f" $I90M{len(added):05d}$ "])
    targets = {r[0] for r in added}
    tokens = {r[2] for r in added}
    present = [r for r in rows if r[0] in targets or r[2] in tokens]
    if present and present != added:
        raise ValueError(f"Conflicting whole forms {present!r}")
    if not present:
        rows[:0] = added


def add_local(local, stem, expected, offset):
    existing = [r for r in local if r[0].lower() == stem]
    if existing:
        if len(existing) != 3 or {r[0]: r[1] for r in existing} != expected:
            raise ValueError(f"Unexpected marked label for {stem}")
        return
    rows = [[form, expected[form], f"@90{offset + j:06d}@"] for j, form in enumerate(shapes(stem))]
    if {r[2] for r in local}.intersection(row[2] for row in rows):
        raise ValueError("Occupied marked placeholder")
    index = next(j for j, row in enumerate(local) if row[0].lower() in stem)
    local[index:index] = rows


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    after = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    ordinary, = (v for k, v in after.items() if "final_list" in k)
    stems = {}
    for root, pairs in NORMAL.items():
        if ("".join(k for k, _ in pairs) != root or
                "".join(v for _, v in pairs) != assignments[root]["after"]):
            raise ValueError(f"Unexpected learner components for {root}")
        for word in shapes(root):
            pieces = []
            start = 0
            for part, label in pairs:
                end = start + len(part)
                pieces.append(formatter(word[start:end], label, migration.FORMAT, widths))
                start = end
            stems[word] = "".join(pieces)
    found = {r[0]: r[1] for r in ordinary if r[0].lower() == "bifenil"}
    for word in shapes("bifenil"):
        stems[word] = found[word]
    protect_words(ordinary, stems)

    local, = (v for k, v in after.items() if "localized_string" in k)
    for i, stem in enumerate(MANUAL):
        expected = {form: formatter(form, assignments[stem]["after"], migration.FORMAT, widths)
                    for form in shapes(stem)}
        add_local(local, stem, expected, 3 * i)
    return after


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)
