"""Verify the frozen Japanese downloads by undoing only explicit later edits."""
import gzip
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ForwardKarcinPecajTests(unittest.TestCase):
    def test_legacy_japanese_gloss_downloads_match_all_other_current_bytes(self):
        # Reconstruct the selected legacy dictionaries from current bytes. These
        # checks also allow subsequent shared glosses to evolve in both editions.
        data = ROOT / "Esperanto-Kanji-Ruby-JA/app_data"
        legacy = ROOT / "assignment_editions/legacy/JA"
        old = "イソガニ属"
        new = "ミドリガニの仲間"

        # These headword edits are in addition to the historic karcin and tine edits.
        # Sizes and counts follow lowercase, title case, uppercase, respectively.
        headword_edits = (
            ("perisore", "カケス属", "アカオカケス属",
             ("S_S", "S_S", "L_L"), ("XXL_L", "XXL_L", "XXL_L"), (2, 2, 2)),
            ("goliat", "ゴリアテ", "ゴリアテ・甲虫",
             ("XS_S", "XS_S", "S_S"), ("M_M", "M_M", "XXL_L"), (6, 6, 6)),
            ("izo", "等", "【接頭】等しい<br>・同じ。化学で<br>は異性体を示す",
             "XXXS_S", ("XXL_L", "XXL_L", "XXL_L"), (2, 1, 1)),
            ("meta", "後・超", "【接頭】対象を包括する<br>・その範囲を越える。化<br>学ではメタ位などを示す",
             "XXXS_S", ("L_L", "L_L", "XXL_L"), (2, 2, 2)),
            ("leŭcin", "ロイシン", "【化】ロイシン（<br>必須アミノ酸）",
             "XXS_S", ("M_M", "L_L", "XXL_L"), (6, 6, 6)),
            ("sakar", "糖", "サトウキビ属。<br>複合語では糖",
             "XXS_S", ("XXL_L", "XXL_L", "XXL_L"), (6, 6, 6)),
            ("sakarid", "糖類", "糖類（単糖・二<br>糖・多糖など）",
             "XXS_S", ("XXL_L", "XXL_L", "XXL_L"), (1, 1, 1)),
        )

        def replace_checked(payload, current_piece, old_piece, count):
            current_piece = current_piece.encode("utf-8")
            self.assertEqual(payload.count(current_piece), count)
            return payload.replace(current_piece, old_piece.encode("utf-8"))

        csv_bytes = (data / "エスペラント語根-日本語訳ルビ対応リスト.csv").read_bytes()
        csv_bytes = replace_checked(csv_bytes, "karcin," + new, "karcin," + old, 1)
        csv_bytes = replace_checked(csv_bytes, "tine,[虫]イガ", "tine,[虫]衣魚", 1)
        for root, previous, rendered, *_ in headword_edits:
            # sakarid was only a word entry in the fixed edition. Its
            # separate root gloss is a new line in the current CSV.
            prior = "" if root == "sakarid" else root + "," + previous + "\n"
            entry = root + "," + rendered.replace("<br>", "") + "\n"
            csv_bytes = replace_checked(csv_bytes, entry, prior, 1)
        tang_head = "（船が）縦揺れする、タンゴを踊る"
        csv_bytes = replace_checked(csv_bytes, "tang," + tang_head, "tang,縦揺れ", 1)
        csv_bytes = replace_checked(csv_bytes, "cinozur,クシガヤ属\n", "cinozur,オオカニツリ属\n", 1)
        # The new root glosses are explicit-only. Their ordinary analyses
        # remain in the dictionary and must survive the byte comparison.
        gastric = (
            ("gastronom", "美食家・食通", "XL_L", 71003),
            ("gastronomi", "美食学・料理法", "L_L", 71000),
        )
        for root, gloss, _, _ in gastric:
            csv_bytes = replace_checked(csv_bytes, f"{root},{gloss}\n", "", 1)
        csv_bytes = replace_checked(csv_bytes, "krakt,アカオカケス属（古）\n",
                                    "krakt,ペリソレウス属\n", 1)
        # The latest four Japanese glosses have separate download and
        # running-text senses. The two homographs list both senses in CSV.
        # Each tuple is root, previous, current in text, current in CSV, pair count.
        botanical = (
            ("kokolit", "円石", "円石藻・円石", "円石藻・円石", 2),  # kokolit and kokolit/ul
            ("anakardi", "カシューナット", "カシューナットノキ属", "カシューナットノキ属", 1),
            ("trap", "トラピスト", "ヒシ属", "ヒシ属・トラピスト", 1),
            ("baŝo", "芭蕉", "バショウ", "バショウ・松尾芭蕉", 1),
        )
        for root, previous, _, csv_gloss, _ in botanical:
            csv_bytes = replace_checked(csv_bytes, f"{root},{csv_gloss}\n",
                                        f"{root},{previous}\n", 1)
        # Only these three scientific glosses differ in the formiat release.
        # Check the precise edits before rebuilding the frozen files.
        formi_changes = json.loads((ROOT / "tests/fixtures/formi_ja_gloss_delta.json").read_bytes())
        for root, meaning in formi_changes["headwords"].items():
            csv_bytes = replace_checked(csv_bytes, f"{root},{meaning}\n", "", 1)
        csv_bytes = replace_checked(csv_bytes, "diferenci,微分する\n", "diferenci,異なる\n", 1)
        naft = "原油・ナフタレンの略"
        csv_bytes = replace_checked(csv_bytes, f"naft,{naft}\n", "naft,[化]ナフサ\n", 1)
        self.assertEqual(csv_bytes, (legacy / "ruby.csv").read_bytes())

        words = (data / "word_anno.json").read_bytes()
        def pair(root, meaning):
            return json.dumps([root, meaning], ensure_ascii=False)
        words = replace_checked(words, pair("diferenci", "微分する"), pair("diferenci", "異なる"), 1)
        words = replace_checked(words, pair("karcin", new), pair("karcin", old), 1)
        for root, previous, rendered, *_ in headword_edits:
            words = replace_checked(words, pair(root, rendered.replace("<br>", "")), pair(root, previous), 1)
        words = replace_checked(words, pair("tang", tang_head), pair("tang", "縦揺れ"), 1)
        # Only the two waterplane entries use the revised sense of plan.
        # Check their complete segment lists so standalone plan is still protected.
        for key, middle in (("hidr/o/plan", []),
                            ("hidr/o/aer/o/plan", [["aer", "空気"], ["o", "o"]])):
            segments = [["hidr", "水"], ["o", "o"], *middle, ["plan", "翼面"]]
            entry = json.dumps({key: segments}, ensure_ascii=False)[1:-1]
            words = replace_checked(words, entry, entry.replace("翼面", "計画"), 1)
        words = replace_checked(words, pair("cinozur", "クシガヤ属"), pair("cinozur", "オオカニツリ属"), 1)
        for root, gloss, _, _ in gastric:
            entry = json.dumps({root: [[root, gloss]]}, ensure_ascii=False)[1:-1]
            words = replace_checked(words, ", " + entry, "", 1)
        words = replace_checked(words, pair("krakt", "アカオカケス属（古）"),
                                pair("krakt", "ペリソレウス属"), 1)
        for root, previous, text_gloss, _, count in botanical:
            words = replace_checked(words, pair(root, text_gloss), pair(root, previous), count)
        def fragment(key, parts):
            return json.dumps({key: parts}, ensure_ascii=False)[1:-1]

        for root, meaning in formi_changes["headwords"].items():
            words = replace_checked(words, ", " + fragment(root, [[root, meaning]]), "", 1)
        for key, before, after in formi_changes["segments"]:
            words = replace_checked(words, fragment(key, after), fragment(key, before), 1)
        words = replace_checked(words, pair("naft", naft), pair("naft", "ナフサ"), 4)
        # The frozen file predates the life/existence senses of biontologi.
        words = replace_checked(
            words,
            fragment("bi/ont/o/logi", [["bi", "生命"], ["ont", "存在"], ["o", "o"], ["logi", "学"]]),
            fragment("bi/ont/o/logi", [["bi", "二"], ["ont", "将然"], ["o", "o"], ["logi", "学"]]),
            1,
        )
        # The magnetic unit and the two vulcanization entries share their
        # original segment keys with the frozen download.
        heir = json.loads((ROOT / "tests/fixtures/heir_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(heir["segments"]), 3)
        for key, before, after in heir["segments"]:
            words = replace_checked(words, fragment(key, after), fragment(key, before), 1)
        # Revert only the five word-specific glosses before comparison with
        # the frozen Japanese download. No change to independent roots.
        entries = json.loads(words)
        for key, part, new_note, old_note in (
            ("bibli/o/fil", "bibli", "書物", "聖書"),
            ("bibli/o/fil/i", "bibli", "書物", "聖書"),
            ("dodeka/fon/i", "fon", "音", "背景"),
            ("dodeka/fon/ism", "fon", "音", "背景"),
            ("deka/log", "log", "戒め", "言"),
        ):
            revised = fragment(key, entries[key])
            before = revised.replace(pair(part, new_note), pair(part, old_note))
            self.assertNotEqual(revised, before)
            words = replace_checked(words, revised, before, 1)
        self.assertEqual(words, gzip.decompress((legacy / "word_anno.json.gz").read_bytes()))

        payload = (data / "置換リスト_ルビ.json").read_bytes()
        def atom(root, size, meaning):
            html = f'<ruby>{root}<rt class="{size}">{meaning}</rt></ruby>'
            return json.dumps(html, ensure_ascii=False)[1:-1]
        # The mathematical root and diferenc + i are different readings.
        for spelling, count in (("diferenci", 2), ("Diferenci", 1), ("DIFERENCI", 1)):
            payload = replace_checked(payload, atom(spelling, "XXL_L", "微分する"),
                                     atom(spelling, "XXL_L", "異なる"), count)
        # Five ordinary forms and one marked root for each spelling.
        for root, new_size, old_size in (("karcin", "XS_S", "S_S"),
                                          ("Karcin", "XS_S", "M_M"),
                                          ("KARCIN", "S_S", "L_L")):
            payload = replace_checked(payload, atom(root, new_size, new), atom(root, old_size, old), 6)
        for root, size in (("tine", "S_S"), ("Tine", "S_S"), ("TINE", "M_M")):
            payload = replace_checked(payload, atom(root, size, "[虫]イガ"), atom(root, size, "[虫]衣魚"), 1)
        for root, previous, rendered, new_size, old_sizes, counts in headword_edits:
            new_sizes = (new_size,) * 3 if isinstance(new_size, str) else new_size
            for spelling, size, old_size, count in zip((root, root.title(), root.upper()), new_sizes, old_sizes, counts):
                payload = replace_checked(payload, atom(spelling, size, rendered), atom(spelling, old_size, previous), count)
        for root, old_size in (("tang", "M_M"), ("Tang", "L_L"), ("TANG", "XXL_L")):
            old_tang = atom(root, old_size, "縦揺れ")
            payload = replace_checked(payload, atom(root, old_size, "タンゴ"), old_tang, 4)
            size, gloss = (("XXS_S", "（船が）縦揺れす<br>る、タンゴを踊る") if root == "TANG"
                           else ("XXXS_S", "（船が）縦揺<br>れする、タ<br>ンゴを踊る"))
            payload = replace_checked(payload, atom(root, size, gloss), old_tang, 10)
        # The fixed download keeps the old readings for all three spellings.
        for root in ("hidroplan", "hidroaeroplan"):
            for spelling in (root, root.title(), root.upper()):
                upper = spelling.isupper()
                vowel = "O" if upper else "o"
                prefix = atom(spelling[:4], "XXL_L", "水") + vowel
                if root == "hidroaeroplan":
                    prefix += atom(spelling[5:8], "XXL_L" if upper else "L_L", "空気") + vowel
                entry = f'"{spelling}", "' + prefix + atom(spelling[-4:], "XXL_L", "翼面") + '"'
                payload = replace_checked(payload, entry, entry.replace("翼面", "計画"), 1)
        # The corrected genus is shorter. Restore both the gloss and its exact
        # size for the ordinary entry and explicit root in each spelling.
        for root, size, old_size in (("cinozur", "M_M", "S_S"),
                                     ("Cinozur", "L_L", "S_S"),
                                     ("CINOZUR", "XXL_L", "M_M")):
            payload = replace_checked(payload, atom(root, size, "クシガヤ属"),
                                      atom(root, old_size, "オオカニツリ属"), 2)
        # Each explicit entry was added once, with an exact placeholder.
        for root, gloss, size, marker in gastric:
            for offset, spelling in enumerate((root, root.upper(), root.title())):
                width = "XXL_L" if spelling.isupper() else size
                ruby = f'<ruby>{spelling}<rt class="{width}">{gloss}</rt></ruby>'
                entry = json.dumps([spelling, ruby, f"@{marker + offset}@"], ensure_ascii=False)
                payload = replace_checked(payload, entry + ", ", "", 1)
        for root, size, gloss, old_size, old_gloss in (
            ("krakt", "XXS_S", "アカオカケ<br>ス属（古）", "XXS_S", "ペリソレ<br>ウス属"),
            ("Krakt", "XXS_S", "アカオカケ<br>ス属（古）", "XS_S", "ペリソレウス属"),
            ("KRAKT", "XS_S", "アカオカケス属（古）", "S_S", "ペリソレウス属"),
        ):
            payload = replace_checked(payload, atom(root, size, gloss), atom(root, old_size, old_gloss), 6)
        # Ordinary Trapo and trapano keep their previous sense. Only the
        # lowercase plant changed. Capitalized Baŝoo now names the poet.
        for root, size, gloss, old_size, old_gloss, count in (
            ("kokolit", "S_S", "円石藻・円石", "XXL_L", "円石", 3),
            ("Kokolit", "S_S", "円石藻・円石", "XXL_L", "円石", 3),
            ("KOKOLIT", "L_L", "円石藻・円石", "XXL_L", "円石", 3),
            ("anakardi", "XS_S", "カシューナットノキ属", "S_S", "カシューナット", 3),
            ("Anakardi", "XS_S", "カシューナットノキ属", "M_M", "カシューナット", 2),
            ("ANAKARDI", "S_S", "カシューナットノキ属", "L_L", "カシューナット", 2),
            ("trap", "M_M", "ヒシ属", "XS_S", "トラピスト", 4),
            ("baŝo", "S_S", "バショウ", "XXL_L", "芭蕉", 4),
            ("Baŝo", "M_M", "松尾芭蕉", "XXL_L", "芭蕉", 4),
            ("BAŜO", "L_L", "松尾芭蕉", "XXL_L", "芭蕉", 4),
        ):
            payload = replace_checked(payload, atom(root, size, gloss),
                                      atom(root, old_size, old_gloss), count)
        def serialized(row):
            return json.dumps(row, ensure_ascii=False)

        for row in formi_changes["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        for before, after in formi_changes["ordinary"]:
            payload = replace_checked(payload, serialized(after), serialized(before), 1)
        # Ordinary naft and the localized root used different notes in
        # the fixed edition. Check the exact 8 + 1 occurrences per spelling.
        for root in ("naft", "Naft", "NAFT"):
            current = atom(root, "XXS_S", "原油・ナフ<br>タレンの略").encode("utf-8")
            ordinary = atom(root, "XL_L" if root.isupper() else "M_M", "ナフサ")
            localized = atom(root, "M_M" if root.isupper() else "XS_S", "[化]ナフサ")
            self.assertEqual(payload.count(current), 9)
            payload = payload.replace(current, ordinary.encode("utf-8"), 8)
            payload = replace_checked(payload, current.decode("utf-8"), localized, 1)
        # Only the six new localized stems and the three case variants
        # of ordinary biontologi differ in this release. Match exact rows.
        logi_changes = json.loads((ROOT / "tests/fixtures/logi_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(logi_changes["explicit"]), 18)
        self.assertEqual(len(logi_changes["ordinary"]), 3)
        for row in logi_changes["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        for before, after in logi_changes["ordinary"]:
            payload = replace_checked(payload, serialized(after), serialized(before), 1)
        # Restore just the six marked entries and the two corrected vulkan/iz
        # stems in lowercase, uppercase and title case. No legacy data changes.
        self.assertEqual(len(heir["explicit"]), 18)
        self.assertEqual(len(heir["ordinary"]), 6)
        self.assertEqual(len(heir["global_rows"]), 9)
        for row in heir["global_rows"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        for row in heir["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        for before, after in heir["ordinary"]:
            payload = replace_checked(payload, serialized(after), serialized(before), 1)
        # Restore just the newly protected inflections and the three
        # marked spellings of dimetoksi. The frozen payload remains intact.
        inherit = json.loads((ROOT / "tests/fixtures/inherit9_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(inherit["global_rows"]), 75)
        self.assertEqual(len(inherit["explicit"]), 3)
        for row in inherit["global_rows"] + inherit["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        # Restore just the new ordinary forms and marked
        # short-i and medical spellings. The frozen payload remains intact.
        inherit = json.loads((ROOT / "tests/fixtures/short16_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(inherit["global_rows"]), 30)
        self.assertEqual(len(inherit["explicit"]), 21)
        for row in inherit["global_rows"] + inherit["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        self.assertEqual(len(inherit["changed_rows"]), 18)
        for before, after in inherit["changed_rows"]:
            payload = replace_checked(payload, serialized(after), serialized(before), 1)
        # Revert only the 27 explicit entries added for the lens review.
        lens = json.loads((ROOT / "tests/fixtures/lens17_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(lens["explicit"]), 27)
        for row in lens["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        # Restore the previous bi gloss at the three explicit spellings.
        free = json.loads((ROOT / "tests/fixtures/free114_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(free["changed_rows"]), 3)
        self.assertEqual(len(free["explicit"]), 3)
        for row in free["explicit"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        for original, changed in free["changed_rows"]:
            payload = replace_checked(payload, serialized(changed), serialized(original), 1)
        # Restore only the three newly bounded arkeoj readings.
        archaea = json.loads((ROOT / "tests/fixtures/arke8_ja_gloss_delta.json").read_bytes())
        self.assertEqual(len(archaea["global_rows"]), 3)
        for row in archaea["global_rows"]:
            payload = replace_checked(payload, serialized(row) + ", ", "", 1)
        self.assertEqual(payload, gzip.decompress((legacy / "ruby.json.gz").read_bytes()))
