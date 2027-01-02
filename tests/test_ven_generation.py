"""Closed ven generation repair: unchanged assignments, keys and other rows."""
from pathlib import Path
import csv
import gc
import gzip
import hashlib
import importlib.util
import json
import logging
import re
import sys
import tempfile
import unittest

logging.disable(logging.CRITICAL)
ROOT = Path(__file__).resolve().parents[1]
GLOBAL = '全域替换用のリスト(列表)型配列(replacements_final_list)'
LOCAL = '局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'
FORMS = ('ven', 'VEN', 'Ven')
BEFORE = {'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字.json': '450b7deae3319883876689e1f47e5b4a07e91557ca34560a5d0b2d69f49acd7d', 'Esperanto-Kanji-Ruby-ZH/app_data/置換リスト_漢字.json': 'b8f82b1e38699d578015d2ee1d682ad3251e97092a3151fce802326366502b8f', 'Esperanto-Kanji-Ruby-KO/app_data/置換リスト_漢字.json': 'e684a725e8722b346148cc21f12af1697d4db480c5a00eed70b46d4bbf671107', 'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json': '8ff13b0706a200d8a382a5e293d76846ae9b694bac46df15f442dcb81042574d', 'assignment_editions/legacy/JA/kanji.json.gz': '9828f0c55f4853bb4b3c7c49cd7e05b9313679ca5e97f81282f024ba8fde177a', 'assignment_editions/legacy/ZH/kanji.json.gz': 'f6e02a9f55d57b66c0dbbb1c19ff1bda4b2ffe4df850c8763bdadf328f09fae4', 'assignment_editions/legacy/KO/kanji.json.gz': '6ed899f1da480bc5387c8a8ba8ef730348c786e5983acef2f9e57709904c6fcd', 'assignment_editions/legacy/JA/pure.json.gz': '3a8153310fc09a324a9c62ad8d49aec98d9031e34ef825030ae98726d2e0ca56'}
FORMATS = {'pure': '替换后文字列のみ(仅)保留(简单替换)',
           'kanji': 'HTML格式_Ruby文字_大小调整_汉字替换',
           'ruby': 'HTML格式_Ruby文字_大小调整'}
RUBY = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>', re.S)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def strip(value):
    return re.sub('</?ruby>', '', re.sub('<rt[^>]*>.*?</rt>', '', value, flags=re.S))


def old_value(spelling, pure):
    tail = 'N' if spelling.isupper() else 'n'
    return '哀ⱽ' + tail if pure else (
        '<ruby>哀ⱽ<rt class="XXL_L">' + spelling[:-1] + '</rt></ruby>' + tail)


def restore_rows(rows, pure):
    return [[row[0], old_value(row[0], pure), *row[2:]] if row[0] in FORMS
            else list(row) for row in rows]


class VenGenerationTests(unittest.TestCase):
    def test_full_payload_fingerprints_prove_only_six_values_changed(self):
        self.assertEqual(len(BEFORE), 8)
        for relative, expected in BEFORE.items():
            path = ROOT / relative; raw = path.read_bytes()
            payload = json.loads(gzip.decompress(raw) if relative.endswith('.gz') else raw)
            # Reverse the two labels of 2027-01-03 in the current files
            # only. All three languages share the same 21 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_wing2_20270103_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 21)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the four labels of 2027-01-02 in the current files
            # only. All three languages share the same 21 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_prof4_20270102_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 21)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the three labels of 2027-01-02 in the current files
            # only. All three languages share the same 9 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_inter3_20270102_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 9)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the eight labels of 2027-01-01 in the current files
            # only. All three languages share the same 81 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_flower8_20270101_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 81)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the six plant labels of 2026-12-30 in the current files
            # only. All three languages share the same 118 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_tet6_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 118)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the two labels of 2026-12-30 in the current files
            # only. All three languages share the same 24 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_mei2_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 24)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the one label of 2026-12-30 in the current files
            # only. All three languages share the same 6 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_fen1_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 6)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the six labels of 2026-12-30 in the current files
            # only. All three languages share the same 96 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_mem6_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 96)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the four labels of 2026-12-30 in the current files
            # only. All three languages share the same 48 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_sap4_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 48)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the eight labels of 2026-12-30 in the current files
            # only. All three languages share the same 93 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_om8_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 93)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the nineteen component labels of 2026-12-30 in the current files
            # only. All three languages share the same 270 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_om19_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 270)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the eight component labels of 2026-12-30 in the current files
            # only. All three languages share the same 114 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_lip8_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 114)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the five plant and fish labels and three tree identifiers of 2026-12-30 in the current files
            # only. All three languages share the same 52 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_naut30_20261230_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 52)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the 29 reviewed assignments and their related words of 2026-12-29 in the current files
            # only. All three languages share the same 238 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_fag29_20261229_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 238)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the three photography, light and bird assignments of 2026-12-29 in the current files
            # only. All three languages share the same 81 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_photo3_20261229_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 81)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the nine horse, triangle and chemistry assignments of 2026-12-29 in the current files
            # only. All three languages share the same 78 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_hipo9_20261229_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 78)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the seven reviewed roots and arkeoj of 2026-12-29 in the current files
            # only. All three languages share the same 57 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_arke8_20261229_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 57)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the 113 current root updates and boundary fixes of 2026-12-29 in the current files
            # only. All three languages share the same 1592 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_free114_20261229_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 1592)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the seventeen lens review assignments of 2026-12-28 in the current files
            # only. All three languages share the same 60 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_lens17_20261228_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 0)
                self.assertEqual(len(updates["local"]), 6)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 60)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the sixteen short-i review assignments of 2026-12-28 in the current files
            # only. All three languages share the same 117 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_short16_20261228_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 3)
                self.assertEqual(len(updates["local"]), 0)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 117)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the nine inherited identifiers of 2026-12-28 in the current files
            # only. All three languages share the same 15 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_inherit9_20261228_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 75)
                self.assertEqual(len(updates["local"]), 12)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 15)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the 32 learner di/il updates of 2026-12-28 in the current files
            # only. All three languages share the same 200 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_diil_20261228_values.json').read_bytes())
                self.assertEqual(len(updates), 200)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the six heir assignments of 2026-12-27 in the current files
            # only. All three languages share the same 33 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_heir_20261227_values.json').read_bytes())
                self.assertEqual(len(updates["whole"]), 9)
                self.assertEqual(len(updates["local"]), 3)
                for group, added in ((GLOBAL, list(enumerate(updates["whole"]))), (LOCAL, updates["local"])):
                    for i, row in reversed(added):
                        if '純粋置換' in relative:
                            row[1] = strip(row[1])
                        self.assertEqual(payload[group].pop(i), row, relative)
                updates = updates["changed"]
                self.assertEqual(len(updates), 33)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the plant, bird and language assignments in the current files
            # only. All three languages share the same 265 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_seed_twelve_values.json').read_bytes())
                self.assertEqual(len(updates), 265)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the nine root assignments in the current files
            # only. All three languages share the same 66 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_formi_nine_values.json').read_bytes())
                self.assertEqual(len(updates), 66)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the seven logi review assignments of 2026-12-27 in the current files
            # only. All three languages share the same 42 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_logi_20261227_values.json').read_bytes())
                self.assertEqual(len(updates), 42)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the dafn assignment approved on 2026-12-27 in the current files
            # only. All three languages share the same 18 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_dafn_20261227_values.json').read_bytes())
                self.assertEqual(len(updates), 18)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the nine assignments approved on 2026-12-26 in the current files
            # only. All three languages share the same 156 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_nine_20261226_values.json').read_bytes())
                self.assertEqual(len(updates), 156)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the chemical il in naft/il in the current files
            # only. All three languages share the same 15 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_naft_values.json').read_bytes())
                self.assertEqual(len(updates), 15)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the five flower, fruit, ape and crab assignments in the current files
            # only. All three languages share the same 54 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_raflezi_five_values.json').read_bytes())
                self.assertEqual(len(updates), 54)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the two condor assignments in the current files
            # only. All three languages share the same 40 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_condor_values.json').read_bytes())
                self.assertEqual(len(updates), 40)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the simpati assignment in the current files
            # only. All three languages share the same 12 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_simpati_values.json').read_bytes())
                self.assertEqual(len(updates), 12)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the pod and optics assignments in the current files
            # only. All three languages share the same 172 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_pod_optics_values.json').read_bytes())
                self.assertEqual(len(updates), 172)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the resin and spam assignments in the current files
            # only. All three languages share the same 45 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_resin_values.json').read_bytes())
                self.assertEqual(len(updates), 45)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the two botanical assignments in the current files
            # only. All three languages share the same 36 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_trap_values.json').read_bytes())
                self.assertEqual(len(updates), 36)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the four natural-history assignments in the current files
            # only. All three languages share the same 43 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_kokolit_values.json').read_bytes())
                self.assertEqual(len(updates), 43)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the six assignments and rhino displays in the current files
            # only. All three languages share the same 51 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_rhino_values.json').read_bytes())
                self.assertEqual(len(updates), 51)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the four later approved assignments in the current files
            # only. All three languages share the same 48 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_antlion_values.json').read_bytes())
                self.assertEqual(len(updates), 48)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Reverse the seven later approved assignments in the current files
            # only. All three languages share the same 129 changed ruby rows.
            if not relative.endswith('.gz'):
                updates = json.loads((ROOT / 'tests/fixtures/pre_ortografi_values.json').read_bytes())
                self.assertEqual(len(updates), 129)
                for group, pos, spelling, prior, current in updates:
                    row = payload[{'G': GLOBAL, 'L': LOCAL}[group]][pos]
                    self.assertNotIn(spelling, FORMS)
                    if '純粋置換' in relative:
                        prior, current = strip(prior), strip(current)
                    self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                    row[1] = prior
            # Roll back only the reviewed chemical-prefix and root changes.
            # Check their new values before comparing every other byte with
            # the original ven fingerprint. No frozen file has a rollback.
            delta = json.loads((ROOT / 'tests/fixtures/pre_chemical_values.json').read_bytes())
            if relative.endswith('.gz'):
                self.assertNotIn(relative, delta)
            for group, pos, spelling, prior, current in delta.get(relative, []):
                row = payload[group][pos]
                self.assertNotIn(spelling, FORMS)
                self.assertEqual(row[:2], [spelling, current], (relative, group, pos))
                row[1] = prior
            pure = 'pure.json' in relative or '純粋置換' in relative
            restored = {}
            for group, rows in payload.items():
                if group in (GLOBAL, LOCAL):
                    targets = [row for row in rows if row[0] in FORMS]
                    self.assertEqual(len(targets), 3)
                    self.assertEqual({row[0] for row in targets}, set(FORMS))
                    for row in targets:
                        self.assertEqual(strip(row[1]), '来')
                        if not pure:
                            self.assertEqual(RUBY.fullmatch(row[1])[2], row[0])
                    restored[group] = restore_rows(rows, pure)
                else:
                    restored[group] = rows
            encoded = json.dumps(restored, ensure_ascii=False).encode('utf-8')
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), expected, relative)
            del payload, restored, encoded; gc.collect()

    def test_both_authorities_still_distinguish_ven_and_ve(self):
        for lang in ('JA', 'ZH', 'KO'):
            for path in [ROOT / f'Esperanto-Kanji-Ruby-{lang}/app_data/世界语词根-汉字对应列表_参照2新割当_7791.csv',
                         ROOT / f'assignment_editions/legacy/{lang}/kanji.csv']:
                rows = dict(csv.reader(path.open(encoding='utf-8-sig')))
                self.assertEqual(rows['ven'], '来')
                self.assertEqual(rows['ve'], '哀ⱽ')

    def test_real_modes_and_custom_json(self):
        positive = {'ven': '来', 'Ven': '来', 'VEN': '来',
                    '@ven@': '来', '@Ven@': '来', '@VEN@': '来',
                    '@veni@': '来i', '@venis@': '来is', '@VENI@': '来I',
                    '@alvenigi@': '向来使i', '@ven@i': '来i',
                    '@al@@ven@@ig@i': '向来使i', 'al@ven@igi': 'al来使i',
                    're@ven@i': 're来i'}
        controls = ['ve', 'Ve', 'VE', '@ve@', '@Ve@', '@VE@', 've!', 've n',
                    'veni', 'venis', 'alvenigi', 'reveni', 'kunveno', 'venĝo',
                    'ventro', 'vento', 'veneno', 'avenuo', 'aventuro',
                    'Venezuelo', 'Venero', 'veno', 'vena',
                    '%ven%', '%@veni@%', '%ve%', '%哀ⱽn%', '%来%',
                    'svarmaj', 'varmaj', '@ĉareton@', '@domon@', '@semajno@']
        inputs = list(positive) + controls
        for lang in ('JA', 'ZH', 'KO'):
            app = ROOT / ('Esperanto-Kanji-Ruby-' + lang); data = app / 'app_data'
            sys.path.insert(0, str(app))
            rt = load(app / 'esp_text_replacement_module.py', 'ven_runtime_' + lang)
            ed = load(app / 'esp_assignment_edition.py', 'ven_edition_' + lang)
            ov = load(app / 'esp_overlay_module.py', 'ven_overlay_' + lang)
            for edition in ('current', 'legacy'):
                for mode, fmt in FORMATS.items():
                    gg, gl, g2 = ed.load_lists(data, mode, edition)
                    overlay_mode = 'kanji' if mode == 'pure' else mode
                    overlay = ov.load_overlay_entries(str(data), overlay_mode, edition)
                    if mode == 'pure':
                        overlay = [[a, strip(b), c] for a, b, c in overlay]
                    before_global = restore_rows(gg, mode == 'pure') if mode != 'ruby' else gg
                    before_local = restore_rows(gl, mode == 'pure') if mode != 'ruby' else gl
                    after_rules = ov.merge_overlay(gg, overlay)
                    before_rules = ov.merge_overlay(before_global, overlay)

                    def render(rules, local):
                        text = ' ◆ '.join(inputs)
                        value = rt.orchestrate_comprehensive_esperanto_text_replacement(
                            text, [], local, [], rules, g2, fmt,
                            reviewed_local_decompositions=True)
                        auto = ov.auto_overlay_entries(value, str(data), overlay_mode, edition)
                        if mode == 'pure': auto = [[a, strip(b), c] for a, b, c in auto]
                        if auto:
                            value = rt.orchestrate_comprehensive_esperanto_text_replacement(
                                text, [], local, [], ov.merge_overlay(rules, auto), g2, fmt,
                                reviewed_local_decompositions=True)
                        pieces = [v.strip() for v in value.split('◆')]
                        self.assertEqual(len(pieces), len(inputs))
                        return dict(zip(inputs, pieces))

                    after = render(after_rules, gl)
                    before = render(before_rules, before_local) if mode != 'ruby' else after
                    for text in controls:
                        self.assertEqual(after[text], before[text], (lang, edition, mode, text))
                    if mode != 'ruby':
                        for text, expected in positive.items():
                            self.assertEqual(strip(after[text]), expected, (lang, edition, mode, text))
                        self.assertEqual(strip(after['ve']), '哀ⱽ')
                    else:
                        self.assertEqual([m[1] for m in RUBY.finditer(after['@ven@'])], ['ven'])
                    print('ven', lang, edition, mode, 'PASS', flush=True)
                    ed._load_lists_cached.clear()
                    del gg, gl, g2, before_global, before_local, after_rules, before_rules
                    gc.collect()
            # Loading a custom file with the bundled basename does not import
            # the maintenance correction, even when it contains the old value.
            with tempfile.TemporaryDirectory() as temp:
                payload = {ed.GLOBAL: [['ven', '哀ⱽn', '$1$']],
                           ed.LOCAL: [['ven', 'USER', '@1@']], ed.TWO: []}
                path = Path(temp) / '置換リスト_漢字_純粋置換.json'
                path.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
                self.assertEqual(ed.load_lists_path(path), (payload[ed.GLOBAL], payload[ed.LOCAL], []))
                ed._load_lists_cached.clear()


if __name__ == '__main__':
    unittest.main(verbosity=2)
