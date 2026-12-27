"""Shared identifiers in seven roots and marked glosses from ordinary rules."""
import csv
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPROVED = {'metodologi': '法ᴹ学ᴸᴳ', 'ontologi': '在ᴼ学ᴸᴳ', 'leŭkemi': '白ᴸᴱ血ᴱ病', 'gaŭr': '牛ᴳ', 'heteronomi': '他律ᴺ', 'anemi': '贫血ᴱ', 'notakant': '背刺ᴬ'}
NORMAL = {'metodologi': '法ᴹo学ᴸᴳ', 'ontologi': '在ᴼo学ᴸᴳ', 'leŭkemi': '白ᴸᴱ血ᴱ', 'gaŭr': '牛ᴳ', 'heteronomi': '异ᴴ律ᴺ', 'anemi': '无ᴬ血ᴱ', 'notakant': '背刺ᴬ'}
RETAINED = {'lagop': '鸟ᴸᴳ', 'lagopod': '鸟ᴸᴰ', 'metod': '法ᴹ', 'ont': '将'}
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
PURE = "替换后文字列のみ(仅)保留(简单替换)"


def run(app, inputs):
    spec = importlib.util.spec_from_file_location(
        "reviewed_logi_runtime", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    payload = json.loads((app / "app_data" / "置換リスト_漢字.json").read_bytes())

    def section(name):
        rows, = (v for k, v in payload.items() if name in k)
        for row in rows:
            row[1] = TAG.sub(r"\1", row[1])
        return rows

    output = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), PURE, reviewed_local_decompositions=True,
        assignment_edition="current")
    del payload
    gc.collect()
    return dict(zip(inputs, output.splitlines(), strict=True))


class LogiAssignment(unittest.TestCase):
    def test_public_roots_and_selected_boundaries(self):
        cases = {"@anemiiĝi@": "贫血ᴱ成i", "anemiiĝi": "无ᴬ血ᴱ成i",
                 "notakantoformaj": "背刺ᴬo形aj"}
        for root, value in {**APPROVED, **RETAINED}.items():
            for ending in ("o", "on", "oj", "ojn"):
                cases[root + ending] = NORMAL.get(root, value) + ending
                cases["@" + root + "@" + ending] = value + ending
            cases["@" + root + "o@"] = value + "o"
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            path = app / "app_data" / "世界语词根-汉字对应列表_参照2新割当_7791.csv"
            with path.open(encoding="utf-8-sig") as source:
                table = {r[0]: r[1] for r in csv.reader(source) if len(r) == 2}
            for root, value in {**APPROVED, **RETAINED}.items():
                self.assertEqual(table[root], value, (lang, root))
            result = run(app, cases)
            for spelling, display in cases.items():
                self.assertEqual(result[spelling], display, (lang, spelling))


    def test_local_glosses_reuse_ordinary_senses(self):
        stems = ("leŭkemi", "anemiiĝ", "heteronomi", "ontologi", "biontologi", "ontogenez")
        forms = {f for s in stems for f in (s, s.capitalize(), s.upper())}
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            obj = json.loads((app / "app_data/置換リスト_ルビ.json").read_bytes())
            ordinary, = (v for k, v in obj.items() if "final_list" in k)
            local, = (v for k, v in obj.items() if "localized_string" in k)
            expected = {r[0]: r[1] for r in ordinary if r[0] in forms}
            self.assertEqual(set(expected), forms)
            bi, ont = ("생명", "존재") if lang == "KO" else ("生命", "存在")
            glosses = TAG.findall(expected["biontologi"])
            self.assertEqual(glosses[:2], [("bi", bi), ("ont", ont)])
            self.assertEqual(TAG.findall(expected["ontogenez"])[0], ("ont", ont))
            self.assertEqual({r[0]: r[1] for r in local if r[0] in forms}, expected)
            for stem in forms:
                self.assertEqual(next(r[0] for r in local if r[0] in stem), stem)
            del obj, ordinary, local
            gc.collect()
