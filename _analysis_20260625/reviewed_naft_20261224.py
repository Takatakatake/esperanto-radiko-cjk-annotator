"""Use the chemistry label 基ᴵ in naft/il, retaining its two underlying roots."""
import json
import re
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["version"] != "naft-20261224" or VALUES != {"naftil": {"before": "原油基", "after": "原油基ᴵ"}}:
    raise ValueError("Unexpected naft approval scope")


def migrate_root_map(authority):
    # naftil is in the 71 app-only additions, absent in the base root map.
    if "naftil" not in authority:
        return dict(authority)
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    if not re.search(rb"(?m)^naftil,", raw):
        return raw
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    after = migration.migrate_word_pairs(words, assignments=assignments)
    pair = after.get("naft/il")
    if pair is not None:
        if pair not in ([["naft", "原油"], ["il", "基"]], [["naft", "原油"], ["il", "基ᴵ"]]):
            raise ValueError(f"Unexpected naft/il decomposition {pair!r}")
        pair[1][1] = "基ᴵ"
    return after


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    after = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    # Never relabel il in isolation, including explicit @naft@@il@o.
    for group, rows in after.items():
        if "final_list" not in group:
            continue
        for row in rows:
            if not re.fullmatch(r"naftil(?:oj?n?)?", row[0], re.I):
                continue
            pieces = list(migration.RUBY.finditer(row[1]))
            if len(pieces) == 1 and pieces[0][1] == "原油基ᴵ":
                continue
            if (len(pieces) != 2 or pieces[0][1] != "原油" or pieces[1][1] not in ("基", "基ᴵ")
                    or [m[2].lower() for m in pieces] != ["naft", "il"]):
                raise ValueError(f"Unexpected naphthyl rendering {row!r}")
            il = pieces[1]
            label = formatter(il[2], "基ᴵ", migration.FORMAT, widths)
            row[1] = row[1][:il.start()] + label + row[1][il.end():]
    return after


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs, csv_transform=migrate_csv)
