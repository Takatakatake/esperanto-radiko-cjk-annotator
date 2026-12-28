"""Carry identifiers only into roots and senses approved in the short-i review."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import RUBY, BREAK

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "short16-20261228":
    raise ValueError("Unexpected short16 scope")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    output = migration.migrate_word_pairs(words, assignments=assignments)
    for word, pairs in output.items():
        if word == "deka/log":
            if pairs not in ([["deka", "十ᴰᴬ"], ["log", "戒ᴸ"]], [["deka", "十ᴰᴬ"], ["log", "戒"]]):
                raise ValueError(f"Unexpected components in {word}")
            pairs[1][1] = "戒"
    return output


# Match the senses used for these very same words in the learner dictionary.
# Neither log in other contexts nor independent fil and fon are affected.
SENSES = {
    "dekalog": ("log", "戒ᴸ", "戒"),
    "bibliofili": ("fil", "儿", "爱ᶠ"),
    "dodekafoni": ("fon", "底ᶠᴼ", "声ᶠᴼ"),
    "radiotelefoni": ("fon", "底ᶠᴼ", "声ᶠᴼ"),
}


def protect_mikoriz(rows):
    # Only the plural accusative otherwise matches the intervening korizojn.
    atoms = {r[0]: r[1] for r in rows if r[0].lower() == "mikoriz"}
    expected = []
    for index, form in enumerate(("mikoriz", "Mikoriz", "MIKORIZ")):
        tail = "OJN" if form.isupper() else "ojn"
        expected.append([f" {form}{tail} ", f" {atoms[form]}{tail} ", f" $S16M{index:05d}$ "])
    keys, tokens = ({r[j] for r in expected} for j in (0, 2))
    present = [r for r in rows if r[0] in keys or r[2] in tokens]
    if present and present != expected:
        raise ValueError(f"Conflicting mikorizojn declarations: {present}")
    if not present:
        rows[:0] = expected


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    after = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    ordinary, = (rows for k, rows in after.items() if "final_list" in k)
    for row in ordinary:
        key = row[0].lower()
        if key == "psikiatri":
            # Already split this way in the ordinary psikiatrio / psikiatria
            # rows. Keep the grammatical i visible for *all* inflections.
            word = row[0]
            expected = formatter(word[:-1], assignments["psikiatr"]["after"], migration.FORMAT, widths) + word[-1]
            if row[1] not in (expected, formatter(word, assignments[key]["after"], migration.FORMAT, widths)):
                raise ValueError(f"Unexpected {key} stem: {row}")
            row[1] = expected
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
    protect_mikoriz(ordinary)
    return after


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)
