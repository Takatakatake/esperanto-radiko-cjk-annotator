"""Check the two labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_wing2_20270103.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "wing2_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    return rt


def convert(app, rt, inputs, fmt):
    fname = "置換リスト_ルビ.json" if fmt == GLOSS else "置換リスト_漢字.json"
    payload = json.loads((app / "app_data" / fname).read_bytes())

    def section(name):
        rows, = (v for k, v in payload.items() if name in k)
        if fmt == PURE:
            for row in rows:
                row[1] = TAG.sub(r"\1", row[1])
        return rows

    output = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), fmt, reviewed_local_decompositions=True,
        assignment_edition="current")
    del payload
    gc.collect()
    return dict(zip(inputs, output.splitlines(), strict=True))



class ApprovedReadings(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(APPROVED, {'apterig': '无ᴬ翅ᴾᴳ', 'narval': '一角鲸'})
        words = {
            'apterigoformaj': '无ᴬ翅ᴾᴳo形aj', 'apterigo-formo': '无ᴬ翅ᴾᴳo-形o',
            '%apterigon%': 'apterigon', '%narvalo%': 'narvalo',
            'kivio': '鸟ᴷo', 'baleno': '鲸o', 'orko': '虎鲸o',
        }
        for root, label in {**APPROVED, 'pterig': '翅ᴾᴳ'}.items():
            for end in ('o', 'on', 'oj', 'ojn'):
                words[root + end] = label + end
                words['@' + root + '@' + end] = label + end
                if root in APPROVED:
                    words[root.capitalize() + end] = label + end
                    words[(root + end).upper()] = label + end.upper()
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig", newline="") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), words, PURE)
            for word, expected in words.items():
                self.assertEqual(result[word].strip(), expected, (lang, word))

    def test_current_notes(self):
        notes = {
            'JA': ('キウイ属', 'イッカク', '翼'),
            'ZH': ('鹬鸵属', '独角鲸', '翼'),
            'KO': ('키위속', '일각고래', '날개'),
        }
        for lang, glosses in notes.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            expected = {}
            for root, note in zip(('apterig', 'narval', 'pterig'), glosses):
                for end in ('o', 'on', 'oj', 'ojn'):
                    expected[root + end] = [(root, note)]
                    expected['@' + root + '@' + end] = [(root, note)]
            result = convert(app, load_runtime(app), expected, GLOSS)
            for word, pairs in expected.items():
                actual = [(base, note.replace('<br>', ''))
                          for base, note in TAG.findall(result[word])]
                self.assertEqual(actual, pairs, (lang, word))
