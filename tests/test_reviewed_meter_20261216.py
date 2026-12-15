"""Measure in 计ᴹ or 计ᴹᵀ, retaining 米 for metres and 计 for statistics."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"
CANON = {
    "metr": "米", "kilometr": "千ᴷᴵ米", "centimetr": "厘米", "mikrometr": "微米",
    "statistik": "计", "mezur": "测", "simetri": "称ˢ", "termometr": "热ᵀ计ᴹ",
    "metri": "计ᴹᵀ", "termometri": "热ᵀ计ᴹᵀ", "trigonometri": "三角ᵀᴿ计ᴹᵀ",
    "izometr": "等ᴵ计ᴹ", "izometri": "等ᴵ计ᴹᵀ", "geometr": "地ᴳ计ᴹ",
    "geometri": "地ᴳ计ᴹᵀ", "diametr": "通ᴰ计ᴹ", "perimetr": "围ᴾ计ᴹ",
    "metrologi": "计ᴹ学ᴸᴳ", "tensimetr": "压ᵀ计ᴹ", "tensimetri": "压ᵀ计ᴹᵀ",
    "tensiometr": "压ᵀ计ᴹᵀᴼ", "kolormetri": "色计ᴹᵀ", "kolorometri": "色计ᴹᵀᴷᴼ",
}
FORMS = {
    "termometro": "热ᵀo计ᴹo", "termometrio": "热ᵀo计ᴹᵀo",
    "trigonometrio": "三角ᵀᴿo计ᴹᵀo", "metrologio": "计ᴹo学ᴸᴳo",
    "@term@o@metr@ojn": "热ᵀo计ᴹojn", "@metr@o@logi@o": "计ᴹo学ᴸᴳo",
    "@geo@@metr@o": "地ᴳ计ᴹo", "@izo@@metr@a": "等ᴵ计ᴹa",
    "@dia@@metr@o": "通ᴰ计ᴹo", "@peri@@metr@o": "围ᴾ计ᴹo",
    "@kilo@@metr@o": "千ᴷᴵ米o", "@centi@@metr@o": "厘米o",
    "@metr@o @term@o@metr@o @metr@o": "米o 热ᵀo计ᴹo 米o",
    "metriajn Metriajn METRIAJN": "计ᴹᵀajn 计ᴹᵀajn 计ᴹᵀAJN",
    "%metriajn%": "metriajn",
    "%@term@o@metr@o%": "@term@o@metr@o",
}


def subset(payload, section):
    rows, = (v for k, v in payload.items() if section in k)
    return [(r, RUBY.sub(r"\1", text), key) for r, text, key in rows
            if "metr" in r.lower() or r.lower() in CANON
            or r.lower() in {"term", "kilo", "centi", "triajn"}]


class MeasurementTests(unittest.TestCase):
    def test_senses_and_markers(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            spec = importlib.util.spec_from_file_location(
                "meter_" + lang, app / "esp_text_replacement_module.py")
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            with (app / "app_data/世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                table = dict(csv.reader(f))
            self.assertEqual({k: table[k] for k in CANON}, CANON)
            self.assertEqual(len([k for k in table if k.endswith("metri") and "计ᴹᵀ" in table[k]]), 41)
            for edition in ("current", "legacy"):
                with self.subTest(language=lang, edition=edition):
                    if edition == "current":
                        payload = json.loads((app / "app_data/置換リスト_漢字.json").read_bytes())
                    else:
                        with gzip.open(ROOT / "assignment_editions/legacy" / lang / "kanji.json.gz") as f:
                            payload = json.load(f)
                    local = subset(payload, "localized_string")
                    rules = subset(payload, "final_list")
                    del payload

                    def convert(text):
                        return rt.orchestrate_comprehensive_esperanto_text_replacement(
                            text, [], local, [], rules, [], PURE,
                            reviewed_local_decompositions=True, assignment_edition=edition).strip()

                    if edition == "legacy":
                        self.assertEqual(convert("termometrio @metri@o @term@o@metr@o"),
                                         "热ᵀo测ᴹᵀo 测ᴹᵀo 热ᵀo米o")
                        continue
                    for key, value in table.items():
                        if key in CANON or (key.endswith("metri") and "计ᴹᵀ" in value):
                            self.assertEqual(convert(f"@{key}@o"), value + "o", key)
                    for word, expected in FORMS.items():
                        self.assertEqual(convert(word), expected, word)


if __name__ == "__main__":
    unittest.main()
