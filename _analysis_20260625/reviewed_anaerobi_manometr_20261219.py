"""Update the nine reviewed displays while preserving ordinary segmentation."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "anaerobi-manometr-20261219":
    raise ValueError("Unexpected anaerobi and manometr review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


# These readings apply to whole words only. Separate man, meteor and ism
# and boundaries specified by the reader retain their ordinary displays.
_METEOR = {"meteor": ("陨", "鼓"), "ism": ("主义", "肠")}
_PRESSURE = {"man": ("手", "压ᴹᴺ")}
_CONTEXT = {
    "meteor/ism": _METEOR,
    "man/o/metr": _PRESSURE,
    "sfigm/o/man/o/metr": _PRESSURE,
}
_RENDERED = {key.replace("/", ""): (tuple(r for r in key.split("/") if r != "o"), value)
             for key, value in _CONTEXT.items()}


def display_for(root, display, assignments, context):
    if context and root in context:
        old, new = context[root]
        if display not in (old, new):
            raise ValueError(f"Unexpected {root} reading {display!r}")
        return new
    return migration.approved_value(root, display, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = {}
    for key, pairs in words.items():
        context = _CONTEXT.get(key)
        if context and [r for r, _ in pairs] != key.split("/"):
            raise ValueError(f"Unexpected segmentation for {key!r}")
        updated[key] = [[root, display_for(root, text, assignments, context)]
                        for root, text in pairs]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = {}
    for group, rows in payload.items():
        updated = []
        for row in rows:
            if "<ruby>" not in row[1]:
                updated.append(row)
                continue
            matches = list(migration.RUBY.finditer(row[1]))
            roots = [migration.BREAK.sub("", m[2]).lower() for m in matches]
            expected, context = _RENDERED.get(row[0].strip().lower(), ((), None))
            if tuple(roots) != expected:
                context = None

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                root = migration.normalize_root(spelling)
                display = display_for(root, match[1], assignments, context)
                if display == match[1]:
                    return match[0]
                return formatter(spelling, display, migration.FORMAT, widths)

            updated.append([row[0], migration.RUBY.sub(replace, row[1]), *row[2:]])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs)
