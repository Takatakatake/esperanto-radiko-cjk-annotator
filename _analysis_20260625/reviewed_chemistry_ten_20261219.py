"""Three root decisions and four carbon-chain readings, only in chemistry."""
import json
from pathlib import Path
import re

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
CHEMICAL = SCOPE["chemical_context"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "chemistry-ten-20261219":
    raise ValueError("Unexpected chemistry review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


# Locants are attached to the label and may lose their hyphen in the PEJVO
# key. Match both the spelling AND its old carbon-chain display. This excludes
# e.g. et (small), heks (six), met (put), kiras, si and independent etil.
_PREFIX = re.compile(r"(?:(\d+(?:,\d+)*)-?)?(met|et|prop|heks)$", re.I)


def _display(spelling, label, source=None):
    match = _PREFIX.fullmatch(spelling)
    if not match:
        return label
    stem = match[2].lower()
    prefix = match[1] + "-" if match[1] else ""
    value = CHEMICAL[stem]
    if label != prefix + value[0]:
        return label
    if source is not None and stem == "met":
        # met/ (the chemical prefix) once leaked into the general fallback
        # "met" and its conjugations. Restore the ordinary reading there.
        key = source.strip().lower()
        if key != "metan" and re.fullmatch(r"met(?:i|as|is|os|us|u|[oa]j?n?|e)?", key):
            return SCOPE["retained"]["met"]
        if not any(s in key for s in ("metan", "metil", "metoksi")):
            return label
    return prefix + value


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for pairs in result.values():
        for pair in pairs:
            pair[1] = _display(*pair)
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for rows in result.values():
        for row in rows:
            if not any(c in row[1] for c in "甲乙丙己"):
                continue

            def update(match):
                spelling = migration.BREAK.sub("", match[2])
                label = _display(spelling, match[1], row[0])
                if label == match[1]:
                    return match[0]
                return formatter(spelling, label, migration.FORMAT, widths)

            row[1] = migration.RUBY.sub(update, row[1])
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs)
