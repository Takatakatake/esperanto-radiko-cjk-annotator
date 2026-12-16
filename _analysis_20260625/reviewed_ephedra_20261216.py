"""Approved root labels, explicit ikon and the efedr/in contextual identifier."""
from functools import partial
import json
from pathlib import Path
import re

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "ephedra-20261216":
    raise ValueError("Unexpected ephedra review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
_CONTEXT = re.compile(r"(?:pseŭdo)?efedrin(?:[oa]j?n?|e)?", re.I)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for word, pairs in result.items():
        if word.lower() not in ("efedr/in", "pseŭdo/efedr/in"):
            continue
        if [p[0].lower() for p in pairs[-2:]] != ["efedr", "in"]:
            raise ValueError(f"Unexpected ephedrine decomposition: {word}")
        if pairs[-1][1] not in ("in", "女", "碱ᴵ"):
            raise ValueError(f"Unexpected chemical suffix: {pairs[-1]}")
        pairs[-1][1] = "碱ᴵ"
    # This one multiword entry retains the original PEJVO pair boundary.
    for pair in result.get("lud/i komedi", []):
        if pair[0] == "i komedi":
            pair[1] = "i " + migration.approved_value("komedi", pair[1][2:], assignments=assignments)
    return result


def _contextual_in(value, formatter, widths):
    for match in migration.RUBY.finditer(value):
        if migration.BREAK.sub("", match[2]).lower() != "efedr":
            continue
        tail = value[match.end():]
        suffix = migration.RUBY.match(tail)
        if suffix and migration.BREAK.sub("", suffix[2]).lower() == "in":
            if suffix[1] == "碱ᴵ":
                return value
            if suffix[1] != "女":
                raise ValueError(f"Unexpected in rendering: {tail}")
            spelling = migration.BREAK.sub("", suffix[2])
            end = suffix.end()
        elif tail[:2].lower() == "in":
            spelling, end = tail[:2], 2
        else:
            raise ValueError(f"Missing chemical in: {value}")
        return value[:match.end()] + formatter(spelling, "碱ᴵ", migration.FORMAT, widths) + tail[end:]
    # A single efedrin token is an independent assignment, never efedr/in.
    return value


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in result.items():
        for row in rows:
            # Keep ordinary ik/on distinct from an explicit @ikon@ stem.
            if "localized_string" in group and row[0].lower() == "ikon":
                row[1] = formatter(row[0], assignments["ikon"]["after"], migration.FORMAT, widths)
            if _CONTEXT.fullmatch(row[0].strip()):
                row[1] = _contextual_in(row[1], formatter, widths)
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)
