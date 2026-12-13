"""Preserve ordinary segmentation, legacy values, and deliberate @ boundaries."""
import csv
import gzip
import importlib.util
import json
import logging
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CURRENT = {"latir": "豆ᴸᵀ", "polikromi": "多ᴾ色ᴷᴵ", "feminism": "女ᶠᴱ主义",
           "marki": "边区", "astronomi": "星ᴬ学ᴺ", "oniks": "玉ᴼ", "lukt": "斗"}
LEGACY = {"latir": "香豌豆", "polikromi": "彩ᴾ", "feminism": "女ᶠ",
          "marki": "疆", "astronomi": "天ᴬ", "oniks": "玛瑙", "lukt": "搏"}
PATTERN = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"
KANJI = "HTML格式_Ruby文字_大小调整_汉字替换"


def rules(payload, part, keys):
    rows, = (v for k, v in payload.items() if part in k)
    return [row for row in rows if row[0] in keys]


class LatirTests(unittest.TestCase):
    def test_approved_roots_and_exact_boundaries(self):
        logging.disable(logging.WARNING)
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            spec = importlib.util.spec_from_file_location(
                f"latir_{lang}", app / "esp_text_replacement_module.py")
            rt = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rt)
            data = app / "app_data"
            with (data / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                table = dict(csv.reader(f))
            expected = {**CURRENT, "trikromi": "三色ᴷᴵ", "kromi": "金ᴷᴿ", "nomi": "学ᴺ",
                        "fab": "豆", "legumen": "豆ᴸ", "gem": "玉", "jasp": "玉ᴶˢ"}
            self.assertEqual({r: table[r] for r in expected}, expected)
            for edition, values in (("current", CURRENT), ("legacy", LEGACY)):
                with self.subTest(language=lang, edition=edition):
                    if edition == "current":
                        payload = json.loads((data / "置換リスト_漢字.json").read_bytes())
                    else:
                        path = ROOT / "assignment_editions/legacy" / lang / "kanji.json.gz"
                        with gzip.open(path, "rt", encoding="utf8") as source:
                            payload = json.load(source)
                    keys = set(values) | {"trikromi", "TRIKROMI", "tri", "TRI", "kromi", "KROMI", "markio"}
                    local = rules(payload, "localized_string", keys)
                    main = rules(payload, "final_list", keys)
                    del payload
                    self.assertEqual(
                        {r: PATTERN.findall(v.replace("<br>", "")) for r, v, _ in local if r in values},
                        {r: [(value, r)] for r, value in values.items()})
                    source = ("trikromio @trikromi@o @trikromio@ @trikromiojn@ @TRIKROMIA@ "
                              "@tri@@kromi@o @kromi@o marki markio @marki@o %Markio% "
                              "astronomio @astronomi@o")
                    colour = "三色ᴷᴵ" if edition == "current" else "三金ᴷᴿ"
                    expected_words = (f"三色ᴷᴵo {colour}o {colour}o {colour}ojn {colour}A "
                                      f"三金ᴷᴿo 金ᴷᴿo 标ᴹi {values['marki']}o {values['marki']}o "
                                      f"Markio 星ᴬo学ᴺo {values['astronomi']}o")
                    for fmt in (KANJI, PURE):
                        def adapt(rows):
                            if fmt == KANJI:
                                return rows
                            return [[r, PATTERN.sub(r"\1", v), p] for r, v, p in rows]
                        result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                            source, [], adapt(local), [], adapt(main), [], fmt,
                            reviewed_local_decompositions=True, assignment_edition=edition)
                        visible = PATTERN.sub(r"\1", result).replace("&nbsp;", " ").strip()
                        self.assertEqual(visible, expected_words)
                        if fmt == KANJI:
                            self.assertEqual([r for _, r in PATTERN.findall(result.replace("<br>", ""))][:8],
                                             ["tri", "kromi"] * 4)
                    custom = rt.orchestrate_comprehensive_esperanto_text_replacement(
                        "@trikromi@o", [], [["trikromi", "USER", "@1@"]], [], [], [], PURE,
                        reviewed_local_decompositions=False, assignment_edition="current")
                    self.assertEqual(custom.strip(), "USERo")


if __name__ == "__main__":
    unittest.main()
