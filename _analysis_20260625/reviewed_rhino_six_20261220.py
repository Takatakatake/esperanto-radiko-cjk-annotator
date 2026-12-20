"""Apply the six reviewed spellings and render both rhinoceros stems with 犀."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "rhino-six-20261220":
    raise ValueError("Unexpected spelling review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return migration.migrate_word_pairs(words, assignments=assignments)


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    # Do not alter the learner dictionary, individual rin/angul readings or
    # the explicit local roots. Keep the ed annotation verbatim for the family.
    for name, rows in result.items():
        if "replacements_final_list" not in name:
            continue
        for row in rows:
            stem = row[0]
            if stem.lower() not in {"rinocer", "rinocered"}:
                continue
            parts = list(migration.RUBY.finditer(row[1]))
            labels = [migration.BREAK.sub("", part[2]).lower() for part in parts]
            family = ["ed"] if stem.lower() == "rinocered" else []
            if labels not in (["rin", "cer"] + family, ["rinocer"] + family):
                raise ValueError(f"Unexpected rhinoceros annotation {row!r}")
            suffix = parts[-1][0] if family else ""
            row[1] = formatter(stem[:7], "犀", migration.FORMAT, widths) + suffix
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload)
