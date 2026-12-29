"""Migrate the seven reviewed roots and the bounded archaea sense of arkeoj."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import BREAK, RUBY

SCOPE_PATH = Path(__file__).with_suffix('.json')
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE['assignments']
ARCHAEA = SCOPE['explicit_senses']['arkeoj']


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)

    def archaea(match):
        spelling = BREAK.sub('', match[2])
        if spelling.lower() == ARCHAEA['root'] and match[1] == ARCHAEA['before']:
            return formatter(spelling, ARCHAEA['after'], migration.FORMAT, widths)
        return match[0]

    # The isolated plural is already disambiguated. Keep the other arke
    # occurrences (ark), local marker rules and all source boundaries intact.
    for group, rows in result.items():
        if 'replacements_final_list' in group:
            for row in rows:
                if row[0].lower() == ' arkeoj ':
                    row[1] = RUBY.sub(archaea, row[1])
    return result


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_root_map(authority, *, assignments=VALUES):
    return migration.migrate_root_map(authority, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return migration.migrate_word_pairs(words, assignments=assignments)


if __name__ == '__main__':
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs,
                   csv_transform=migrate_csv)
