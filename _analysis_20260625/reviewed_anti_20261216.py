"""Use 反 only in the two reviewed readings ant/heli and anti/strof."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "anti-20261216":
    raise ValueError("Unexpected anti review")

# antheli belongs to the later manual CSV additions. It is not in the
# historical root table. Never insert a row into either authority.
def _available(assignments, roots):
    if "antheli" not in roots:
        return {k: v for k, v in assignments.items() if k != "antheli"}
    return assignments


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=_available(VALUES, authority))


def migrate_csv(raw, *, assignments=VALUES):
    roots = {line.split(",", 1)[0] for line in raw.decode("utf-8-sig").splitlines()}
    return migration.migrate_csv(raw, assignments=_available(assignments, roots))


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = migration.migrate_word_pairs(words, assignments=assignments)
    for key, pairs in SCOPE["word_overrides"].items():
        if updated.get(key) not in (pairs["before"], pairs["after"]):
            raise ValueError(f"Unexpected decomposition: {key}")
        updated[key] = [pair.copy() for pair in pairs["after"]]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    updated = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    contexts = {key.replace("/", ""): spec for key, spec in SCOPE["word_overrides"].items()}
    for group, rows in updated.items():
        if "replacements_final_list" not in group:
            continue
        for row in rows:
            spec = contexts.get(row[0].lower())
            if not spec:
                continue
            parts = list(migration.RUBY.finditer(row[1]))
            labels = [migration.BREAK.sub("", m[2]) for m in parts]
            pairs = [[root.lower(), m[1]] for root, m in zip(labels, parts)]
            if pairs == spec["after"]:
                continue
            if pairs != spec["before"]:
                raise ValueError(f"Unexpected segmentation in {row[0]}: {row[1]}")
            reading = formatter(labels[0], spec["after"][0][1], migration.FORMAT, widths)
            row[1] = row[1][:parts[0].start()] + reading + row[1][parts[0].end():]
    return updated


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, csv_transform=migrate_csv,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)
