"""Use the intended readings for the reviewed words, preserving separate roots."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import atomic_bytes, load_formatter, RUBY, BREAK

FORMAT = "HTML格式_Ruby文字_大小调整"
LANGUAGES = ("JA", "ZH", "KO")
# Add the readings only at these exact approved stems. Keep the original
# meanings of endos, kop(i), ot, fon(i), and all ordinary examples.
MARKED = {
    "stereofoni": ("立体音響", "立体声", "입체음향"),
    "stereofon": ("立体音", "立体声", "입체음"),
    "radiofoni": ("ラジオ放送", "无线电广播", "라디오방송"),
    "radiofon": ("無線音声", "无线语音", "무선 음성"),
    "endoskopi": ("内視鏡検査", "内镜检查", "내시경 검사"),
    "mikroskopi": ("顕微鏡検査", "显微镜检查", "현미경 검사"),
    "endoskop": ("内視鏡", "内镜", "내시경"),
    "otoskopi": ("耳鏡検査", "耳镜检查", "이경 검사"),
    "otoskop": ("耳鏡", "耳镜", "이경"),
}


def forms(stem):
    return stem, stem.upper(), stem.capitalize()


def update_ruby(payload, lang, formatter, widths):
    index = LANGUAGES.index(lang)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    for i, (stem, gloss) in enumerate(MARKED.items()):
        additions = [[s, formatter(s, gloss[index], FORMAT, widths), f"@92{3*i + j:06d}@"]
                     for j, s in enumerate(forms(stem))]
        reserved = {r[2] for r in additions}
        present = [r for r in local if r[0].lower() == stem or r[2] in reserved]
        if present and present != additions:
            raise ValueError(f"Conflicting {stem} glosses: {present}")
        if not present:
            position = next(j for j, row in enumerate(local) if row[0].lower() in stem)
            local[position:position] = additions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flag = parser.add_mutually_exclusive_group(required=True)
    flag.add_argument("--check", action="store_true")
    flag.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for lang in LANGUAGES:
        path = root / f"Esperanto-Kanji-Ruby-{lang}" / "app_data/置換リスト_ルビ.json"
        before = path.read_bytes()
        obj = json.loads(before)
        update_ruby(obj, lang, *load_formatter(path.parents[1]))
        rendered = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        if rendered != before:
            if args.check:
                raise ValueError(f"Stale glossary in {path}")
            atomic_bytes(path, rendered)
        del obj, rendered, before


if __name__ == "__main__":
    main()
