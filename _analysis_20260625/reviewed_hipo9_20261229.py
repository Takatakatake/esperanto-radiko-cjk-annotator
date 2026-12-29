"""Apply the nine approved display changes, retaining lexical boundaries."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import BREAK, RUBY

SCOPE_PATH = Path(__file__).with_suffix('.json')
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE['assignments']
HORSE_WORDS = set(SCOPE['horse_words'])


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)

    def horse(match):
        spelling = BREAK.sub('', match[2])
        if migration.normalize_root(spelling) == 'hipo' and match[1] == '马':
            return formatter(spelling, '马ᴴ', migration.FORMAT, widths)
        return match[0]

    # The horse meaning is local. Leave 亚, the separate unaccented
    # hipokastano reading and the di/tion/at noun rules intact.
    for group, rows in result.items():
        if 'replacements_final_list' in group:
            for row in rows:
                if migration.normalize_root(row[0].strip()) in HORSE_WORDS:
                    row[1] = RUBY.sub(horse, row[1])
    return result


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_root_map(authority, *, assignments=VALUES):
    return migration.migrate_root_map(authority, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for word, pairs in result.items():
        if migration.normalize_root(word.replace('/', '')) in HORSE_WORDS:
            for part in pairs:
                if migration.normalize_root(part[0]) == 'hipo' and part[1] == '马':
                    part[1] = '马ᴴ'
    return result


if __name__ == '__main__':
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs,
                   csv_transform=migrate_csv)
