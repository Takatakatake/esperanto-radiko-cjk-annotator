"""Check the approved roots and distinguish normal forms from forced boundaries."""
import csv
import gzip
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>")
NEW = {"antipod": "反ᴬᴺ足ᴾᴼ", "antitez": "反ᴬᴺ题ᵀᶻ", "antipartikl": "反ᴬᴺ粒ᴾ",
       "antikorpuskl": "反ᴬᴺ粒ᴷ", "antineŭtrin": "反ᴬᴺ中微子", "antiproton": "反ᴬᴺ质子子ᴼ",
       "tenebri": "甲ᵀ", "cerambik": "甲ᶜᴿ", "drozofil": "蝇ᴰ", "beladon": "茄ᴮ",
       "atrop": "茄ᴬᵀ", "tang": "摇ᵀ", "alkekeng": "茄ᴬ", "sku": "摇",
       "kiras": "甲", "muŝ": "蝇", "anti": "反ᴬᴺ", "danc": "舞", "cetoni": "甲ᶜ"}
TANGO = ("tango", "tangon", "tangoj", "tangojn")


def lookup(payload, section, keys):
    rows, = (rows for group, rows in payload.items() if section in group)
    found = {key: markup for key, markup, *_ in rows if key in keys}
    if set(found) != set(keys):
        raise AssertionError(set(keys) - set(found))
    return found


def pairs(text):
    return [(k, r.replace("<br>", "")) for k, r in RUBY.findall(text)]


class TangTwelveTests(unittest.TestCase):
    def test_displays_and_explicit_roots(self):
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            with (app / "世界语词根-汉字对应列表_参照2新割当_7791.csv").open(encoding="utf-8-sig") as f:
                table = dict(csv.reader(f))
            self.assertEqual({root: table[root] for root in NEW}, NEW)
            payload = json.loads((app / "置換リスト_漢字.json").read_bytes())
            for key, text in lookup(payload, "localized_string", NEW).items():
                self.assertEqual(pairs(text), [(NEW[key], key)])
            normal = {"anti" + stem: [("反ᴬᴺ", "anti"), (glyph, stem)]
                      for stem, glyph in (("pod", "足ᴾᴼ"), ("tez", "题ᵀᶻ"), ("korpuskl", "粒ᴷ"),
                                          ("partikl", "粒ᴾ"), ("materi", "质ᴹ"), ("neŭtrin", "中微子"))}
            normal.update({
                "antiproton": [("反ᴬᴺ", "anti"), ("质子", "prot"), ("子ᴼ", "on")],
                "antineŭtron": [("反ᴬᴺ", "anti"), ("中ᴺᴱ", "neŭtr"), ("子ᴼ", "on")],
                "tangi": [("摇ᵀ", "tang")], "tangado": [("摇ᵀ", "tang"), ("行", "ad")],
                **{k: [("舞ᵀ", "tang")] for k in TANGO}})
            for key, text in lookup(payload, "final_list", normal).items():
                self.assertEqual(pairs(text), normal[key], key)
                if key in TANGO:
                    self.assertTrue(text.endswith("</ruby>" + key[4:]))
            del payload
            legacy = ROOT / "assignment_editions/legacy" / lang
            with gzip.open(legacy / "kanji.json.gz", "rt", encoding="utf8") as f:
                old = json.load(f)
            for key, text in lookup(old, "final_list", TANGO).items():
                self.assertEqual(pairs(text), [("颠" if key == "tangojn" else "舞ᵀ", "tang")])
            del old

    def test_tango_nouns_do_not_inherit_the_nautical_gloss(self):
        for lang, dance, ship in (("JA", "タンゴ", "縦揺れ"), ("ZH", "探戈", "纵摇"), ("KO", "탱고", "피칭")):
            data = ROOT / f"Esperanto-Kanji-Ruby-{lang}" / "app_data"
            payload = json.loads((data / "置換リスト_ルビ.json").read_bytes())
            rows = lookup(payload, "final_list", (*TANGO, "tangado", "tangi"))
            for key in TANGO:
                self.assertEqual(pairs(rows[key]), [("tang", dance)])
            self.assertEqual(pairs(rows["tangado"])[0], ("tang", ship))
            if lang == "JA":
                both = ("tang", "（船が）縦揺れする、タンゴを踊る")
                self.assertEqual(pairs(rows["tangi"])[0], both)
                self.assertEqual(pairs(lookup(payload, "localized_string", ["tang"])["tang"]), [both])
            del payload


if __name__ == "__main__":
    unittest.main()
