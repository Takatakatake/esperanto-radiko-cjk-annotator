"""Update eight current readings while preserving ordinary split words and explicit roots."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "wings-birds-20261218":
    raise ValueError("Unexpected wing and bird review")

# Exact ordinary word boundaries. Do not change plan/o, delt/o or separated
# @mono@@plan@, @bi@@plan@ and @delt@@oid@ tokens.
SPLITS = {
    "mono/plan": ("plan", "划", "翼"),
    "bi/plan": ("plan", "划", "翼"),
    "delt/oid": ("delt", "三角洲", "三角"),
}
FORMS = {
    key.replace("/", "") + suffix: (key, replacement)
    for key, replacement in SPLITS.items()
    for suffix in ("", "o", "oj", "on", "ojn")
}


def applicable(assignments, rows):
    # The historical generator omits 71 manually supplied roots including
    # biplan. Keep it absent there and require it in all three app tables.
    if len(rows) == 10412 and "biplan" not in rows:
        return {k: v for k, v in assignments.items() if k != "biplan"}
    return assignments


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=applicable(VALUES, authority))


def migrate_csv(raw, *, assignments=VALUES):
    keys = {line.partition(",")[0] for line in raw.decode("utf-8").splitlines()}
    return migration.migrate_csv(raw, assignments=applicable(assignments, keys))


def contextual_value(label, old, new):
    if label not in (old, new):
        raise ValueError(f"Unexpected split-word display {label!r}, expected {old!r} or {new!r}")
    return new


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for key, (root, old, new) in SPLITS.items():
        if key not in result:
            continue
        if [r for r, _ in result[key]] != key.split("/"):
            raise ValueError(f"Unexpected split for {key}")
        for pair in result[key]:
            if pair[0] == root:
                pair[1] = contextual_value(pair[1], old, new)
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for rows in result.values():
        for row in rows:
            form = row[0].strip().lower()
            if form not in FORMS:
                continue
            key, (root, old, new) = FORMS[form]
            rubies = list(migration.RUBY.finditer(row[1]))
            spellings = [migration.BREAK.sub("", m[2]) for m in rubies]
            if [s.lower() for s in spellings] != key.split("/"):
                continue  # Whole-root @ entries were handled above.
            index = key.split("/").index(root)
            match = rubies[index]
            value = contextual_value(match[1], old, new)
            if value != match[1]:
                ruby = formatter(spellings[index], value, migration.FORMAT, widths)
                row[1] = row[1][:match.start()] + ruby + row[1][match.end():]
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, csv_transform=migrate_csv,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)
