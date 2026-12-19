"""Align five reviewed assignments and use the full anaerobi reading in normal text."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "bonvol-five-20261219":
    raise ValueError("Unexpected bonvol review")

# Keep the PEJVO key. One display unit deliberately covers the n and o
# of this word. Do not change the rules for a, n, aer, o or bi themselves.
_LEARNER = [["a", "无ᴬ"], ["n", "n"], ["aer", "气"], ["o", "o"], ["bi", "生ᴮᴵ"]]
_JOINED = [["anaerobi", "无ᴬ气生ᴮᴵ"]]


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    key = "a/n/aer/o/bi"
    if key in result:
        if result[key] not in (_LEARNER, _JOINED):
            raise ValueError("Unexpected anaerobi decomposition")
        result[key] = [pair[:] for pair in _JOINED]
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in result.items():
        if "replacements_final_list" not in group:
            continue
        for row in rows:
            stem = row[0]
            if stem.lower() != "anaerobi":
                continue
            joined = formatter(stem, _JOINED[0][1], migration.FORMAT, widths)
            if row[1] == joined:
                continue
            plain = migration.RUBY.sub(r"\1", row[1]).lower()
            spelling = migration.BREAK.sub("", migration.RUBY.sub(r"\2", row[1]))
            # Superscripts are unchanged by case folding.
            if plain != "无ᴬn气o生ᴮᴵ" or spelling != stem:
                raise ValueError(f"Unexpected anaerobi reading: {row[1]!r}")
            row[1] = joined
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs)
