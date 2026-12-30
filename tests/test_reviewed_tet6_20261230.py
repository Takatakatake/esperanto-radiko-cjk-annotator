"""Check the six plant labels without changing their source roots or synonyms."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {k: r["after"] for k, r in json.loads(
    (ROOT / "_analysis_20260625/reviewed_tet6_20261230.json").read_bytes())["assignments"].items()}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
GLOSS = "HTML格式_Ruby文字_大小调整"
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def load_runtime(app):
    spec = importlib.util.spec_from_file_location(
        "plant_tet6_runtime", app / "esp_text_replacement_module.py")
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
        self.assertEqual(APPROVED, {'tetragoni': '四ᵀᴬ角ᴳ', 'zantoksil': '黄木ᴷ', 'mangostan': '木ᴹˢ', 'santal': '木ˢᵀ', 'kalitrik': '草ᴷᴷ', 'krokiz': '草ᴷᶻ'})
        words = {}
        for root, display in APPROVED.items():
            for ending in ("o", "oj", "on", "ojn"):
                for text in (root + ending, "@" + root + "@" + ending):
                    words[text] = display + ending
        words.update({
            "%tetragonio%": "tetragonio", "%krokizo%": "krokizo",
            "@cinoglos@o": "草ᶜᴳo", "@kenopodi@o": "草ᴷᴺo",
            "@goni@o": "角ᴳo", "@ksil@o": "木ᴷo",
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


    def test_unmarked_glosses_only(self):
        example = "Fermu trankvile viajn okulojn kaj recitu unu frazon."
        readings = {
            "JA": ("依存する", "指令", "集団", "客観的", "組織する", "主催する", "暗唱する"),
            "ZH": ("依赖", "指令", "集体", "客观", "组织", "主办", "背诵"),
            "KO": ("의존하다", "지침", "집단", "객관적", "조직하다", "주최하다", "암송하다"),
        }
        controls = [
            "recitu", "Recitu la fonton.", "sendependemon", "sendependanima",
            "@sen@@de@@pend@a", "sendependajn", "@objektiv@a", "%organiziĝi%",
            "reorganizanto", "organiziĝu", "organiziĝi-denove", "sendependeco@",
        ]
        for lang, (dep, di, co, ob, org, host, rec) in readings.items():
            rt = load_runtime(ROOT / ("Esperanto-Kanji-Ruby-" + lang))
            expected = {"sendepend" + e: dep for e in (
                "a", "an", "aj", "e", "eca", "ecan", "eco", "econ", "iĝan", "iĝis", "iĝo")}
            expected.update({"direktivoj": di, "kolektivo": co, "objektiva": ob,
                             "objektivaj": ob, "organiziĝi": org, "kunorganizis": host,
                             "organizanto": host, "recitu": rec})
            text = "\n".join([*list(expected)[:-1], example, *controls])
            spans = rt._kyoto_note_spans(text, GLOSS)
            self.assertEqual(len(spans), 19)
            # The Zimbabwe sentence has a hyphen after post. Only this
            # inflected form and this specific prefix may cross the boundary.
            post = rt._kyoto_note_spans(
                "sian unuan post-sendependiĝan voĉdonon. post-sendependa "
                "prepost-sendependiĝan antaŭ-sendependiĝan post-sendependiĝan-x "
                "post-sendependiĝojn post-sendependiĝanx", GLOSS)
            self.assertEqual([m[1] for m in post], ["sendependiĝan"])
            self.assertIn(dep, next(iter(post.values())).replace("<br>", ""))
            self.assertFalse(rt._kyoto_note_spans(text, PURE))
            for m, body in spans.items():
                self.assertIn(expected[m[1]], body.replace("<br>", ""))
                self.assertEqual(TAG.sub(r"\1", body), m[1])
                for stem, note in TAG.findall(body):
                    self.assertLessEqual(len(note.replace("<br>", "")), len(stem) * 3)
                    self.assertLessEqual(note.count("<br>"), 2)


if __name__ == "__main__":
    unittest.main()
