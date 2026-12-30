"""Update eight approved labels and retain distinct lip and grafi senses."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if (SCOPE["schema_version"] != 1 or SCOPE["version"] != "lip8-20261230"
        or set(VALUES) != {'lingvistik', 'lipoliz', 'hipurid', 'kardiografi', 'lipoprotein', 'interlingvistik', 'pirakant', 'lipom'}):
    raise ValueError("Unexpected component review scope")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw):
    return migration.migrate_csv(raw, assignments=VALUES)


def display(word, spelling, value, assignments):
    root = migration.normalize_root(spelling)
    if (root, value) == ("lip", "脂"):
        return "脂ᴸᴵ"
    if (root, value) == ("a lingvistik", "a 学ᴸᴺ"):
        return "a " + assignments["lingvistik"]["after"]
    if (root, value) == ("grafi", "志ᴳ") and word.strip().lower().replace("/", "") == "elektrokardiografi":
        return "记ᴳi"
    return migration.approved_value(spelling, value, allow_preserved_sense=True, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return {word: [[r, display(word, r, v, assignments)] for r, v in pairs] for word, pairs in words.items()}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    def update(row):
        def replace(match):
            spelling = migration.BREAK.sub("", match[2])
            label = display(row[0], spelling, match[1], assignments)
            if label == match[1]:
                return match[0]
            return formatter(spelling, label, migration.FORMAT, widths)
        return [row[0], migration.RUBY.sub(replace, row[1]), *row[2:]]
    return {key: [update(row) for row in rows] for key, rows in payload.items()}


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)
