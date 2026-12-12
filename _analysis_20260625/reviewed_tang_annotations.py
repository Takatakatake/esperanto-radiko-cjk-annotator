"""Clarify tang in the current Japanese reference and the four ordinary tango forms."""
import argparse
import json
from pathlib import Path
import re

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter
from reviewed_tang_twelve_20261212 import NOUNS, SCOPE

HERE = Path(__file__).resolve().parent
SHIP = {"JA": "縦揺れ", "ZH": "纵摇", "KO": "피칭"}
DANCE = {"JA": "タンゴ", "ZH": "探戈", "KO": "탱고"}
BOTH = SCOPE["annotations_ja"]["tang"]
HEADWORD = re.compile(r"tang(?:i|as|is|os|us|u)?")


def update_payload(obj, formatter, widths, lang):
    for group, rows in obj.items():
        ordinary = "replacements_final_list" in group
        for row in rows:
            head = row[0].strip().lower()
            if ordinary and head in NOUNS:
                gloss = DANCE[lang]
            elif lang == "JA" and HEADWORD.fullmatch(head):
                gloss = BOTH
            else:
                continue
            # Keep the ending and any separate grammatical annotation intact.
            first = RUBY.search(row[1])
            if first is None or BREAK.sub("", first[1]).lower() != "tang":
                raise ValueError(f"Unexpected tang boundary: {row!r}")
            if BREAK.sub("", first[2]) not in (SHIP[lang], gloss):
                raise ValueError(f"Unexpected tang gloss: {row!r}")
            text = formatter(BREAK.sub("", first[1]), gloss, "HTML格式_Ruby文字_大小调整", widths)
            row[1] = row[1][:first.start()] + text + row[1][first.end():]
    return obj


def update_reference(path, raw):
    if path.suffix == ".csv":
        pattern = re.compile(r"^tang,([^\r\n]+)", re.M)
        data = raw.decode("utf8")
        if pattern.findall(data) not in ([SHIP["JA"]], [BOTH]):
            raise ValueError(f"Unexpected tang CSV: {path}")
        return pattern.sub("tang," + BOTH, data).encode("utf8")
    obj = json.loads(raw)
    if obj["tang"] not in ([["tang", SHIP["JA"]]], [["tang", BOTH]]):
        raise ValueError("Unexpected tang annotation")
    obj["tang"][0][1] = BOTH
    return json.dumps(obj, ensure_ascii=False).encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def store(path, raw, result):
        if raw != result:
            if not args.write:
                raise ValueError(f"Stale gloss: {path}")
            atomic_bytes(path, result)

    for lang in SHIP:
        app = HERE.parent / f"Esperanto-Kanji-Ruby-{lang}"
        data = app / "app_data"
        formatter, widths = load_formatter(app)
        path = data / "置換リスト_ルビ.json"
        raw = path.read_bytes()
        payload = update_payload(json.loads(raw), formatter, widths, lang)
        store(path, raw, json.dumps(payload, ensure_ascii=False).encode("utf8"))
        del payload, raw
        if lang == "JA":
            for path in (data / "エスペラント語根-日本語訳ルビ対応リスト.csv", data / "word_anno.json",
                         HERE / "out/anno_root_ja.csv", HERE / "out/word_anno_ja.json"):
                raw = path.read_bytes()
                store(path, raw, update_reference(path, raw))


if __name__ == "__main__":
    main()
