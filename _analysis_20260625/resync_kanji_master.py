# -*- coding: utf-8 -*-
"""第18R: 漢字割り当てマスター正本(エスペラント語根＿漢字割り当て＿20260630)との全面再同期。
   正本(読取専用): _kanji_map_master.tsv + _identifier_sidecar.tsv(識別子込み表示形)
                  + 漢字注入_学習者版(語単位の漢字形 ⟦…⟧)
   再構築対象: app_data 漢字対応CSV(3アプリ) / out/kanji_root.csv / out/word_kanji.json
   --write で書込。"""
import csv, sys, os, re, json, hashlib
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
WRITE = '--write' in sys.argv
BASE = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, os.path.join(BASE, '_analysis_20260625'))
from build_fake_coarse_5e_transition_review import (
    validate as validate_fake_coarse_5e_transition_review,
)
ROOT = str(Path(BASE).parent)
KM = os.environ.get(
    'ESP_KANJI_MASTER_PATH',
    str(Path(ROOT) / "エスペラント語根＿漢字割り当て＿20260630"),
)
OUT = os.path.join(BASE, '_analysis_20260625', 'out')
PFX = chr(92) + chr(92) + chr(63) + chr(92)
def LP(p): return PFX + os.path.abspath(p)
X = {'c^':'ĉ','g^':'ĝ','h^':'ĥ','j^':'ĵ','s^':'ŝ','u^':'ŭ','C^':'Ĉ','G^':'Ĝ','H^':'Ĥ','J^':'Ĵ','S^':'Ŝ','U^':'Ŭ'}
def circ(s):
    for a, b in X.items(): s = s.replace(a, b)
    return s

expected_manifest_path = os.environ.get('ESP_EXPECTED_KANJI_MASTER_MANIFEST')
expected_files = None
if expected_manifest_path:
    with open(LP(expected_manifest_path), encoding='utf-8') as fp:
        expected_manifest = json.load(fp)
    if expected_manifest.get('schema_version') != 1:
        raise RuntimeError('unsupported Kanji master manifest schema')
    expected_files = {row['name']: row for row in expected_manifest['files']}

def pinned_text(name):
    path = os.path.join(KM, name)
    raw = open(LP(path), 'rb').read()
    if expected_files is not None:
        expected = expected_files.get(name)
        if expected is None:
            raise RuntimeError(f'Kanji master file is not pinned: {name}')
        actual_sha = hashlib.sha256(raw).hexdigest().upper()
        if len(raw) != expected['bytes'] or actual_sha != expected['sha256']:
            raise RuntimeError(
                f'Kanji master drift: {name}: expected '
                f"{expected['bytes']} bytes/{expected['sha256']}, got "
                f'{len(raw)} bytes/{actual_sha}'
            )
    return raw.decode('utf-8')

# --- 1) 正本の語根→表示形(識別子込み) ---
# 2026-07-25 第65R: 語根マップの「未対応」は漢字値ではなくカテゴリ名。
# マスター方針書 漢字化方針_v2 §2 用語定義:
#   「未対応 | 意味訳不能でラテン語形のまま残す語根。」
# 漢字と同じCJK文字列であるため既存の「CJKを含むか」判定を素通りし、第64Rまで
# authority に漢字値として取り込まれていた。結果、配信3アプリが literal「未対応」を
# 出力していた(angl/german/rus/ĉin/eŭrop/kaf/islam/latin/Krist/Petr/Oceani/
# esperant/um の13語根、置換リスト内949箇所。例: "la angla"→"la 未対応a")。
# 正本の描画層(注入版・注入エクスポート・_p_work.csv・_homonym*.tsv)には
# この文字列が一切現れない=ラテン維持が正しい描画である、が根拠。
#
# 正しい扱いは「語根ごと落とす」ではなく「ラテン固定(恒等値)で登録する」。
# 落とすと語根の綴りが保護されなくなり、内側の短い語根が発火して別の偽分解になる
# (実測: ĉin→ĉ/in で ĉina→ĉ女a、latin→l/at/in で latina→l被女a など52派生形)。
# 恒等値で登録すると置換表に長さ順で載るため内側の2字語根より先に一致し、
# 綴りをそのまま保ったまま保護できる。gen_replacement は CSV の
# `E_root == hanzi_or_meaning` 行をルビ無しの素のラテンとして扱う既存機構
# (gen_replacement.py の局部置換構築部)を持つので、描画も追加処理なしで正しい。
MASTER_LATIN_SENTINEL = '未対応'
master = {}
latin_sentinel_roots = []
for ln in pinned_text('_kanji_map_master.tsv').splitlines():
    ps = ln.rstrip('\n').split('\t')
    if len(ps) >= 3 and ps[1] and ps[2]:
        root, val = circ(ps[1].strip()), ps[2].strip()
        if val == MASTER_LATIN_SENTINEL:
            latin_sentinel_roots.append(root)
            master[root] = root      # ラテン固定(恒等値)
            continue
        master[root] = val
disp = {}
for ln in pinned_text('_identifier_sidecar.tsv').splitlines():
    ps = [p.strip().strip('"') for p in ln.rstrip('\n').split('\t')]
    if len(ps) >= 5 and ps[0] and ps[4]:
        if ps[4].strip() == MASTER_LATIN_SENTINEL:
            continue
        disp[circ(ps[0])] = ps[4]
_sentinel_set = set(latin_sentinel_roots)
# 2026-07-25 第66R: マスターが判定用 companion を新設した(第27回続14)。
#   _ラテン維持センチネル語根_20260725.tsv  列= band / 語根 / LATIN_IDENTITY
# 値そのものは同期バリデータ互換のため「未対応」のまま据え置く、という設計なので、
# こちらを「宣言された正典」として採用し、値からの推定と一致することを検証する。
# 一致しない場合はマスター側の意図と食い違っているので fail-closed で止める。
_sentinel_declared = None
for _cand in ('_ラテン維持センチネル語根_20260725.tsv',):
    if os.path.exists(LP(os.path.join(KM, _cand))):
        _sentinel_declared = set()
        for ln in pinned_text(_cand).splitlines():
            if ln.startswith('#'):
                continue
            ps = [p.strip() for p in ln.rstrip('\n').split('\t')]
            if len(ps) >= 3 and ps[1] and ps[2] == 'LATIN_IDENTITY':
                _sentinel_declared.add(circ(ps[1]))
        print(f"ラテン維持センチネル companion: {_cand} ({len(_sentinel_declared)}語根)")
        break
if _sentinel_declared is not None and _sentinel_declared != _sentinel_set:
    raise SystemExit(
        'ラテン維持センチネルの宣言とマップ値が不一致: '
        f'宣言のみ={sorted(_sentinel_declared - _sentinel_set)} / '
        f'マップ値のみ={sorted(_sentinel_set - _sentinel_declared)}'
    )
authority = {r: (r if r in _sentinel_set else disp.get(r, k))
             for r, k in master.items()}
if MASTER_LATIN_SENTINEL in set(authority.values()):
    raise SystemExit(
        f'Kanji master sentinel leaked into authority: {MASTER_LATIN_SENTINEL!r}'
    )
for _r in _sentinel_set:
    if authority.get(_r) != _r:
        raise SystemExit(f'latin-lock root lost its identity value: {_r!r}')
print(f"正本語根: {len(authority)} (識別子込み表示形 {len(disp)})")
print(f"ラテン固定(未対応=恒等値)の語根: {len(latin_sentinel_roots)} "
      f"{sorted(latin_sentinel_roots)}")

# --- 2) 語単位: 漢字注入_学習者版 ⟦…⟧ → word_kanji ---
# 2026-07-24 met同形異義修正(マスター裁定②案A): an/enをGRAMから除外。
# met/an/o(メタン)のanはアルカン接尾-aneで文法語尾でない→剥がすと裸met=甲に誤爆し
# met/i(置く)と衝突する。an/en非除去でmet/an=甲/an語幹を保持し裸metはmet/i/met/o由来=置。
# (成員-anも城/员ᴬ等でkanji化されるのが現行マスター描画=注入版に忠実)。
GRAM = {'o','a','i','e','u','n','j','oj','on','aj','as','is','os','us'}
wk_new = {}
bad = 0
valid_stem_nosl = set()
for ln in pinned_text('漢字注入_学習者版_20260620.txt').splitlines():
    m = re.match(r'^([^:⟦{]+)⟦([^⟧]+)⟧', ln.strip().lstrip('﻿'))
    if not m: continue
    dec = circ(m.group(1).strip()).replace('-', '')
    kj = circ(m.group(2).strip())
    dp = [p for p in dec.split('/') if p]
    kp = [p for p in kj.split('/') if p]
    # 見出しの「全部品」「末尾1部品を除く語幹」を正当キー集合に収集(第61R裁定,
    # 複数語句見出しも含む=61R実測手順と同一)
    if dp:
        valid_stem_nosl.add(''.join(p.lower() for p in dp))
        if len(dp) > 1:
            valid_stem_nosl.add(''.join(p.lower() for p in dp[:-1]))
    if len(dp) != len(kp) or not dp: bad += 1; continue
    # 語幹化(末尾文法語尾を両列から除去)
    while dp and dp[-1].lower() in GRAM and kp[-1].lower() == dp[-1].lower():
        dp.pop(); kp.pop()
    if not dp: continue
    # CJK文字を含まない語形は登録不要(ラテン素通しが正しい挙動)
    if not any(re.search(r'[⺀-鿿豈-﫿]', k) for k in kp):
        continue
    key = '/'.join(p.lower() for p in dp)
    if key in wk_new: continue  # 先勝ち(同語幹の重複派生)
    wk_new[key] = [[p.lower(), k] for p, k in zip(dp, kp)]
# 2026-07-24 第61R裁定の恒久化: 中間語幹の過収穫防止フィルタ。
# 例: but/an/on/o から末尾GRAM連続剥ぎで but/an が生まれると butano(語根but+ano)
# を丁an化する誤爆になる。キーのnosl(スラッシュ除去)が正当集合(=いずれかの見出しの
# 「全部品」or「末尾1部品を除いた語幹」)に一致するもののみ残す。
wk_new = {k: v for k, v in wk_new.items()
          if k.replace('/', '') in valid_stem_nosl}
print(f"語単位(注入版→word_kanji): {len(wk_new)} (形不一致スキップ {bad})")
print("  例:", {k: ''.join(g for _, g in v) for k, v in list(wk_new.items())[:5]})
amp = [k for k in wk_new if k.startswith('amplifik')]
print("  amplifik系:", {k: ''.join(g for _, g in wk_new[k]) for k in amp[:3]})
if bad:
    raise SystemExit(
        f"Kanji master resync aborted: {bad} injected forms have mismatched "
        "Esperanto/Kanji piece counts"
    )

# 2026-07-24 master adjudication ③: promil's pro is Latin pro(=per), kept latin
# like its pro/cent family; 因ᴾ(causal) was wrong.  When the injection master
# provides pro/mil (it does), the master render wins; the locally derived 因ᴾ
# pairs remain only as a fallback for older masters predating the 5E delta.
_final_5e_path = os.path.join(
    BASE, '_analysis_20260625', '_fake_coarse_5e_transition_review.json',
)
with open(LP(_final_5e_path), encoding='utf-8') as _fp:
    _final_5e = json.load(_fp)
validate_fake_coarse_5e_transition_review(_final_5e)
_promil_entry = _final_5e['entries'][0]
_promil_stem = '/'.join(
    piece for piece in _promil_entry['learner_decomposition'].split('/')
    if piece and piece not in GRAM
)
if _promil_entry.get('learner_line') != 53890 or _promil_stem != 'pro/mil':
    raise SystemExit(
        f'5E promil transition drift: stem={_promil_stem!r} '
        f'entry={_promil_entry!r}'
    )
if _promil_stem in wk_new:
    print(
        f"5E pro/mil: injection master provides {wk_new[_promil_stem]} "
        "(master authority; derived fallback unused)"
    )
else:
    _promil_pairs = [
        ['pro', authority.get('pro')],
        ['mil', authority.get('mil')],
    ]
    if _promil_pairs != [['pro', '因ᴾ'], ['mil', '千']]:
        raise SystemExit(
            f'5E promil Kanji fallback authority drift: pairs={_promil_pairs!r}'
        )
    wk_new[_promil_stem] = _promil_pairs
    print(f"5E reviewed word_kanji fallback: {_promil_stem} -> {_promil_pairs}")

# The approved assignment revision is independent of the historical snapshot.
# Keep other roots and all decomposition keys exactly as supplied by authority.
from reviewed_las_assignment import migrate_root_map, migrate_word_pairs
authority = migrate_root_map(authority)
wk_new = migrate_word_pairs(wk_new)
from reviewed_fruit_priority_assignment import (
    migrate_root_map as migrate_fruit_priority_roots,
    migrate_word_pairs as migrate_fruit_priority_words,
)
authority = migrate_fruit_priority_roots(authority)
wk_new = migrate_fruit_priority_words(wk_new)
from reviewed_at_sync import (
    migrate_root_map as migrate_reviewed_local_roots,
    migrate_word_pairs as migrate_reviewed_local_words,
)
authority = migrate_reviewed_local_roots(authority)
wk_new = migrate_reviewed_local_words(wk_new)
from reviewed_mirror_identifiers import (
    migrate_root_map as migrate_reviewed_mirror_roots,
    migrate_word_pairs as migrate_reviewed_mirror_words,
)
authority = migrate_reviewed_mirror_roots(authority)
wk_new = migrate_reviewed_mirror_words(wk_new)
from reviewed_stafilokok_assignment import (
    migrate_root_map as migrate_stafilokok_roots,
    migrate_word_pairs as migrate_stafilokok_words,
)
authority = migrate_stafilokok_roots(authority)
wk_new = migrate_stafilokok_words(wk_new)
from reviewed_four_shared_assignments import (
    migrate_root_map as migrate_four_shared_roots,
    migrate_word_pairs as migrate_four_shared_words,
)
authority = migrate_four_shared_roots(authority)
wk_new = migrate_four_shared_words(wk_new)
from reviewed_uve_assignments import (
    migrate_root_map as migrate_uve_roots,
    migrate_word_pairs as migrate_uve_words,
)
authority = migrate_uve_roots(authority)
wk_new = migrate_uve_words(wk_new)
from reviewed_observatori_assignment import (
    migrate_root_map as migrate_observatori_roots,
    migrate_word_pairs as migrate_observatori_words,
)
authority = migrate_observatori_roots(authority)
wk_new = migrate_observatori_words(wk_new)
from reviewed_three_short_assignments import (
    migrate_root_map as migrate_three_short_roots,
    migrate_word_pairs as migrate_three_short_words,
)
authority = migrate_three_short_roots(authority)
wk_new = migrate_three_short_words(wk_new)
from reviewed_protez_ranc_assignments import (
    migrate_root_map as migrate_protez_ranc_roots,
    migrate_word_pairs as migrate_protez_ranc_words,
)
authority = migrate_protez_ranc_roots(authority)
wk_new = migrate_protez_ranc_words(wk_new)
from reviewed_four_root_assignments import (
    migrate_root_map as migrate_four_root_roots,
    migrate_word_pairs as migrate_four_root_words,
)
authority = migrate_four_root_roots(authority)
wk_new = migrate_four_root_words(wk_new)
from reviewed_sutur_fraj_assignments import (
    migrate_root_map as migrate_sutur_fraj_roots,
    migrate_word_pairs as migrate_sutur_fraj_words,
)
authority = migrate_sutur_fraj_roots(authority)
wk_new = migrate_sutur_fraj_words(wk_new)
from reviewed_nostalgi_onk_fortres_assignments import (
    migrate_root_map as migrate_nof_roots,
    migrate_word_pairs as migrate_nof_words,
)
authority = migrate_nof_roots(authority)
wk_new = migrate_nof_words(wk_new)
from reviewed_satir_assignment import (
    migrate_root_map as migrate_satir_roots,
    migrate_word_pairs as migrate_satir_words,
)
authority = migrate_satir_roots(authority)
wk_new = migrate_satir_words(wk_new)
from reviewed_sperm_distinction import migrate_root_map as migrate_sperm_roots, migrate_word_pairs as migrate_sperm_words
authority = migrate_sperm_roots(authority)
wk_new = migrate_sperm_words(wk_new)
from reviewed_dot_greft import migrate_root_map as migrate_dot_greft_roots, migrate_word_pairs as migrate_dot_greft_words
authority = migrate_dot_greft_roots(authority)
wk_new = migrate_dot_greft_words(wk_new)
from reviewed_six_assignments import migrate_root_map as migrate_six_roots, migrate_word_pairs as migrate_six_words
authority = migrate_six_roots(authority)
wk_new = migrate_six_words(wk_new)
from reviewed_mikrob_diafragm import migrate_root_map as migrate_mikrob_diafragm_roots, migrate_word_pairs as migrate_mikrob_diafragm_words
authority = migrate_mikrob_diafragm_roots(authority)
wk_new = migrate_mikrob_diafragm_words(wk_new)
from reviewed_tril_sfinks_alcion import migrate_root_map as migrate_tril_sfinks_alcion_roots, migrate_word_pairs as migrate_tril_sfinks_alcion_words
authority = migrate_tril_sfinks_alcion_roots(authority)
wk_new = migrate_tril_sfinks_alcion_words(wk_new)
from reviewed_anksi import migrate_root_map as migrate_anksi_roots, migrate_word_pairs as migrate_anksi_words
authority = migrate_anksi_roots(authority)
wk_new = migrate_anksi_words(wk_new)
from reviewed_shtip_pensi_sankci import migrate_root_map as migrate_shtip_pensi_sankci_roots, migrate_word_pairs as migrate_shtip_pensi_sankci_words
authority = migrate_shtip_pensi_sankci_roots(authority)
wk_new = migrate_shtip_pensi_sankci_words(wk_new)
from reviewed_four_assignments import migrate_root_map as migrate_four_assignments_roots, migrate_word_pairs as migrate_four_assignments_words
authority = migrate_four_assignments_roots(authority)
wk_new = migrate_four_assignments_words(wk_new)
from reviewed_armatur_reeds import migrate_root_map as migrate_armatur_reeds_roots, migrate_word_pairs as migrate_armatur_reeds_words
authority = migrate_armatur_reeds_roots(authority)
wk_new = migrate_armatur_reeds_words(wk_new)
from reviewed_letargi import migrate_root_map as migrate_letargi_roots, migrate_word_pairs as migrate_letargi_words
authority = migrate_letargi_roots(authority)
wk_new = migrate_letargi_words(wk_new)
from reviewed_madz_tribord import migrate_root_map as migrate_madz_tribord_roots, migrate_word_pairs as migrate_madz_tribord_words
authority = migrate_madz_tribord_roots(authority)
wk_new = migrate_madz_tribord_words(wk_new)
from reviewed_shmalc_sfeg import migrate_root_map as migrate_shmalc_sfeg_roots, migrate_word_pairs as migrate_shmalc_sfeg_words
authority = migrate_shmalc_sfeg_roots(authority)
wk_new = migrate_shmalc_sfeg_words(wk_new)
from reviewed_klarion import migrate_root_map as migrate_klarion_roots, migrate_word_pairs as migrate_klarion_words
authority = migrate_klarion_roots(authority)
wk_new = migrate_klarion_words(wk_new)
from reviewed_sozi_fobi import migrate_root_map as migrate_sozi_fobi_roots, migrate_word_pairs as migrate_sozi_fobi_words
authority = migrate_sozi_fobi_roots(authority)
wk_new = migrate_sozi_fobi_words(wk_new)
from reviewed_stal import migrate_root_map as migrate_stal_roots, migrate_word_pairs as migrate_stal_words
authority = migrate_stal_roots(authority)
wk_new = migrate_stal_words(wk_new)
from reviewed_fuz_20261029 import migrate_root_map as migrate_fuz_roots, migrate_word_pairs as migrate_fuz_words
authority = migrate_fuz_roots(authority)
wk_new = migrate_fuz_words(wk_new)
from reviewed_ligatur_20261031 import migrate_root_map as migrate_ligatur_roots, migrate_word_pairs as migrate_ligatur_words
authority = migrate_ligatur_roots(authority)
wk_new = migrate_ligatur_words(wk_new)
from reviewed_adopted_20261101 import migrate_root_map as migrate_adopted_roots, migrate_word_pairs as migrate_adopted_words
authority = migrate_adopted_roots(authority)
wk_new = migrate_adopted_words(wk_new)
from reviewed_eufori_sofism_20261102 import migrate_root_map as migrate_eufori_sofism_roots, migrate_word_pairs as migrate_eufori_sofism_words
authority = migrate_eufori_sofism_roots(authority)
wk_new = migrate_eufori_sofism_words(wk_new)
from reviewed_hibisk_20261102 import migrate_root_map as migrate_hibisk_roots, migrate_word_pairs as migrate_hibisk_words
authority = migrate_hibisk_roots(authority)
wk_new = migrate_hibisk_words(wk_new)
from reviewed_four_assignments_20261106 import migrate_root_map as migrate_four_20261106_roots, migrate_word_pairs as migrate_four_20261106_words
authority = migrate_four_20261106_roots(authority)
wk_new = migrate_four_20261106_words(wk_new)
from reviewed_three_assignments_20261107 import migrate_root_map as migrate_three_20261107_roots, migrate_word_pairs as migrate_three_20261107_words
authority = migrate_three_20261107_roots(authority)
wk_new = migrate_three_20261107_words(wk_new)
from reviewed_five_assignments_20261107 import migrate_root_map as migrate_five_20261107_roots, migrate_word_pairs as migrate_five_20261107_words
authority = migrate_five_20261107_roots(authority)
wk_new = migrate_five_20261107_words(wk_new)
from reviewed_three_shared_assignments_20261107 import migrate_root_map as migrate_three_shared_20261107_roots, migrate_word_pairs as migrate_three_shared_20261107_words
authority = migrate_three_shared_20261107_roots(authority)
wk_new = migrate_three_shared_20261107_words(wk_new)
from reviewed_infest_20261107 import migrate_root_map as migrate_infest_20261107_roots, migrate_word_pairs as migrate_infest_20261107_words
authority = migrate_infest_20261107_roots(authority)
wk_new = migrate_infest_20261107_words(wk_new)
from reviewed_frog_20261107 import migrate_root_map as migrate_frog_20261107_roots, migrate_word_pairs as migrate_frog_20261107_words
authority = migrate_frog_20261107_roots(authority)
wk_new = migrate_frog_20261107_words(wk_new)
from reviewed_mitoz_20261108 import migrate_root_map as migrate_mitoz_20261108_roots, migrate_word_pairs as migrate_mitoz_20261108_words
authority = migrate_mitoz_20261108_roots(authority)
wk_new = migrate_mitoz_20261108_words(wk_new)
from reviewed_spekulativ_20261108 import migrate_root_map as migrate_spekulativ_20261108_roots, migrate_word_pairs as migrate_spekulativ_20261108_words
authority = migrate_spekulativ_20261108_roots(authority)
wk_new = migrate_spekulativ_20261108_words(wk_new)
from reviewed_invit_20261111 import migrate_root_map as migrate_invit_20261111_roots, migrate_word_pairs as migrate_invit_20261111_words
authority = migrate_invit_20261111_roots(authority)
wk_new = migrate_invit_20261111_words(wk_new)
from reviewed_vermicel_pivot_20261112 import migrate_root_map as migrate_vermicel_pivot_20261112_roots, migrate_word_pairs as migrate_vermicel_pivot_20261112_words
authority = migrate_vermicel_pivot_20261112_roots(authority)
wk_new = migrate_vermicel_pivot_20261112_words(wk_new)
from reviewed_admir_20261113 import migrate_root_map as migrate_admir_20261113_roots, migrate_word_pairs as migrate_admir_20261113_words
authority = migrate_admir_20261113_roots(authority)
wk_new = migrate_admir_20261113_words(wk_new)
from reviewed_inteligent_20261113 import migrate_root_map as migrate_inteligent_20261113_roots, migrate_word_pairs as migrate_inteligent_20261113_words
authority = migrate_inteligent_20261113_roots(authority)
wk_new = migrate_inteligent_20261113_words(wk_new)
from reviewed_inund_20261113 import migrate_root_map as migrate_inund_20261113_roots, migrate_word_pairs as migrate_inund_20261113_words
authority = migrate_inund_20261113_roots(authority)
wk_new = migrate_inund_20261113_words(wk_new)
from reviewed_masag_pauz_20261114 import migrate_root_map as migrate_masag_pauz_20261114_roots, migrate_word_pairs as migrate_masag_pauz_20261114_words
authority = migrate_masag_pauz_20261114_roots(authority)
wk_new = migrate_masag_pauz_20261114_words(wk_new)
from reviewed_gajn_sor_20261114 import migrate_root_map as migrate_gajn_sor_20261114_roots, migrate_word_pairs as migrate_gajn_sor_20261114_words
authority = migrate_gajn_sor_20261114_roots(authority)
wk_new = migrate_gajn_sor_20261114_words(wk_new)
from reviewed_sakristi_sambuk_svarm_20261114 import migrate_root_map as migrate_sakristi_sambuk_svarm_20261114_roots, migrate_word_pairs as migrate_sakristi_sambuk_svarm_20261114_words
authority = migrate_sakristi_sambuk_svarm_20261114_roots(authority)
wk_new = migrate_sakristi_sambuk_svarm_20261114_words(wk_new)
from reviewed_beton_20261114 import migrate_root_map as migrate_beton_20261114_roots, migrate_word_pairs as migrate_beton_20261114_words
authority = migrate_beton_20261114_roots(authority)
wk_new = migrate_beton_20261114_words(wk_new)
from reviewed_ego_20261115 import migrate_root_map as migrate_ego_20261115_roots, migrate_word_pairs as migrate_ego_20261115_words
authority = migrate_ego_20261115_roots(authority)
wk_new = migrate_ego_20261115_words(wk_new)
from reviewed_rekrut_20261115 import migrate_root_map as migrate_rekrut_20261115_roots, migrate_word_pairs as migrate_rekrut_20261115_words
authority = migrate_rekrut_20261115_roots(authority)
wk_new = migrate_rekrut_20261115_words(wk_new)
from reviewed_grenat_20261115 import migrate_root_map as migrate_grenat_20261115_roots, migrate_word_pairs as migrate_grenat_20261115_words
authority = migrate_grenat_20261115_roots(authority)
wk_new = migrate_grenat_20261115_words(wk_new)
from reviewed_saum_ampol_20261115 import migrate_root_map as migrate_saum_ampol_20261115_roots, migrate_word_pairs as migrate_saum_ampol_20261115_words
authority = migrate_saum_ampol_20261115_roots(authority)
wk_new = migrate_saum_ampol_20261115_words(wk_new)
from reviewed_kvorum_20261115 import migrate_root_map as migrate_kvorum_20261115_roots, migrate_word_pairs as migrate_kvorum_20261115_words
authority = migrate_kvorum_20261115_roots(authority)
wk_new = migrate_kvorum_20261115_words(wk_new)
from reviewed_desegn_piktur_20261116 import migrate_root_map as migrate_desegn_piktur_20261116_roots, migrate_word_pairs as migrate_desegn_piktur_20261116_words
authority = migrate_desegn_piktur_20261116_roots(authority)
wk_new = migrate_desegn_piktur_20261116_words(wk_new)
from reviewed_flan_20261118 import migrate_root_map as migrate_flan_20261118_roots, migrate_word_pairs as migrate_flan_20261118_words
authority = migrate_flan_20261118_roots(authority)
wk_new = migrate_flan_20261118_words(wk_new)
from reviewed_aline_ekvator_20261118 import migrate_root_map as migrate_aline_ekvator_20261118_roots, migrate_word_pairs as migrate_aline_ekvator_20261118_words
authority = migrate_aline_ekvator_20261118_roots(authority)
wk_new = migrate_aline_ekvator_20261118_words(wk_new)
from reviewed_halofit_deodar_20261120 import migrate_root_map as migrate_halofit_deodar_20261120_roots, migrate_word_pairs as migrate_halofit_deodar_20261120_words
authority = migrate_halofit_deodar_20261120_roots(authority)
wk_new = migrate_halofit_deodar_20261120_words(wk_new)
from reviewed_duk_20261120 import migrate_root_map as migrate_duk_20261120_roots, migrate_word_pairs as migrate_duk_20261120_words
authority = migrate_duk_20261120_roots(authority)
wk_new = migrate_duk_20261120_words(wk_new)
from reviewed_hektar_dig_20261120 import migrate_root_map as migrate_hektar_dig_20261120_roots, migrate_word_pairs as migrate_hektar_dig_20261120_words
authority = migrate_hektar_dig_20261120_roots(authority)
wk_new = migrate_hektar_dig_20261120_words(wk_new)
from reviewed_korsak_hematit_20261121 import migrate_root_map as migrate_korsak_hematit_20261121_roots, migrate_word_pairs as migrate_korsak_hematit_20261121_words
authority = migrate_korsak_hematit_20261121_roots(authority)
wk_new = migrate_korsak_hematit_20261121_words(wk_new)
from reviewed_unci_fenikopter_20261123 import migrate_root_map as migrate_unci_fenikopter_20261123_roots, migrate_word_pairs as migrate_unci_fenikopter_20261123_words
authority = migrate_unci_fenikopter_20261123_roots(authority)
wk_new = migrate_unci_fenikopter_20261123_words(wk_new)
from reviewed_polen_otari_pakiderm_20261123 import migrate_root_map as migrate_polen_otari_pakiderm_20261123_roots, migrate_word_pairs as migrate_polen_otari_pakiderm_20261123_words
authority = migrate_polen_otari_pakiderm_20261123_roots(authority)
wk_new = migrate_polen_otari_pakiderm_20261123_words(wk_new)
from reviewed_singleton_identifiers_20261123 import migrate_root_map as migrate_singleton_identifiers_20261123_roots, migrate_word_pairs as migrate_singleton_identifiers_20261123_words
authority = migrate_singleton_identifiers_20261123_roots(authority)
wk_new = migrate_singleton_identifiers_20261123_words(wk_new)
from reviewed_five_root_displays_20261123 import migrate_root_map as migrate_five_root_displays_20261123_roots, migrate_word_pairs as migrate_five_root_displays_20261123_words
authority = migrate_five_root_displays_20261123_roots(authority)
wk_new = migrate_five_root_displays_20261123_words(wk_new)
from reviewed_university_reindeer_20261123 import migrate_root_map as migrate_university_reindeer_20261123_roots, migrate_word_pairs as migrate_university_reindeer_20261123_words
authority = migrate_university_reindeer_20261123_roots(authority)
wk_new = migrate_university_reindeer_20261123_words(wk_new)
from reviewed_apotek_20261124 import migrate_root_map as migrate_apotek_20261124_roots, migrate_word_pairs as migrate_apotek_20261124_words
authority = migrate_apotek_20261124_roots(authority)
wk_new = migrate_apotek_20261124_words(wk_new)
from reviewed_banjan_farmaci_20261124 import migrate_root_map as migrate_banjan_farmaci_20261124_roots, migrate_word_pairs as migrate_banjan_farmaci_20261124_words
authority = migrate_banjan_farmaci_20261124_roots(authority)
wk_new = migrate_banjan_farmaci_20261124_words(wk_new)
from reviewed_kari_karton_20261124 import migrate_root_map as migrate_kari_karton_20261124_roots, migrate_word_pairs as migrate_kari_karton_20261124_words
authority = migrate_kari_karton_20261124_roots(authority)
wk_new = migrate_kari_karton_20261124_words(wk_new)
from reviewed_antarkt_20261125 import migrate_root_map as migrate_antarkt_20261125_roots, migrate_word_pairs as migrate_antarkt_20261125_words
authority = migrate_antarkt_20261125_roots(authority)
wk_new = migrate_antarkt_20261125_words(wk_new)
from reviewed_strob_miceli_bradip_20261125 import migrate_root_map as migrate_strob_miceli_bradip_20261125_roots, migrate_word_pairs as migrate_strob_miceli_bradip_20261125_words
authority = migrate_strob_miceli_bradip_20261125_roots(authority)
wk_new = migrate_strob_miceli_bradip_20261125_words(wk_new)
from reviewed_robur_futbal_20261127 import migrate_root_map as migrate_robur_futbal_20261127_roots, migrate_word_pairs as migrate_robur_futbal_20261127_words
authority = migrate_robur_futbal_20261127_roots(authority)
wk_new = migrate_robur_futbal_20261127_words(wk_new)
from reviewed_dafodil_kontralt_20261128 import migrate_root_map as migrate_dafodil_kontralt_20261128_roots, migrate_word_pairs as migrate_dafodil_kontralt_20261128_words
authority = migrate_dafodil_kontralt_20261128_roots(authority)
wk_new = migrate_dafodil_kontralt_20261128_words(wk_new)
from reviewed_aplaud_satelit_licen_20261128 import migrate_root_map as migrate_aplaud_satelit_licen_20261128_roots, migrate_word_pairs as migrate_aplaud_satelit_licen_20261128_words
authority = migrate_aplaud_satelit_licen_20261128_roots(authority)
wk_new = migrate_aplaud_satelit_licen_20261128_words(wk_new)
from reviewed_bibliotek_20261128 import migrate_root_map as migrate_bibliotek_20261128_roots, migrate_word_pairs as migrate_bibliotek_20261128_words
authority = migrate_bibliotek_20261128_roots(authority)
wk_new = migrate_bibliotek_20261128_words(wk_new)
from reviewed_kastane_four_20261128 import migrate_root_map as migrate_kastane_four_20261128_roots, migrate_word_pairs as migrate_kastane_four_20261128_words
from reviewed_malus_four_20261128 import migrate_root_map as migrate_malus_four_20261128_roots, migrate_word_pairs as migrate_malus_four_20261128_words
from reviewed_gosipi_legend_20261128 import migrate_root_map as migrate_gosipi_legend_20261128_roots, migrate_word_pairs as migrate_gosipi_legend_20261128_words
from reviewed_tazet_six_20261128 import migrate_root_map as migrate_tazet_six_20261128_roots, migrate_word_pairs as migrate_tazet_six_20261128_words
from reviewed_karcin_four_20261129 import migrate_root_map as migrate_karcin_four_20261129_roots, migrate_word_pairs as migrate_karcin_four_20261129_words
from reviewed_teleskop_eleven_20261129 import migrate_root_map as migrate_teleskop_eleven_20261129_roots, migrate_word_pairs as migrate_teleskop_eleven_20261129_words
from reviewed_centimetr_three_20261129 import migrate_root_map as migrate_centimetr_three_20261129_roots, migrate_word_pairs as migrate_centimetr_three_20261129_words
from reviewed_rose_pine_eight_20261129 import migrate_root_map as migrate_rose_pine_eight_20261129_roots, migrate_word_pairs as migrate_rose_pine_eight_20261129_words
from reviewed_instinkt_moth_eleven_20261129 import migrate_root_map as migrate_instinkt_moth_eleven_20261129_roots, migrate_word_pairs as migrate_instinkt_moth_eleven_20261129_words
from reviewed_mushrooms_20261201 import migrate_root_map as migrate_mushrooms_20261201_roots, migrate_word_pairs as migrate_mushrooms_20261201_words
from reviewed_six_and_anticiklon_20261201 import migrate_root_map as migrate_six_and_anticiklon_20261201_roots, migrate_word_pairs as migrate_six_and_anticiklon_20261201_words
from reviewed_weather_five_20261202 import migrate_root_map as migrate_weather_five_20261202_roots, migrate_word_pairs as migrate_weather_five_20261202_words
from reviewed_kalosom_three_20261203 import migrate_root_map as migrate_kalosom_three_20261203_roots, migrate_word_pairs as migrate_kalosom_three_20261203_words
from reviewed_harpal_three_20261205 import migrate_root_map as migrate_harpal_three_20261205_roots, migrate_word_pairs as migrate_harpal_three_20261205_words
from reviewed_beetles_orangutans_temperament_20261205 import migrate_root_map as migrate_beetles_orangutans_temperament_20261205_roots, migrate_word_pairs as migrate_beetles_orangutans_temperament_20261205_words
from reviewed_smilodont_parlament_20261205 import migrate_root_map as migrate_smilodont_parlament_20261205_roots, migrate_word_pairs as migrate_smilodont_parlament_20261205_words
from reviewed_taksodi_20261205 import migrate_root_map as migrate_taksodi_20261205_roots, migrate_word_pairs as migrate_taksodi_20261205_words
from reviewed_ksestobi_20261206 import migrate_root_map as migrate_ksestobi_20261206_roots, migrate_word_pairs as migrate_ksestobi_20261206_words
from reviewed_sorp_six_20261206 import migrate_root_map as migrate_sorp_six_20261206_roots, migrate_word_pairs as migrate_sorp_six_20261206_words
from reviewed_antifraz_three_20261206 import migrate_root_map as migrate_antifraz_three_20261206_roots, migrate_word_pairs as migrate_antifraz_three_20261206_words
from reviewed_biont_four_20261206 import migrate_root_map as migrate_biont_four_20261206_roots, migrate_word_pairs as migrate_biont_four_20261206_words
from reviewed_geotrup_izo_20261206 import migrate_root_map as migrate_geotrup_izo_20261206_roots, migrate_word_pairs as migrate_geotrup_izo_20261206_words
from reviewed_dromi_triceratop_20261207 import migrate_root_map as migrate_dromi_triceratop_20261207_roots, migrate_word_pairs as migrate_dromi_triceratop_20261207_words
from reviewed_muskarden_anodont_20261211 import migrate_root_map as migrate_muskarden_anodont_20261211_roots, migrate_word_pairs as migrate_muskarden_anodont_20261211_words
from reviewed_serval_anod_20261211 import migrate_root_map as migrate_serval_anod_20261211_roots, migrate_word_pairs as migrate_serval_anod_20261211_words
from reviewed_spat_tsetse_20261211 import migrate_root_map as migrate_spat_tsetse_20261211_roots, migrate_word_pairs as migrate_spat_tsetse_20261211_words
from reviewed_paleont_vukeri_20261212 import migrate_root_map as migrate_paleont_vukeri_20261212_roots, migrate_word_pairs as migrate_paleont_vukeri_20261212_words
from reviewed_holoste_onkocerk_20261212 import migrate_root_map as migrate_holoste_onkocerk_20261212_roots, migrate_word_pairs as migrate_holoste_onkocerk_20261212_words
from reviewed_skafark_20261212 import migrate_root_map as migrate_skafark_20261212_roots, migrate_word_pairs as migrate_skafark_20261212_words
from reviewed_deer_vine_20261212 import migrate_root_map as migrate_deer_vine_20261212_roots, migrate_word_pairs as migrate_deer_vine_20261212_words
from reviewed_engineer_saccharide_20261212 import migrate_root_map as migrate_engineer_saccharide_20261212_roots, migrate_word_pairs as migrate_engineer_saccharide_20261212_words
from reviewed_tang_twelve_20261212 import migrate_root_map as migrate_tang_twelve_20261212_roots, migrate_word_pairs as migrate_tang_twelve_20261212_words
from reviewed_kredit_trilobit_20261213 import migrate_root_map as migrate_kredit_trilobit_20261213_roots, migrate_word_pairs as migrate_kredit_trilobit_20261213_words
from reviewed_kredit_audio_20261213 import migrate_root_map as migrate_kredit_audio_20261213_roots, migrate_word_pairs as migrate_kredit_audio_20261213_words
from reviewed_megateri_20261213 import migrate_root_map as migrate_megateri_20261213_roots, migrate_word_pairs as migrate_megateri_20261213_words
from reviewed_latir_20261213 import migrate_root_map as migrate_latir_20261213_roots, migrate_word_pairs as migrate_latir_20261213_words
from reviewed_termometr_20261213 import migrate_root_map as migrate_termometr_20261213_roots, migrate_word_pairs as migrate_termometr_20261213_words
from reviewed_regul_20261213 import migrate_root_map as migrate_regul_20261213_roots, migrate_word_pairs as migrate_regul_20261213_words
from reviewed_venado_20261213 import migrate_root_map as migrate_venado_20261213_roots, migrate_word_pairs as migrate_venado_20261213_words
from reviewed_glacier_20261213 import migrate_root_map as migrate_glacier_20261213_roots, migrate_word_pairs as migrate_glacier_20261213_words
from reviewed_sequoia_20261213 import migrate_root_map as migrate_sequoia_20261213_roots, migrate_word_pairs as migrate_sequoia_20261213_words
from reviewed_grouse_20261214 import migrate_root_map as migrate_grouse_20261214_roots, migrate_word_pairs as migrate_grouse_20261214_words
from reviewed_meter_20261216 import migrate_root_map as migrate_meter_20261216_roots, migrate_word_pairs as migrate_meter_20261216_words
from reviewed_ephedra_20261216 import migrate_root_map as migrate_ephedra_20261216_roots, migrate_word_pairs as migrate_ephedra_20261216_words
from reviewed_anti_20261216 import migrate_root_map as migrate_anti_20261216_roots, migrate_word_pairs as migrate_anti_20261216_words
from reviewed_pouch_20261216 import migrate_root_map as migrate_pouch_20261216_roots, migrate_word_pairs as migrate_pouch_20261216_words
from reviewed_anti_bio_20261217 import migrate_root_map as migrate_anti_bio_20261217_roots, migrate_word_pairs as migrate_anti_bio_20261217_words
from reviewed_logi_eight_20261217 import migrate_root_map as migrate_logi_eight_20261217_roots, migrate_word_pairs as migrate_logi_eight_20261217_words
from reviewed_gazelle_seven_20261217 import migrate_root_map as migrate_gazelle_seven_20261217_roots, migrate_word_pairs as migrate_gazelle_seven_20261217_words
from reviewed_indic_navigation_20261217 import migrate_root_map as migrate_indic_navigation_20261217_roots, migrate_word_pairs as migrate_indic_navigation_20261217_words
from reviewed_particles_birds_20261217 import migrate_root_map as migrate_particles_birds_20261217_roots, migrate_word_pairs as migrate_particles_birds_20261217_words
from reviewed_wings_birds_20261218 import migrate_root_map as migrate_wings_birds_20261218_roots, migrate_word_pairs as migrate_wings_birds_20261218_words
from reviewed_aircraft_finches_20261218 import migrate_root_map as migrate_aircraft_finches_20261218_roots, migrate_word_pairs as migrate_aircraft_finches_20261218_words
from reviewed_grasses_seals_20261219 import migrate_root_map as migrate_grasses_seals_20261219_roots, migrate_word_pairs as migrate_grasses_seals_20261219_words
from reviewed_anti_alignment_20261219 import migrate_root_map as migrate_anti_alignment_20261219_roots, migrate_word_pairs as migrate_anti_alignment_20261219_words
from reviewed_particles_poaceae_20261219 import migrate_root_map as migrate_particles_poaceae_20261219_roots, migrate_word_pairs as migrate_particles_poaceae_20261219_words
from reviewed_anaerobi_manometr_20261219 import migrate_root_map as migrate_anaerobi_manometr_20261219_roots, migrate_word_pairs as migrate_anaerobi_manometr_20261219_words
from reviewed_bonvol_five_20261219 import migrate_root_map as migrate_bonvol_five_20261219_roots, migrate_word_pairs as migrate_bonvol_five_20261219_words
from reviewed_chemistry_ten_20261219 import migrate_root_map as migrate_chemistry_ten_20261219_roots, migrate_word_pairs as migrate_chemistry_ten_20261219_words
from reviewed_ortografi_seven_20261220 import migrate_root_map as migrate_ortografi_seven_20261220_roots, migrate_word_pairs as migrate_ortografi_seven_20261220_words
from reviewed_antlion_four_20261220 import migrate_root_map as migrate_antlion_four_20261220_roots, migrate_word_pairs as migrate_antlion_four_20261220_words
from reviewed_rhino_six_20261220 import migrate_root_map as migrate_rhino_six_20261220_roots, migrate_word_pairs as migrate_rhino_six_20261220_words
from reviewed_kokolit_four_20261220 import migrate_root_map as migrate_kokolit_four_20261220_roots, migrate_word_pairs as migrate_kokolit_four_20261220_words
from reviewed_trap_two_20261220 import migrate_root_map as migrate_trap_two_20261220_roots, migrate_word_pairs as migrate_trap_two_20261220_words
from reviewed_resin_iz_20261220 import migrate_root_map as migrate_resin_iz_20261220_roots, migrate_word_pairs as migrate_resin_iz_20261220_words
from reviewed_pod_optics_20261220 import migrate_root_map as migrate_pod_optics_20261220_roots, migrate_word_pairs as migrate_pod_optics_20261220_words
from reviewed_but_simpati_20261220 import migrate_root_map as migrate_but_simpati_20261220_roots, migrate_word_pairs as migrate_but_simpati_20261220_words
from reviewed_seed_twelve_20261221 import migrate_root_map as migrate_seed_twelve_20261221_roots, migrate_word_pairs as migrate_seed_twelve_20261221_words
from reviewed_formi_nine_20261221 import migrate_root_map as migrate_formi_nine_20261221_roots, migrate_word_pairs as migrate_formi_nine_20261221_words
from reviewed_condor_20261221 import migrate_root_map as migrate_condor_20261221_roots, migrate_word_pairs as migrate_condor_20261221_words
from reviewed_raflezi_five_20261224 import migrate_root_map as migrate_raflezi_five_20261224_roots, migrate_word_pairs as migrate_raflezi_five_20261224_words
from reviewed_naft_20261224 import migrate_root_map as migrate_naft_20261224_roots, migrate_word_pairs as migrate_naft_20261224_words
from reviewed_nine_20261226 import migrate_root_map as migrate_nine_20261226_roots, migrate_word_pairs as migrate_nine_20261226_words
from reviewed_dafn_20261227 import migrate_root_map as migrate_dafn_20261227_roots, migrate_word_pairs as migrate_dafn_20261227_words
from reviewed_logi_20261227 import migrate_root_map as migrate_logi_20261227_roots, migrate_word_pairs as migrate_logi_20261227_words
from reviewed_heir_20261227 import migrate_root_map as migrate_heir_20261227_roots, migrate_word_pairs as migrate_heir_20261227_words
from reviewed_diil_20261228 import migrate_word_pairs as migrate_diil_20261228_words
from reviewed_inherit9_20261228 import migrate_root_map as migrate_inherit9_20261228_roots, migrate_word_pairs as migrate_inherit9_20261228_words
from reviewed_short16_20261228 import migrate_root_map as migrate_short16_20261228_roots, migrate_word_pairs as migrate_short16_20261228_words
from reviewed_lens17_20261228 import migrate_root_map as migrate_lens17_20261228_roots, migrate_word_pairs as migrate_lens17_20261228_words
from reviewed_free114_20261229 import migrate_root_map as migrate_free114_20261229_roots, migrate_word_pairs as migrate_free114_20261229_words
from reviewed_arke8_20261229 import migrate_root_map as migrate_arke8_20261229_roots, migrate_word_pairs as migrate_arke8_20261229_words
from reviewed_hipo9_20261229 import migrate_root_map as migrate_hipo9_20261229_roots, migrate_word_pairs as migrate_hipo9_20261229_words
from reviewed_photo3_20261229 import migrate_root_map as migrate_photo3_20261229_roots, migrate_word_pairs as migrate_photo3_20261229_words
from reviewed_fag29_20261229 import migrate_root_map as migrate_fag29_20261229_roots, migrate_word_pairs as migrate_fag29_20261229_words
from reviewed_naut30_20261230 import migrate_root_map as migrate_naut30_20261230_roots, migrate_word_pairs as migrate_naut30_20261230_words
from reviewed_lip8_20261230 import migrate_root_map as migrate_lip8_20261230_roots, migrate_word_pairs as migrate_lip8_20261230_words
from reviewed_om19_20261230 import migrate_root_map as migrate_om19_20261230_roots, migrate_word_pairs as migrate_om19_20261230_words
from reviewed_om8_20261230 import migrate_root_map as migrate_om8_20261230_roots, migrate_word_pairs as migrate_om8_20261230_words
from reviewed_sap4_20261230 import migrate_root_map as migrate_sap4_20261230_roots, migrate_word_pairs as migrate_sap4_20261230_words
from reviewed_mem6_20261230 import migrate_root_map as migrate_mem6_20261230_roots, migrate_word_pairs as migrate_mem6_20261230_words
from reviewed_fen1_20261230 import migrate_root_map as migrate_fen1_20261230_roots, migrate_word_pairs as migrate_fen1_20261230_words
from reviewed_mei2_20261230 import migrate_root_map as migrate_mei2_20261230_roots, migrate_word_pairs as migrate_mei2_20261230_words
from reviewed_tet6_20261230 import migrate_root_map as migrate_tet6_20261230_roots, migrate_word_pairs as migrate_tet6_20261230_words
from reviewed_flower8_20270101 import migrate_root_map as migrate_flower8_20270101_roots, migrate_word_pairs as migrate_flower8_20270101_words
from reviewed_inter3_20270102 import migrate_root_map as migrate_inter3_20270102_roots, migrate_word_pairs as migrate_inter3_20270102_words
from reviewed_prof4_20270102 import migrate_root_map as migrate_prof4_20270102_roots, migrate_word_pairs as migrate_prof4_20270102_words
from reviewed_wing2_20270103 import migrate_root_map as migrate_wing2_20270103_roots, migrate_word_pairs as migrate_wing2_20270103_words
authority = migrate_kastane_four_20261128_roots(authority)
authority = migrate_malus_four_20261128_roots(authority)
authority = migrate_gosipi_legend_20261128_roots(authority)
authority = migrate_tazet_six_20261128_roots(authority)
authority = migrate_karcin_four_20261129_roots(authority)
authority = migrate_teleskop_eleven_20261129_roots(authority)
authority = migrate_centimetr_three_20261129_roots(authority)
authority = migrate_rose_pine_eight_20261129_roots(authority)
authority = migrate_instinkt_moth_eleven_20261129_roots(authority)
authority = migrate_mushrooms_20261201_roots(authority)
authority = migrate_six_and_anticiklon_20261201_roots(authority)
authority = migrate_weather_five_20261202_roots(authority)
authority = migrate_kalosom_three_20261203_roots(authority)
authority = migrate_harpal_three_20261205_roots(authority)
authority = migrate_beetles_orangutans_temperament_20261205_roots(authority)
authority = migrate_smilodont_parlament_20261205_roots(authority)
authority = migrate_taksodi_20261205_roots(authority)
authority = migrate_ksestobi_20261206_roots(authority)
authority = migrate_sorp_six_20261206_roots(authority)
authority = migrate_antifraz_three_20261206_roots(authority)
authority = migrate_biont_four_20261206_roots(authority)
authority = migrate_geotrup_izo_20261206_roots(authority)
authority = migrate_dromi_triceratop_20261207_roots(authority)
authority = migrate_muskarden_anodont_20261211_roots(authority)
authority = migrate_serval_anod_20261211_roots(authority)
authority = migrate_spat_tsetse_20261211_roots(authority)
authority = migrate_paleont_vukeri_20261212_roots(authority)
authority = migrate_holoste_onkocerk_20261212_roots(authority)
authority = migrate_skafark_20261212_roots(authority)
authority = migrate_deer_vine_20261212_roots(authority)
authority = migrate_engineer_saccharide_20261212_roots(authority)
authority = migrate_tang_twelve_20261212_roots(authority)
authority = migrate_kredit_trilobit_20261213_roots(authority)
authority = migrate_kredit_audio_20261213_roots(authority)
authority = migrate_megateri_20261213_roots(authority)
authority = migrate_latir_20261213_roots(authority)
authority = migrate_termometr_20261213_roots(authority)
authority = migrate_regul_20261213_roots(authority)
authority = migrate_venado_20261213_roots(authority)
authority = migrate_glacier_20261213_roots(authority)
authority = migrate_sequoia_20261213_roots(authority)
authority = migrate_grouse_20261214_roots(authority)
authority = migrate_meter_20261216_roots(authority)
authority = migrate_ephedra_20261216_roots(authority)
authority = migrate_anti_20261216_roots(authority)
authority = migrate_pouch_20261216_roots(authority)
authority = migrate_anti_bio_20261217_roots(authority)
authority = migrate_logi_eight_20261217_roots(authority)
authority = migrate_gazelle_seven_20261217_roots(authority)
authority = migrate_indic_navigation_20261217_roots(authority)
authority = migrate_particles_birds_20261217_roots(authority)
authority = migrate_wings_birds_20261218_roots(authority)
authority = migrate_aircraft_finches_20261218_roots(authority)
authority = migrate_grasses_seals_20261219_roots(authority)
authority = migrate_anti_alignment_20261219_roots(authority)
authority = migrate_particles_poaceae_20261219_roots(authority)
authority = migrate_anaerobi_manometr_20261219_roots(authority)
authority = migrate_bonvol_five_20261219_roots(authority)
authority = migrate_chemistry_ten_20261219_roots(authority)
authority = migrate_ortografi_seven_20261220_roots(authority)
authority = migrate_antlion_four_20261220_roots(authority)
authority = migrate_rhino_six_20261220_roots(authority)
authority = migrate_kokolit_four_20261220_roots(authority)
authority = migrate_trap_two_20261220_roots(authority)
authority = migrate_resin_iz_20261220_roots(authority)
authority = migrate_pod_optics_20261220_roots(authority)
authority = migrate_but_simpati_20261220_roots(authority)
authority = migrate_seed_twelve_20261221_roots(authority)
authority = migrate_formi_nine_20261221_roots(authority)
authority = migrate_condor_20261221_roots(authority)
authority = migrate_raflezi_five_20261224_roots(authority)
authority = migrate_naft_20261224_roots(authority)
authority = migrate_nine_20261226_roots(authority)
authority = migrate_dafn_20261227_roots(authority)
authority = migrate_logi_20261227_roots(authority)
authority = migrate_heir_20261227_roots(authority)
authority = migrate_inherit9_20261228_roots(authority)
authority = migrate_short16_20261228_roots(authority)
authority = migrate_lens17_20261228_roots(authority)
authority = migrate_free114_20261229_roots(authority)
authority = migrate_arke8_20261229_roots(authority)
authority = migrate_hipo9_20261229_roots(authority)
authority = migrate_photo3_20261229_roots(authority)
authority = migrate_fag29_20261229_roots(authority)
authority = migrate_naut30_20261230_roots(authority)
authority = migrate_lip8_20261230_roots(authority)
authority = migrate_om19_20261230_roots(authority)
authority = migrate_om8_20261230_roots(authority)
authority = migrate_sap4_20261230_roots(authority)
authority = migrate_mem6_20261230_roots(authority)
authority = migrate_fen1_20261230_roots(authority)
authority = migrate_mei2_20261230_roots(authority)
authority = migrate_tet6_20261230_roots(authority)
authority = migrate_flower8_20270101_roots(authority)
authority = migrate_inter3_20270102_roots(authority)
authority = migrate_prof4_20270102_roots(authority)
authority = migrate_wing2_20270103_roots(authority)
wk_new = migrate_kastane_four_20261128_words(wk_new)
wk_new = migrate_malus_four_20261128_words(wk_new)
wk_new = migrate_gosipi_legend_20261128_words(wk_new)
wk_new = migrate_tazet_six_20261128_words(wk_new)
wk_new = migrate_karcin_four_20261129_words(wk_new)
wk_new = migrate_teleskop_eleven_20261129_words(wk_new)
wk_new = migrate_centimetr_three_20261129_words(wk_new)
wk_new = migrate_rose_pine_eight_20261129_words(wk_new)
wk_new = migrate_instinkt_moth_eleven_20261129_words(wk_new)
wk_new = migrate_mushrooms_20261201_words(wk_new)
wk_new = migrate_six_and_anticiklon_20261201_words(wk_new)
wk_new = migrate_weather_five_20261202_words(wk_new)
wk_new = migrate_kalosom_three_20261203_words(wk_new)
wk_new = migrate_harpal_three_20261205_words(wk_new)
wk_new = migrate_beetles_orangutans_temperament_20261205_words(wk_new)
wk_new = migrate_smilodont_parlament_20261205_words(wk_new)
wk_new = migrate_taksodi_20261205_words(wk_new)
wk_new = migrate_ksestobi_20261206_words(wk_new)
wk_new = migrate_sorp_six_20261206_words(wk_new)
wk_new = migrate_antifraz_three_20261206_words(wk_new)
wk_new = migrate_biont_four_20261206_words(wk_new)
wk_new = migrate_geotrup_izo_20261206_words(wk_new)
wk_new = migrate_dromi_triceratop_20261207_words(wk_new)
wk_new = migrate_muskarden_anodont_20261211_words(wk_new)
wk_new = migrate_serval_anod_20261211_words(wk_new)
wk_new = migrate_spat_tsetse_20261211_words(wk_new)
wk_new = migrate_paleont_vukeri_20261212_words(wk_new)
wk_new = migrate_holoste_onkocerk_20261212_words(wk_new)
wk_new = migrate_skafark_20261212_words(wk_new)
wk_new = migrate_deer_vine_20261212_words(wk_new)
wk_new = migrate_engineer_saccharide_20261212_words(wk_new)
wk_new = migrate_tang_twelve_20261212_words(wk_new)
wk_new = migrate_kredit_trilobit_20261213_words(wk_new)
wk_new = migrate_kredit_audio_20261213_words(wk_new)
wk_new = migrate_megateri_20261213_words(wk_new)
wk_new = migrate_latir_20261213_words(wk_new)
wk_new = migrate_termometr_20261213_words(wk_new)
wk_new = migrate_regul_20261213_words(wk_new)
wk_new = migrate_venado_20261213_words(wk_new)
wk_new = migrate_glacier_20261213_words(wk_new)
wk_new = migrate_sequoia_20261213_words(wk_new)
wk_new = migrate_grouse_20261214_words(wk_new)
wk_new = migrate_meter_20261216_words(wk_new)
wk_new = migrate_ephedra_20261216_words(wk_new)
wk_new = migrate_anti_20261216_words(wk_new)
wk_new = migrate_pouch_20261216_words(wk_new)
wk_new = migrate_anti_bio_20261217_words(wk_new)
wk_new = migrate_logi_eight_20261217_words(wk_new)
wk_new = migrate_gazelle_seven_20261217_words(wk_new)
wk_new = migrate_indic_navigation_20261217_words(wk_new)
wk_new = migrate_particles_birds_20261217_words(wk_new)
wk_new = migrate_wings_birds_20261218_words(wk_new)
wk_new = migrate_aircraft_finches_20261218_words(wk_new)
wk_new = migrate_grasses_seals_20261219_words(wk_new)
wk_new = migrate_anti_alignment_20261219_words(wk_new)
wk_new = migrate_particles_poaceae_20261219_words(wk_new)
wk_new = migrate_anaerobi_manometr_20261219_words(wk_new)
wk_new = migrate_bonvol_five_20261219_words(wk_new)
wk_new = migrate_chemistry_ten_20261219_words(wk_new)
wk_new = migrate_ortografi_seven_20261220_words(wk_new)
wk_new = migrate_antlion_four_20261220_words(wk_new)
wk_new = migrate_rhino_six_20261220_words(wk_new)
wk_new = migrate_kokolit_four_20261220_words(wk_new)
wk_new = migrate_trap_two_20261220_words(wk_new)
wk_new = migrate_resin_iz_20261220_words(wk_new)
wk_new = migrate_pod_optics_20261220_words(wk_new)
wk_new = migrate_but_simpati_20261220_words(wk_new)
wk_new = migrate_seed_twelve_20261221_words(wk_new)
wk_new = migrate_formi_nine_20261221_words(wk_new)
wk_new = migrate_condor_20261221_words(wk_new)
wk_new = migrate_raflezi_five_20261224_words(wk_new)
wk_new = migrate_naft_20261224_words(wk_new)
wk_new = migrate_nine_20261226_words(wk_new)
wk_new = migrate_dafn_20261227_words(wk_new)
wk_new = migrate_logi_20261227_words(wk_new)
wk_new = migrate_heir_20261227_words(wk_new)
wk_new = migrate_diil_20261228_words(wk_new)
wk_new = migrate_inherit9_20261228_words(wk_new)
wk_new = migrate_short16_20261228_words(wk_new)
wk_new = migrate_lens17_20261228_words(wk_new)
wk_new = migrate_free114_20261229_words(wk_new)
wk_new = migrate_arke8_20261229_words(wk_new)
wk_new = migrate_hipo9_20261229_words(wk_new)
wk_new = migrate_photo3_20261229_words(wk_new)
wk_new = migrate_fag29_20261229_words(wk_new)
wk_new = migrate_naut30_20261230_words(wk_new)
wk_new = migrate_lip8_20261230_words(wk_new)
wk_new = migrate_om19_20261230_words(wk_new)
wk_new = migrate_om8_20261230_words(wk_new)
wk_new = migrate_sap4_20261230_words(wk_new)
wk_new = migrate_mem6_20261230_words(wk_new)
wk_new = migrate_fen1_20261230_words(wk_new)
wk_new = migrate_mei2_20261230_words(wk_new)
wk_new = migrate_tet6_20261230_words(wk_new)
wk_new = migrate_flower8_20270101_words(wk_new)
wk_new = migrate_inter3_20270102_words(wk_new)
wk_new = migrate_prof4_20270102_words(wk_new)
wk_new = migrate_wing2_20270103_words(wk_new)

if WRITE:
    # 3) app_data CSV(3アプリ) + out/kanji_root.csv
    hdr = None
    src = LP(os.path.join(BASE, 'Esperanto-Kanji-Ruby-JA', 'app_data', '世界语词根-汉字对应列表_参照2新割当_7791.csv'))
    rows_old = list(csv.reader(open(src, encoding='utf-8')))
    hdr = rows_old[0] if rows_old and '#' in ''.join(rows_old[0]) or (rows_old and not rows_old[0][0].islower()) else None
    newrows = sorted(authority.items())
    for L in ('JA', 'ZH', 'KO'):
        tgt = LP(os.path.join(BASE, f'Esperanto-Kanji-Ruby-{L}', 'app_data', '世界语词根-汉字对应列表_参照2新割当_7791.csv'))
        with open(tgt, 'w', encoding='utf-8', newline='') as fp:
            w = csv.writer(fp, lineterminator='\n')
            for r, k in newrows: w.writerow([r, k])
    with open(LP(os.path.join(OUT, 'kanji_root.csv')), 'w', encoding='utf-8', newline='') as fp:
        w = csv.writer(fp, lineterminator='\n')
        for r, k in newrows: w.writerow([r, k])
    print(f"CSV再構築: {len(newrows)}語根 ×(3アプリ+out)")
    # 4) word_kanji.json 全面再構築(正本注入版ベース)
    json.dump(wk_new, open(LP(os.path.join(OUT, 'word_kanji.json')), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f"word_kanji.json 再構築: {len(wk_new)}語形")
else:
    print("(dry-run: --write で書込)")
