"""Ensure bonazi and the alternate tetra reading coexist with numeric tetra-."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
CURRENT = {
    "bonazi": "野鸡", "tetra": "野鸡ᵀ", "poliplektr": "野鸡ᴾ", "tetraon": "鸟ᵀᵀ",
    "fortunel": "柑ᶠ", "manihot": "薯ᴹᴴ", "petrol": "岩ᴾ油",
    "trigonometri": "三角ᵀᴿ测ᴹᵀ", "ideologi": "意学ᴸᴳ", "trigon": "三角ᵀᴿ",
    "paleolitik": "古ᴾ石ᴸᵀ纪", "epipaleolitik": "后ᴱ古ᴾ石ᴸᵀ纪",
    "mezolitik": "中石ᴸᵀ纪", "neolitik": "新ᴺᴱ石ᴸᵀ纪",
}


def subset(payload, section):
    rows, = (v for k, v in payload.items() if section in k)
    return [(r, RUBY.sub(r"\1", text), key) for r, text, key in rows
            if r.strip().lower().startswith(tuple(CURRENT))]


class GrouseTests(unittest.TestCase):
    def test_current_and_legacy(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            spec = importlib.util.spec_from_file_location(
                f"grouse_{lang}", app / "esp_text_replacement_module.py")
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            with (app / "app_data/世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                table = dict(csv.reader(f))
            self.assertEqual({k: table[k] for k in CURRENT}, CURRENT)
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
                            text, [], local, [], rules, [], "替换后文字列のみ(仅)保留(简单替换)",
                            reviewed_local_decompositions=True, assignment_edition=edition).strip()

                    if edition == "legacy":
                        self.assertEqual(convert("bonazio tetrao @tetra@o"), "鸟ᴮᶻo 野鸡o 四ᵀᴬo")
                        continue
                    for suffix in ("o", "on", "oj", "ojn"):
                        for root, new in CURRENT.items():
                            self.assertEqual(convert(f"@{root}@{suffix}"), new + suffix, root)
                        for stem in ("bonazi", "tetra", "tetraon", "poliplektr"):
                            self.assertEqual(convert(stem + suffix), CURRENT[stem] + suffix, stem)
                    self.assertEqual(convert("@tetra@ @tetraon@ @tetrao@ @tetraoj@"),
                                     "四ᵀᴬ 鸟ᵀᵀ 野鸡ᵀo 野鸡ᵀoj")
                    self.assertEqual(convert("tetra tetragramo tetramero"),
                                     "四ᵀᴬ 四ᵀᴬ字ᴳᴹo 四ᵀᴬ链节o")
                    self.assertEqual(convert("mezolitika @mezolitik@a"), "中o石ᴸᵀ纪a 中石ᴸᵀ纪a")
                    self.assertEqual(convert("ideologio trigonometrio"), "意o学ᴸᴳo 三角ᵀᴿo测ᴹᵀo")


if __name__ == "__main__":
    unittest.main()
