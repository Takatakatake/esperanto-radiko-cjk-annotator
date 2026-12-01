"""Match the Japanese and Korean pumili glosses to PIV Pinus pumilio (syn. Pinus mugo)."""
import argparse
import csv
import gc
import json
from pathlib import Path

from reviewed_fraj_annotations import CSV_LANG
from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
GLOSSES = {
    'JA': ('ハイマツ', 'ムゴマツ'),
    'KO': ('눈잣나무', '무고소나무'),
}
FORMAT = 'HTML格式_Ruby文字_大小调整'


def plant_gloss(spelling, gloss, language):
    if spelling not in ('pumili', 'Pumili', 'PUMILI'):
        return gloss
    former, current = GLOSSES[language.upper()]
    if gloss not in (former, current):
        raise ValueError(f'Unreviewed {language} annotation for {spelling}: {gloss!r}')
    return current


def migrate_word_annotations(words, language):
    return {
        word: [[root, plant_gloss(root, value, language)] for root, value in parts]
        for word, parts in words.items()
    }


def update_csv(raw, language):
    lines = []
    found = 0
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body = line.rstrip('\r\n')
        row = next(csv.reader([body]), [])
        if row and row[0] == 'pumili':
            found += 1
            root, gloss = row
            if body != ','.join(row):
                raise ValueError('Unexpected quoting of the pumili root row')
            line = root + ',' + plant_gloss(root, gloss, language) + line[len(body):]
        lines.append(line)
    if found != 1:
        raise ValueError(f'Expected one pumili annotation, found {found}')
    return ''.join(lines).encode('utf-8')


def update_payload(payload, language, formatter, widths):
    def convert(match):
        spelling = BREAK.sub('', match[1])
        gloss = BREAK.sub('', match[2])
        updated = plant_gloss(spelling, gloss, language)
        if updated == gloss:
            return match[0]
        return formatter(spelling, updated, FORMAT, widths)

    for rows in payload.values():
        for row in rows:
            if 'pumili' in row[1].lower():
                row[1] = RUBY.sub(convert, row[1])
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write', action='store_true')
    action.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    files = []
    root = HERE.parent
    def replace(path, raw):
        old = path.read_bytes()
        changed = raw != old
        files.append({'path': path.relative_to(root).as_posix(), 'changed': changed})
        if changed:
            if args.check:
                raise ValueError(f'Stale pumili annotation: {path}')
            atomic_bytes(path, raw)
    for csv_name, language in CSV_LANG.items():
        if language not in GLOSSES:
            continue
        app = root / f'Esperanto-Kanji-Ruby-{language}'
        data = app / 'app_data'
        formatter, widths = load_formatter(app)
        path = data / '置換リスト_ルビ.json'
        payload = json.loads(path.read_bytes())
        replace(path, json.dumps(update_payload(payload, language, formatter, widths), ensure_ascii=False).encode())
        del payload
        gc.collect()
        for path in (HERE / 'out' / f'word_anno_{language.lower()}.json', data / 'word_anno.json'):
            words = migrate_word_annotations(json.loads(path.read_bytes()), language)
            replace(path, json.dumps(words, ensure_ascii=False).encode())
        for path in (HERE / 'out' / f'anno_root_{language.lower()}.csv', data / csv_name):
            replace(path, update_csv(path.read_bytes(), language))
    if args.report:
        args.report.write_text(json.dumps({'files': files}, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()

