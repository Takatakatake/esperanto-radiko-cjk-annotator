"""Only exact, delimited noun stems in the current bundled kanji dictionaries."""
import importlib.util
import json
import logging
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
KANJI = "HTML格式_Ruby文字_大小调整_汉字替换"
RUBY = "HTML格式_Ruby文字_大小调整"
EXPECTED = {
    "aden": "腺ᴬ",
    "alo": "草ᴬ",
    "aloj": "合金",
    "anon": "木ᴬ",
    "anten": "触角",
    "antus": "鸟ᴬᴺ",
    "anus": "肛",
    "biplan": "二ᴮ翼",
    "bute": "鹰ᴮ",
    "buton": "扣",
    "cianorit": "青金盐ᴵ",
    "di": "神",
    "eci": "菌ᴱ",
    "eman": "散ᴱ",
    "emu": "鸟ᴱᴹ",
    "era": "代ᴱ",
    "franj": "兄ᶠᴿ女ᴺ",
    "gej": "同性",
    "glicerid": "甘油ᴳᶜ子",
    "gram": "克",
    "ide": "意",
    "idus": "鱼ᴵ",
    "ile": "肠ᴵᴸ",
    "indigozid": "蓝ᴵ糖ᴼ子",
    "kromiat": "金ᴷᴿ盐ᴬ",
    "leŭkoz": "白ᴸᴱ症ᴼ",
    "meningokok": "脑膜菌ᴷᴷ",
    "met": "置",
    "meten": "亚甲ᴹᴺ",
    "metencefal": "后ᴹ脑ᴱ",
    "milion": "百万",
    "morfi": "形ᴹᴵ",
    "naftil": "原油基",
    "nan": "矮",
    "nukleozid": "核ᴺ糖ᴼ子",
    "okt": "八度ᴼᴷ",
    "opi": "鸦片",
    "opon": "反ᴼ",
    "otus": "猫头鹰ᴼ",
    "ozid": "糖ᴼ子",
    "ozon": "臭氧",
    "panj": "父ᴾᴬ女ᴺ",
    "pent": "悔",
    "reformator": "再形员ᴬᵀ",
    "ren": "肾",
    "rutozid": "草ᴿ糖ᴼ子",
    "salikilat": "柳基盐ᴬ",
    "salikozid": "柳糖ᴼ子",
    "sapozid": "皂糖ᴼ子",
    "sinartr": "共ˢ节ᴬᴿ",
    "sinost": "共ˢ骨",
    "tetr": "琴鸡",
    "trop": "喻",
    "uln": "尺",
    "varan": "龙ⱽ",
    "vulkaniz": "硫ⱽ化",
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExplicitNounTests(unittest.TestCase):
    def test_only_exact_roots_in_current_kanji_modes(self):
        logging.disable(logging.WARNING)
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}"
            sys.path.insert(0, str(app))
            try:
                rt = load(app / "esp_text_replacement_module.py", "explicit_" + lang)
                ed = load(app / "esp_assignment_edition.py", "edition_" + lang)
                with tempfile.TemporaryDirectory() as temp:
                    path = Path(temp) / "置換リスト_漢字.json"
                    rules = {ed.GLOBAL: [], ed.LOCAL: [], ed.TWO: []}
                    for i, word in enumerate(EXPECTED):
                        rules[ed.GLOBAL].append([word, f"N{i}", f"${i+10000}$"])
                        rules[ed.LOCAL].append([word, f"L{i}", f"@{i+20000}@"])
                    path.write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
                    global_rules, local, two = ed.load_lists_path(path)
                    self.assertFalse(ed.supports_reviewed_local_decompositions(path))
                    def convert(text, fmt, enabled, edition):
                        output = rt.orchestrate_comprehensive_esperanto_text_replacement(
                            text, [], local, [], global_rules, two, fmt,
                            reviewed_local_decompositions=enabled, assignment_edition=edition)
                        return output.replace("&nbsp;", " ").strip()
                    self.assertEqual(set(EXPECTED), rt._MARKED_NOUN_ROOTS)
                    source = " ◆ ".join(f"@{word}@o" for word in EXPECTED)
                    for enabled, edition, mode in (
                            (False, "current", PURE), (True, "legacy", PURE),
                            (True, "current", RUBY)):
                        check = source
                        if mode == RUBY:
                            # Four reviewed roots now have dedicated whole-stem glosses.
                            check = " ◆ ".join(f"@{word}@o" for word in EXPECTED
                                               if word not in rt._ISOLATED_GLOSSES)
                        self.assertEqual(convert(check, mode, enabled, edition),
                                         convert(check, mode, False, edition))
                    for ending in ("o", "on", "oj", "ojn"):
                        marked = " ◆ ".join(f"@{word}@{ending}" for word in EXPECTED)
                        expected = " ◆ ".join(label + ending for label in EXPECTED.values())
                        self.assertEqual(convert(marked, PURE, True, "current"), expected)
                    kanji = convert(source, KANJI, True, "current")
                    for word, value in EXPECTED.items():
                        self.assertIn(f"<ruby>{value}<rt", kanji)
                    guarded = ("@di@ @di@a @met@i @met@ano @tetr@ozo z@met@o "
                               "@gram@ojnz @okt@obro @met@o@j@ @sistol@o %x @di@o y%")
                    def current(text):
                        return convert(text, PURE, True, "current")
                    # In this synthetic dictionary only the marked chemical
                    # prefix takes its global reading. Ordinary met stays local.
                    idx = list(EXPECTED).index("met")
                    baseline = convert(guarded, PURE, False, "current")
                    self.assertEqual(baseline.count(f"L{idx}ano"), 1)
                    self.assertEqual(current(guarded), baseline.replace(f"L{idx}ano", f"N{idx}ano"))
                    self.assertEqual(current("@met@ano"), current("metano"))
                    for enabled, edition in ((False, "current"), (True, "legacy")):
                        self.assertEqual(convert("@met@ano", PURE, enabled, edition),
                                         f"L{idx}ano")
                    self.assertEqual(current("(@Met@o), @met@ ◆ @met@ojn"),
                                     "(置o), " + current("@met@") + " ◆ 置ojn")
            finally:
                sys.path.pop(0)


if __name__ == "__main__":
    unittest.main()

