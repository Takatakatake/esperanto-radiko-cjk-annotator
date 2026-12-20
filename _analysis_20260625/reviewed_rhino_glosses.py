"""Refresh current corvid glosses and keep explicit gastronom(i) distinct from astronom(i)."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter
from reviewed_goliat_glosses import GLOSSES as SOURCES

HERE = Path(__file__).resolve().parent
APPROVED = json.loads((HERE / "reviewed_rhino_six_20261220.json").read_bytes())["glosses"]
PREVIOUS = {
    "JA": {"perisore": "カケス属", "krakt": "ペリソレウス属"},
    "ZH": {"perisore": "灰噪鸦属", "krakt": "灰噪鸦属"},
    "KO": {"perisore": "어치속", "krakt": "북방어치속"},
}
RUBY_FORMAT = "HTML格式_Ruby文字_大小调整"


def reviewed(lang, root, old):
    note = APPROVED[lang][root]
    if old not in (PREVIOUS[lang].get(root), note):
        raise ValueError(f"Unexpected {lang} {root} gloss {old!r}")
    return note


def update_ruby(obj, lang, formatter, widths):
    for group, rows in obj.items():
        local = "localized_string" in group
        if not local and "final_list" not in group:
            continue
        for row in rows:
            root = row[0].strip().lower()
            if root not in PREVIOUS[lang] and not (
                root in {"krakto", "krakton", "kraktoj", "kraktojn"}
            ):
                continue
            part, = RUBY.finditer(row[1])
            spelling = BREAK.sub("", part[1])
            gloss = reviewed(lang, spelling.lower(), BREAK.sub("", part[2]))
            rendered = formatter(spelling, gloss, RUBY_FORMAT, widths)
            row[1] = row[1][:part.start()] + rendered + row[1][part.end():]
        if not local:
            continue

        # Only explicit roots get the whole-lexeme gloss. Insert the longer
        # words before astr(o)nom(i), preserving every existing placeholder.
        lookup = {row[0]: row for row in rows}
        used = {row[2] for row in rows}
        marker = 0
        for root in ("gastronomi", "gastronom"):
            at = next(i for i, row in enumerate(rows) if row[0] == root[1:])
            for word in (root, root.upper(), root.capitalize()):
                rendered = formatter(word, APPROVED[lang][root], RUBY_FORMAT, widths)
                if word in lookup:
                    lookup[word][1] = rendered
                    continue
                while f"@{marker + 71000}@" in used:
                    marker += 1
                rows.insert(at, [word, rendered, f"@{marker + 71000}@"])
                at += 1
                marker += 1


def update_csv(raw, lang):
    rows = raw.splitlines(keepends=True)
    seen = set()
    for i, row in enumerate(rows):
        body = row.rstrip(b"\r\n")
        word, _, value = body.decode("utf8").partition(",")
        if word in APPROVED[lang]:
            if word in seen:
                raise ValueError(f"Duplicate {word}")
            seen.add(word)
            gloss = reviewed(lang, word, value)
            rows[i] = f"{word},{gloss}".encode("utf8") + row[len(body):]
    for word in APPROVED[lang].keys() - seen:
        if word in PREVIOUS[lang]:
            raise ValueError(f"Missing {word}")
    for word in ("gastronom", "gastronomi"):
        if word not in seen:
            newline = b"\r\n" if b"\r\n" in raw else b"\n"
            if not rows[-1].endswith(b"\n"):
                rows.append(newline)
            rows.append(f"{word},{APPROVED[lang][word]}".encode("utf8") + newline)
    return b"".join(rows)


def update_words(obj, lang):
    for root in APPROVED[lang]:
        pair, = obj.get(root, [[root, None]])
        if pair[0] != root:
            raise ValueError(f"Unexpected {lang} {root} entry {pair}")
        obj[root] = [[root, reviewed(lang, root, pair[1])]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def update(path, result):
        if result != path.read_bytes():
            if args.check:
                raise ValueError(f"Stale glosses in {path}")
            atomic_bytes(path, result)

    def json_bytes(obj):
        return json.dumps(obj, ensure_ascii=False).encode("utf8")

    out = HERE / "out"
    table = out / "_anno_jck_table.json"
    if table.exists():
        notes = json.loads(table.read_bytes())
    for lang, roots in APPROVED.items():
        app = HERE.parent / f"Esperanto-Kanji-Ruby-{lang}"
        data = app / "app_data"
        for path in (data / SOURCES[lang][2], out / f"anno_root_{lang.lower()}.csv"):
            update(path, update_csv(path.read_bytes(), lang))
        for path in (data / "word_anno.json", out / f"word_anno_{lang.lower()}.json"):
            words = json.loads(path.read_bytes())
            update_words(words, lang)
            update(path, json_bytes(words))
        if table.exists():
            for root in roots:
                row = notes.setdefault(root, {})
                row[lang.lower()] = reviewed(lang, root, row.get(lang.lower()))
        path = data / "置換リスト_ルビ.json"
        obj = json.loads(path.read_bytes())
        update_ruby(obj, lang, *load_formatter(app))
        update(path, json_bytes(obj))
        del obj
    if table.exists():
        update(table, json_bytes(notes))
    source = out / "_word_anno_ja_pn.json"
    if source.exists():
        words = json.loads(source.read_bytes())
        update_words(words, "JA")
        update(source, json_bytes(words))


if __name__ == "__main__":
    main()
