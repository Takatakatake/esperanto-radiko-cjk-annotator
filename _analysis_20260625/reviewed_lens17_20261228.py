"""Carry identifiers only into roots and senses approved in the short-i review."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import RUBY, BREAK

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "lens17-20261228":
    raise ValueError("Unexpected lens17 scope")


# The 71-row manual extension is present in the app tables only.
# Both exam stems are absent from the generated base CSV.
EXAM_STEMS = {"endoskopi", "mikroskopi"}


def in_scope(keys, assignments):
    excluded = EXAM_STEMS - set(keys)
    if excluded and excluded != EXAM_STEMS:
        raise ValueError("Incomplete manual examination stems")
    return {k: pair for k, pair in assignments.items() if k not in excluded}


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=in_scope(authority, VALUES))


def migrate_csv(raw, *, assignments=VALUES):
    keys = (line.split(",", 1)[0] for line in raw.decode("utf-8-sig").splitlines())
    return migration.migrate_csv(raw, assignments=in_scope(keys, assignments))


def migrate_word_pairs(words, *, assignments=VALUES):
    output = migration.migrate_word_pairs(words, assignments=assignments)
    for word, pairs in output.items():
        for pair in pairs:
            if pair[0].endswith(" ekvizet") and pair[1].endswith(" 问荆"):
                pair[1] = pair[1][:-2] + assignments["ekvizet"]["after"]
    return output


# Keep the existing learner split and the meaning "sound"/"ear" also
# when the fallback stem, rather than the noun row, handles an inflection.
SENSES = {
    "stereofoni": ("fon", "底ᶠᴼ", "声ᶠᴼ"),
    "otoskopi": ("ot", "待", "耳ᴼᵀ"),
}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    after = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    ordinary, = (rows for k, rows in after.items() if "final_list" in k)
    for row in ordinary:
        key = row[0].lower()
        if key == "radiofoni":
            # radi + o + fon + i. Do not modify foni as a standalone stem.
            word = row[0]
            old = formatter(word[-4:], "声ᶠᴵ", migration.FORMAT, widths)
            new = formatter(word[-4:-1], "声ᶠᴼ", migration.FORMAT, widths) + word[-1]
            if row[1].endswith(old):
                row[1] = row[1][:-len(old)] + new
            elif not row[1].endswith(new):
                raise ValueError(f"Unexpected {key} stem: {row}")
        elif key in SENSES:
            root, old, new = SENSES[key]

            def replace(m):
                spelling = BREAK.sub("", m[2])
                if spelling.lower() != root or m[1] == new:
                    return m[0]
                if m[1] != old:
                    raise ValueError(f"Unexpected {key} component: {m[0]}")
                return formatter(spelling, new, migration.FORMAT, widths)

            row[1] = RUBY.sub(replace, row[1])
    # The two manual rows had no local entries. Without the longer mark
    # an entire @...io@ request may capture the unrelated pronoun io.
    local, = (rows for k, rows in after.items() if "localized_string" in k)
    for i, stem in enumerate(sorted(EXAM_STEMS)):
        forms = (stem, stem.upper(), stem.capitalize())
        additions = [[s, formatter(s, assignments[stem]["after"], migration.FORMAT, widths),
                      f"@93{3*i + j:06d}@"] for j, s in enumerate(forms)]
        reserved = {r[2] for r in additions}
        present = [r for r in local if r[0].lower() == stem or r[2] in reserved]
        if present and present != additions:
            raise ValueError(f"Conflicting {stem} rendering: {present}")
        if not present:
            position = next(j for j, row in enumerate(local) if row[0].lower() in stem)
            local[position:position] = additions
    return after


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)
