"""Check the four labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_prof4_20270102.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "prof4_runtime", app / "esp_text_replacement_module.py")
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
        self.assertEqual(APPROVED, {'profilakt': '防ᴾᶠ', 'profilaktik': '防ᴾᶠ学ᴵ',
                                    'civiliz': '民ᶜ化', 'generator': '生ᴳᴿ具ᴬ'})
        words = {
            'profilakti': '防ᴾᶠi', 'profilaktiko': '防ᴾᶠ学ᴵo',
            'profilaktika': '防ᴾᶠ学ᴵa', 'civilizi': '民ᶜ化i', 'civilizacio': '民ᶜ化态ᴬo',
            'generatoro': '生ᴳᴿ具ᴬo', 'generatoroj': '生ᴳᴿ具ᴬoj',
            '@profilakt@i': '防ᴾᶠi', '@profilaktik@o': '防ᴾᶠ学ᴵo',
            '@profilakt@@ik@o': '防ᴾᶠ学ᴵo', '@civiliz@i': '民ᶜ化i',
            '@generator@o': '生ᴳᴿ具ᴬo', '%generatoro%': 'generatoro',
            'pedagogio': '教ᴾio', 'BIZONO BIZONAS VIN!': '野牛O 野牛AS 你N!',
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

    def test_current_notes(self):
        notes = {
            'JA': ('教育学', '[筆名]ビゾノ', '[洒落]必要とする', '現在形', 'バイソン'),
            'ZH': ('教育学', '[笔名]Bizono', '[双关]需要', '现在时', '野牛'),
            'KO': ('교육학', '[필명]Bizono', '[말장난]필요로 하다', '현재', '들소'),
        }
        for lang, (field, name, pun, tense, animal) in notes.items():
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            rt = load_runtime(app)
            nouns = ['pedagogi' + end for end in ('o', 'on', 'oj', 'ojn')]
            heading = 'BIZONO BIZONAS VIN!'
            controls = ['pedagogo', 'pedagogi', 'psiko-pedagogio', '@pedagog@io',
                        'BIZONO', 'bizonas', 'BIZONO BIZONAS LIN!', '%' + heading + '%']
            results = convert(app, rt, nouns + [heading] + controls, GLOSS)
            def rubies(word):
                return [(base, note.replace('<br>', '')) for base, note in TAG.findall(results[word])]
            for word in nouns:
                self.assertEqual(rubies(word), [('pedagogi', field)], (lang, word))
            self.assertEqual(rubies(heading)[:3], [('BIZONO', name), ('BIZON', pun), ('AS', tense)])
            self.assertEqual(rubies('BIZONO'), [('BIZON', animal)])
            for key in controls:
                self.assertNotIn(name, results[key])
                self.assertNotIn(pun, results[key])
            self.assertNotIn(field, results['@pedagog@io'])
            self.assertEqual(results['%' + heading + '%'].strip(), heading)
