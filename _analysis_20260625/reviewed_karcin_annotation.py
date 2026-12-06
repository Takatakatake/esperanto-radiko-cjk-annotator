"""Generate the edition-specific Japanese annotations for karcin and marked tine."""
import argparse
import csv
import gzip
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter
from reviewed_izo_meta_leucin_annotations import transform as edition_headwords

HERE = Path(__file__).resolve().parent
CURRENT = "ミドリガニの仲間"
LEGACY = "イソガニ属"
TINE_GLOSSES = {"current": "[虫]イガ", "legacy": "[虫]衣魚"}
LOCAL = "局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"
FORMAT = "HTML格式_Ruby文字_大小调整"
ROOT_CSV = "エスペラント語根-日本語訳ルビ対応リスト.csv"


def checked_gloss(value, wanted):
    if value not in (LEGACY, CURRENT):
        raise ValueError(f"Unexpected Japanese karcin gloss: {value!r}")
    return wanted


def root_csv(raw, wanted, tine_gloss=None):
    result = []
    count = 0
    tine_count = 0
    for line in raw.decode("utf-8").splitlines(keepends=True):
        body = line.rstrip("\r\n")
        fields = next(csv.reader([body]), [])
        if tine_gloss and fields and fields[0] == "tine":
            if len(fields) != 2 or fields[1] not in TINE_GLOSSES.values():
                raise ValueError(f"Unexpected marked tine annotation: {fields!r}")
            line = "tine," + tine_gloss + line[len(body):]
            tine_count += 1
        if fields and fields[0].removeprefix("\ufeff") == "karcin":
            count += 1
            root, gloss = fields
            if body != ",".join(fields):
                raise ValueError("Unexpected quoting of the karcin root row")
            line = root + "," + checked_gloss(gloss, wanted) + line[len(body):]
        result.append(line)
    if count != 1:
        raise ValueError(f"Expected one karcin root row, found {count}")
    if tine_gloss and tine_count != 1:
        raise ValueError(f"Expected one tine root row, found {tine_count}")
    return "".join(result).encode("utf-8")


def annotations(raw, wanted):
    words = json.loads(raw)
    count = 0
    for parts in words.values():
        for part in parts:
            if part[0].lower() == "karcin":
                part[1] = checked_gloss(part[1], wanted)
                count += 1
    if not count:
        raise ValueError("Missing karcin word annotation")
    return json.dumps(words, ensure_ascii=False).encode("utf-8")


def ruby_rules(raw, wanted, formatter, widths, tine_gloss):
    payload = json.loads(raw)
    count = 0

    def convert(match):
        nonlocal count
        spelling = BREAK.sub("", match[1])
        if spelling.lower() != "karcin":
            return match[0]
        gloss = checked_gloss(BREAK.sub("", match[2]), wanted)
        count += 1
        return formatter(spelling, gloss, FORMAT, widths)

    for rules in payload.values():
        for row in rules:
            if "karcin" in row[1].lower():
                row[1] = RUBY.sub(convert, row[1])
    # Only the marked-root table inherited the silverfish gloss. Ordinary forms
    # use the word dictionary's correct untagged イガ.
    marked_spellings = []
    for row in payload[LOCAL]:
        spelling = row[0]
        if spelling.lower() == "tine":
            match = RUBY.fullmatch(row[1])
            if (not match or match[1] != spelling
                    or BREAK.sub("", match[2]) not in (*TINE_GLOSSES.values(), "イガ")):
                raise ValueError(f"Unexpected localized tine rule: {row!r}")
            row[1] = formatter(spelling, tine_gloss, FORMAT, widths)
            marked_spellings.append(spelling)
    if sorted(marked_spellings) != ["TINE", "Tine", "tine"]:
        raise ValueError(f"Unexpected localized tine spellings: {marked_spellings}")
    if not count:
        raise ValueError("Missing karcin ruby rule")
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def save(path, raw, write):
    existing = path.read_bytes() if path.is_file() else None
    if path.suffix == ".gz":
        if existing is not None and existing[4:8] == bytes(4) and gzip.decompress(existing) == raw:
            return
        raw = gzip.compress(raw, compresslevel=9, mtime=0)
    elif existing == raw:
        return
    if not write:
        raise ValueError(f"Stale Japanese karcin annotation: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_bytes(path, raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    app = HERE.parent / "Esperanto-Kanji-Ruby-JA"
    data = app / "app_data"
    archive = HERE.parent / "assignment_editions" / "legacy" / "JA"
    formatter, widths = load_formatter(app)
    karcin_gloss = {"current": CURRENT, "legacy": LEGACY}
    for name, converter, legacy_name in (
        (ROOT_CSV, lambda raw, ed: root_csv(raw, karcin_gloss[ed], TINE_GLOSSES[ed]), "ruby.csv"),
        ("word_anno.json", lambda raw, ed: annotations(raw, karcin_gloss[ed]), "word_anno.json.gz"),
        ("置換リスト_ルビ.json", lambda raw, ed: ruby_rules(raw, karcin_gloss[ed], formatter, widths, TINE_GLOSSES[ed]), "ruby.json.gz"),
    ):
        original = (data / name).read_bytes()
        current = converter(original, "current")
        save(data / name, current, args.write)
        # Carry other shared annotation updates through to both editions.
        legacy = edition_headwords(name, converter(current, "legacy"), "legacy", formatter, widths)
        save(archive / legacy_name, legacy, args.write)
    for name, converter in (("anno_root_ja.csv", root_csv), ("word_anno_ja.json", annotations)):
        path = HERE / "out" / name
        save(path, converter(path.read_bytes(), CURRENT), args.write)


if __name__ == "__main__":
    main()

