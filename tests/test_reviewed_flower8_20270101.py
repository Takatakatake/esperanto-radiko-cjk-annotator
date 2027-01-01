"""Check the eight labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_flower8_20270101.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plant_hflower8_runtime", app / "esp_text_replacement_module.py")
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
        self.assertEqual(APPROVED, {'graviol': '果ᴳᴿ', 'kladoni': '菌ᴷᴸ', 'plasmopar': '菌ᴾᴸ', 'iksod': '虫ᴵᴷ', 'flebotom': '虫ᶠᴸ', 'eleagn': '木ᴱᴸ', 'hemerokal': '花ᴴ', 'hemerokalid': '花ᴴᴰ'})
        words = {}
        for root, display in APPROVED.items():
            for ending in ("o", "oj", "on", "ojn"):
                for text in (root + ending, "@" + root + "@" + ending):
                    words[text] = display + ending
        words.update({
            "%hemerokalo%": "hemerokalo", "%graviolo%": "graviolo",
            "@inciziv@o": "切ᴵ能ᴵo", "@sporangi@o": "胞子脉ᴬᴺo",
            "pentas": "悔as", "pentis": "悔is", "pentos": "悔os",
            "pentus": "悔us", "pentu": "悔u", "pentano": "戊ano",
            "malnovpola": "反新pola", "polinoj": "pol女oj",
            "areopologo": "面ᴬ组o学家o", "areopologoj": "面ᴬ组o学家oj",
            "Okt 20, 2024": "十月 20, 2024",
            "%pentas%": "pentas", "@pent@as": "戊as",
        })
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig", newline="") as source:
                table = dict(csv.reader(source))
            self.assertEqual({r: table[r] for r in APPROVED}, APPROVED)
            result = convert(app, load_runtime(app), words, PURE)
            for word, expected in words.items():
                self.assertEqual(result[word].strip(), expected, (lang, word))


    def test_senses_and_boundaries(self):
        controls = [
            'penti', "pent", 'pentano', 'pentozo', 'malpentas', 'pentis-foo',
            '2-metilpentano', 'mio', 'mioj', 'la mio', 'Okt 40, 2026', 'Okt',
            'oktano', 'okt', 'oktobro', 'poloo', 'Polo', 'polo', 'Polo ludis',
            'malnovpolaj', 'polinojn', 'Senpolinoj', 'areopologio', 'geologo',
            '%pentas%', '@pentas@', '@pent@as', '@areopologo@', '@polinoj@',
        ]
        samples = [
            'pentas pentis pentos pentus pentu', "ankoraŭ pent' nenia", 'ĉies unuopa mio',
            'malnovpola', 'polinoj', 'ne nomu min ‘Polo’', 'Okt 20, 2024',
            'la 12a (~13a) de okt.', 'areopologo areopologoj areopologon areopologojn',
        ]
        text = "\n".join(samples + controls)
        hoped = ['悔as', '悔is', '悔os', '悔us', '悔u', '悔', '我o',
                 '反新pola', 'pol女oj', 'Polo', '十月', '十月',
                 '面ᴬ组o学家o', '面ᴬ组o学家oj', '面ᴬ组o学家on', '面ᴬ组o学家ojn']
        for lang, october, scholar in (('JA', '１０月', '学者'), ('ZH', '十月', '学者'),
                                        ('KO', '10월', '학자')):
            rt = load_runtime(ROOT / ("Esperanto-Kanji-Ruby-" + lang))
            spans = rt._kyoto_form_spans(text, PURE)
            self.assertEqual(list(spans.values()), hoped)
            notes = rt._kyoto_form_spans(text, GLOSS)
            self.assertEqual(len(notes), 6)
            for mark, body in notes.items():
                self.assertIn(october if mark[1].lower() == 'okt' else scholar, body)
                self.assertEqual(TAG.sub(r"\1", body), mark[1])
                for stem, note in TAG.findall(body):
                    self.assertLessEqual(len(note.replace("<br>", "")), len(stem) * 3)
                    self.assertLessEqual(note.count("<br>"), 2)


if __name__ == "__main__":
    unittest.main()
