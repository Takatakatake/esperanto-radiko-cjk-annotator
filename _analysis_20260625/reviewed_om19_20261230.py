"""Nineteen approved spellings with case-preserving component inheritance."""
import json
import re
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if (SCOPE["schema_version"] != 1 or SCOPE["version"] != "om19-20261230"
        or set(VALUES) != {
            'ornitorink', 'sialogen', 'endosmoz', 'citrat', 'eŭroparlament', 'provincialism',
            'adenom', 'angiom', 'epiteliom', 'fibrom', 'granulom', 'kondrom', 'lipom',
            'melanom', 'miom', 'neŭrom', 'ostom', 'papilom', 'teratom'}):
    raise ValueError("Unexpected component review scope")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw):
    return migration.migrate_csv(raw, assignments=VALUES)


_COMPONENTS = {
    ("end", "内"): "内ᴱᴰ", ("rink", "嘴"): "嘴ᴿ", ("citr", "柑"): "柑ᶜᴵ",
    ("sial", "唾"): "唾ˢᴵ", ("om", "瘤"): "瘤ᴼᴹ",
}
_DERIVATIVES = {"granulomoz", "papilomoz", "limfangiom"}


def display(word, spelling, value, assignments):
    root = migration.normalize_root(spelling)
    if (root, value) in _COMPONENTS:
        return _COMPONENTS[root, value]
    if (root, value) == ("om", "om") and word.replace("/", "") in _DERIVATIVES:
        return "瘤ᴼᴹ"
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

        result = migration.RUBY.sub(replace, row[1])
        # Only these medical spellings contain an uncovered, literal om.
        # Match after the first root and outside tags, never ohms or an
        # already formatted reading. Keep the original root boundaries.
        if row[0].lower().strip() in _DERIVATIVES and "瘤ᴼᴹ" not in result:
            result, count = re.subn(
                r"(?i)(?:(?<=</ruby>)|(?<=papil))om(?=<ruby>| *$)",
                lambda m: formatter(m[0], "瘤ᴼᴹ", migration.FORMAT, widths), result)
            if count != 1:
                raise ValueError("Missing medical om in " + row[0])
        return [row[0], result, *row[2:]]
    return {key: [update(row) for row in rows] for key, rows in payload.items()}


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)
