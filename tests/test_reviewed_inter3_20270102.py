"""Check the three labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_inter3_20270102.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "inter3_runtime", app / "esp_text_replacement_module.py")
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
        self.assertEqual(APPROVED, {'interpol': '间插ᴾ', 'filantrop': '爱ᶠ人ᴬ', 'filantropi': '爱ᶠ人ᴬi'})
        words = {
            'interpoli': '间插ᴾi', 'interpolas': '间插ᴾas',
            'filantropo': '爱ᶠ人ᴬo', 'filantropio': '爱ᶠ人ᴬio',
            '@interpol@i': '间插ᴾi', '@filantrop@o': '爱ᶠ人ᴬo',
            '@filantropi@o': '爱ᶠ人ᴬio', '%filantropo%': 'filantropo',
            '@eman@i': '散ᴱi', '@opon@i': '反ᴼi', '@pent@i': '悔i',
            '@pent@': '戊', '@pent@ano': '戊ano', '@pent@as': '戊as',
            '@em@an': '倾an', '@op@on': '组on', '%penti%': 'penti',
        }
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig", newline="") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), words, PURE)
            for word, expected in words.items():
                self.assertEqual(result[word].strip(), expected, (lang, word))
