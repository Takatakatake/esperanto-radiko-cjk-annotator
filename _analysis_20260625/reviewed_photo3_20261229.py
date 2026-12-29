"""Inherit photography and bird components, leaving lexical boundaries intact."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import BREAK, RUBY

SCOPE_PATH = Path(__file__).with_suffix('.json')
VALUES = json.loads(SCOPE_PATH.read_bytes())['assignments']


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)

    def neo(match):
        spelling = BREAK.sub('', match[2])
        if spelling.lower() == 'ne' and match[1] == '新':
            return formatter(spelling, '新ᴺᴱ', migration.FORMAT, widths)
        return match[0]

    # ne/ornit uses the combining form neo-, not the particle ne.
    for group, rows in result.items():
        if 'replacements_final_list' in group:
            for row in rows:
                if row[0].strip().lower() == 'neornit':
                    row[1] = RUBY.sub(neo, row[1])
    return result


def in_scope(keys, assignments):
    # neornit is one of 71 independent roots in the manual app extension.
    # Do not add it to the generated base, which already uses ne/ornit.
    keys = set(keys)
    if ('neornit' in keys) != ('mikroskopi' in keys):
        raise ValueError('Incomplete manual app extension')
    return {k: v for k, v in assignments.items() if k != 'neornit' or k in keys}


def migrate_csv(raw, *, assignments=VALUES):
    keys = (line.split(',', 1)[0] for line in raw.decode('utf-8-sig').splitlines())
    return migration.migrate_csv(raw, assignments=in_scope(keys, assignments))


def migrate_root_map(authority, *, assignments=VALUES):
    return migration.migrate_root_map(authority, assignments=in_scope(authority, assignments))


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for word, pairs in result.items():
        if word.lower() == 'ne/ornit':
            for part in pairs:
                if part[0].lower() == 'ne' and part[1] == '新':
                    part[1] = '新ᴺᴱ'
    return result


if __name__ == '__main__':
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs,
                   csv_transform=migrate_csv)
