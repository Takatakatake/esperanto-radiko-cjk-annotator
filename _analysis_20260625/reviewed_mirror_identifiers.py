"""Normalize reviewed whole-root displays without changing their decomposition.

The fingerprinted scope carries canonical old/new displays, independently of
historical generation snapshots. Existing alternate senses are explicit.
"""
import argparse,csv,hashlib,json,re,subprocess,sys
from pathlib import Path
from reviewed_anaerobi_manometr_20261219 import VALUES as ANAEROBI_MANOMETR_REVIEW
from reviewed_bonvol_five_20261219 import VALUES as BONVOL_FIVE_REVIEW
from reviewed_chemistry_ten_20261219 import VALUES as CHEMISTRY_TEN_REVIEW
from reviewed_wing2_20270103 import VALUES as WING2_20270103_REVIEW
from reviewed_prof4_20270102 import VALUES as PROF4_20270102_REVIEW
from reviewed_inter3_20270102 import VALUES as INTER3_20270102_REVIEW
from reviewed_flower8_20270101 import VALUES as FLOWER8_20270101_REVIEW
from reviewed_tet6_20261230 import VALUES as TET6_20261230_REVIEW
from reviewed_mei2_20261230 import VALUES as MEI2_20261230_REVIEW
from reviewed_fen1_20261230 import VALUES as FEN1_20261230_REVIEW
from reviewed_mem6_20261230 import VALUES as MEM6_20261230_REVIEW
from reviewed_sap4_20261230 import VALUES as SAP4_20261230_REVIEW
from reviewed_om8_20261230 import VALUES as OM8_20261230_REVIEW
from reviewed_om19_20261230 import VALUES as OM19_20261230_REVIEW
from reviewed_lip8_20261230 import VALUES as LIP8_20261230_REVIEW
from reviewed_naut30_20261230 import VALUES as NAUT30_20261230_REVIEW
from reviewed_fag29_20261229 import VALUES as FAG29_20261229_REVIEW
from reviewed_photo3_20261229 import VALUES as PHOTO3_20261229_REVIEW
from reviewed_hipo9_20261229 import VALUES as HIPO9_20261229_REVIEW
from reviewed_arke8_20261229 import VALUES as ARKE8_20261229_REVIEW
from reviewed_free114_20261229 import VALUES as FREE114_20261229_REVIEW
from reviewed_lens17_20261228 import VALUES as LENS17_20261228_REVIEW
from reviewed_short16_20261228 import VALUES as SHORT16_20261228_REVIEW
from reviewed_inherit9_20261228 import VALUES as INHERIT9_20261228_REVIEW
from reviewed_heir_20261227 import VALUES as HEIR_20261227_REVIEW
from reviewed_logi_20261227 import VALUES as LOGI_20261227_REVIEW
from reviewed_dafn_20261227 import VALUES as DAFN_20261227_REVIEW
from reviewed_nine_20261226 import VALUES as NINE_20261226_REVIEW
from reviewed_naft_20261224 import VALUES as NAFT_REVIEW
from reviewed_raflezi_five_20261224 import VALUES as RAFLEZI_REVIEW
from reviewed_condor_20261221 import VALUES as CONDOR_REVIEW
from reviewed_formi_nine_20261221 import VALUES as FORMI_REVIEW
from reviewed_seed_twelve_20261221 import VALUES as SEED_REVIEW
from reviewed_but_simpati_20261220 import VALUES as SIMPATI_REVIEW
from reviewed_pod_optics_20261220 import VALUES as POD_REVIEW
from reviewed_resin_iz_20261220 import VALUES as RESIN_REVIEW
from reviewed_trap_two_20261220 import VALUES as TRAP_REVIEW
from reviewed_kokolit_four_20261220 import VALUES as KOKOLIT_REVIEW
from reviewed_rhino_six_20261220 import VALUES as RHINO_REVIEW
from reviewed_antlion_four_20261220 import VALUES as ANTLION_REVIEW
from reviewed_ortografi_seven_20261220 import VALUES as ORTOGRAFI_REVIEW
from reviewed_particles_poaceae_20261219 import VALUES as PARTICLES_POACEAE_REVIEW
from reviewed_anti_alignment_20261219 import VALUES as ANTI_ALIGNMENT_REVIEW
from reviewed_grasses_seals_20261219 import VALUES as GRASSES_SEALS_REVIEW
from reviewed_aircraft_finches_20261218 import VALUES as AIRCRAFT_FINCHES_REVIEW
from reviewed_wings_birds_20261218 import VALUES as WINGS_BIRDS_REVIEW
from reviewed_particles_birds_20261217 import VALUES as PARTICLES_BIRDS_REVIEW
from reviewed_indic_navigation_20261217 import VALUES as INDIC_NAVIGATION_REVIEW
from reviewed_gazelle_seven_20261217 import VALUES as GAZELLE_SEVEN_REVIEW
from reviewed_logi_eight_20261217 import VALUES as LOGI_EIGHT_REVIEW
from reviewed_anti_bio_20261217 import VALUES as ANTI_BIO_REVIEW
from reviewed_pouch_20261216 import VALUES as POUCH_REVIEW
from reviewed_anti_20261216 import VALUES as ANTI_REVIEW
from reviewed_ephedra_20261216 import VALUES as EPHEDRA_REVIEW
from reviewed_meter_20261216 import VALUES as METER_REVIEW
from reviewed_grouse_20261214 import PERIODS, VALUES as GROUSE_REVIEW
from reviewed_flan_20261118 import ROOT_ONLY_DISPLAYS
from reviewed_tang_twelve_20261212 import VALUES as TANG_REVIEW
from reviewed_paleont_vukeri_20261212 import VALUES as PALEONTOLOGY_REVIEW
from reviewed_kredit_trilobit_20261213 import VALUES as TRILOBITE_REVIEW
from reviewed_megateri_20261213 import VALUES as MEGATHERIUM_REVIEW
from reviewed_biont_four_20261206 import VALUES as BIONT_REVIEW
from reviewed_six_and_anticiklon_20261201 import VALUES as CYCLONE_REVIEW
from reviewed_antifraz_three_20261206 import VALUES as ANTIPHRASIS_REVIEW
from reviewed_polen_otari_pakiderm_20261123 import VALUES as POLLEN_FAMILY_REVIEW
from reviewed_tazet_six_20261128 import VALUES as TAZET_REVIEW
from reviewed_las_assignment import BREAK,RUBY,FORMAT,CSV_NAME,load_formatter,pure_payload,atomic_bytes

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SCOPE_PATH=HERE/'reviewed_mirror_identifiers_20261017.json'
SCOPE_SHA256='d0b5dfc0c31fb35bbd27308b6841651c76987e0e6da222dd118771d92878f681'
raw=SCOPE_PATH.read_bytes()
if hashlib.sha256(raw).hexdigest()!=SCOPE_SHA256:
    raise ValueError('Reviewed mirror scope fingerprint changed')
SCOPE=json.loads(raw)
if SCOPE.get('schema_version')!=1:raise ValueError('Unsupported reviewed mirror scope')

def normalize_root(root):
    root=root.lower()
    if '^' not in root:return root
    for old,new in zip(('c^','g^','h^','j^','s^','u^'),'ĉĝĥĵŝŭ'):
        root=root.replace(old,new)
    return root

VALUES={normalize_root(row['root']):row for row in SCOPE['changes']}
if len(VALUES)!=len(SCOPE['changes']):raise ValueError('Ambiguous reviewed root spelling')
SCOPED=SCOPE.get('word_scoped_changes',[])
PRESERVED={(normalize_root(row['root']),row['display']) for row in SCOPE.get('preserved_senses',[])}

# Later approvals of whole roots that were already covered by the October mirror.
LATER_WHOLE_ROOT_DISPLAYS = {
    **{key: value["after"] for key, value in GRASSES_SEALS_REVIEW.items()},
    **{key: value["after"] for key, value in AIRCRAFT_FINCHES_REVIEW.items()},
    **{key: value["after"] for key, value in WINGS_BIRDS_REVIEW.items()},
    **{key: value["after"] for key, value in PARTICLES_BIRDS_REVIEW.items()},
    **{key: value["after"] for key, value in INDIC_NAVIGATION_REVIEW.items()},
    **{key: value["after"] for key, value in GAZELLE_SEVEN_REVIEW.items()},
    **{key: value["after"] for key, value in LOGI_EIGHT_REVIEW.items()},
    **{key: value["after"] for key, value in POUCH_REVIEW.items()},
    **{key: value["after"] for key, value in ANTI_REVIEW.items()},
    **{key: value["after"] for key, value in EPHEDRA_REVIEW.items()},
    **{key: value["after"] for key, value in METER_REVIEW.items()},
    **{key: GROUSE_REVIEW[key]["after"] for key in PERIODS},
    "anticiklon": CYCLONE_REVIEW["anticiklon"]["after"],
    "antipartikl": TANG_REVIEW["antipartikl"]["after"],
    "antikorpuskl": TANG_REVIEW["antikorpuskl"]["after"],
    "antineŭtrin": TANG_REVIEW["antineŭtrin"]["after"],
    "antitez": TANG_REVIEW["antitez"]["after"],
    "antipod": TANG_REVIEW["antipod"]["after"],
    "antiproton": TANG_REVIEW["antiproton"]["after"],
    "paleontolog": PALEONTOLOGY_REVIEW["paleontolog"]["after"],
    "paleontologi": PALEONTOLOGY_REVIEW["paleontologi"]["after"],
    "trilobit": TRILOBITE_REVIEW["trilobit"]["after"],
    "antinomi": MEGATHERIUM_REVIEW["antinomi"]["after"],
    "antifraz": ANTIPHRASIS_REVIEW["antifraz"]["after"],
    "biont": BIONT_REVIEW["biont"]["after"],
    **{key: value["after"] for key, value in RHINO_REVIEW.items()},
    **{key: value["after"] for key, value in KOKOLIT_REVIEW.items()},
    **{key: value["after"] for key, value in TRAP_REVIEW.items()},
    **{key: value["after"] for key, value in RESIN_REVIEW.items()},
    **{key: value["after"] for key, value in POD_REVIEW.items()},
    **{key: value["after"] for key, value in SIMPATI_REVIEW.items()},
    **{key: value["after"] for key, value in SEED_REVIEW.items()},
    **{key: value["after"] for key, value in FORMI_REVIEW.items()},
    **{key: value["after"] for key, value in CONDOR_REVIEW.items()},
    **{key: value["after"] for key, value in RAFLEZI_REVIEW.items()},
    **{key: value["after"] for key, value in NAFT_REVIEW.items()},
    **{key: value["after"] for key, value in NINE_20261226_REVIEW.items()},
    **{key: value["after"] for key, value in DAFN_20261227_REVIEW.items()},
    **{key: value["after"] for key, value in LOGI_20261227_REVIEW.items()},
    **{key: value["after"] for key, value in HEIR_20261227_REVIEW.items()},
    **{key: value["after"] for key, value in INHERIT9_20261228_REVIEW.items()},
    **{key: value["after"] for key, value in SHORT16_20261228_REVIEW.items()},
    **{key: value["after"] for key, value in LENS17_20261228_REVIEW.items()},
    **{key: value["after"] for key, value in FREE114_20261229_REVIEW.items()},
    **{key: value["after"] for key, value in ARKE8_20261229_REVIEW.items()},
    **{key: value["after"] for key, value in HIPO9_20261229_REVIEW.items()},
    **{key: value["after"] for key, value in PHOTO3_20261229_REVIEW.items()},
    **{key: value["after"] for key, value in ANTLION_REVIEW.items()},
    **{key: value["after"] for key, value in ORTOGRAFI_REVIEW.items()},
    **{key: value["after"] for key, value in CHEMISTRY_TEN_REVIEW.items()},
    **{key: value["after"] for key, value in BONVOL_FIVE_REVIEW.items()},
    **{key: value["after"] for key, value in ANAEROBI_MANOMETR_REVIEW.items()},
    **{key: value["after"] for key, value in PARTICLES_POACEAE_REVIEW.items()},
    **{key: value["after"] for key, value in ANTI_ALIGNMENT_REVIEW.items()},
    **{key: value["after"] for key, value in FAG29_20261229_REVIEW.items()},
    **{key: value["after"] for key, value in NAUT30_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in LIP8_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in OM19_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in OM8_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in SAP4_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in MEM6_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in FEN1_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in MEI2_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in TET6_20261230_REVIEW.items()},
    **{key: value["after"] for key, value in FLOWER8_20270101_REVIEW.items()},
    **{key: value["after"] for key, value in INTER3_20270102_REVIEW.items()},
    **{key: value["after"] for key, value in PROF4_20270102_REVIEW.items()},
    **{key: value["after"] for key, value in WING2_20270103_REVIEW.items()},
}

def is_current_reviewed_value(root,value):
    """Older review stages must accept, and never roll back, this exact new value."""
    key=normalize_root(root)
    if ((key in LATER_WHOLE_ROOT_DISPLAYS and value == LATER_WHOLE_ROOT_DISPLAYS[key])
            or (key in ANTI_BIO_REVIEW and value == ANTI_BIO_REVIEW[key]["after"])):
        return True
    from reviewed_nostalgi_onk_fortres_assignments import is_current_reviewed_value as is_nof_value
    from reviewed_sperm_distinction import is_current_reviewed_value as is_sperm_value
    from reviewed_mikrob_diafragm import is_current_reviewed_value as is_mikrob_diafragm_value
    from reviewed_sozi_fobi import is_current_reviewed_value as is_sozi_fobi_value
    if key == 'uterit' and value == TAZET_REVIEW[key]['after']:
        return True
    return (is_sozi_fobi_value(key,value) or is_mikrob_diafragm_value(key,value) or is_sperm_value(key,value) or is_nof_value(key,value) or (key in VALUES and value==VALUES[key]['after']) or
            any(normalize_root(r['root'])==key and value==r['after'] for r in SCOPED))

def approved_value(root,value,context=None,primary=False):
    key=normalize_root(root)
    if ((key in LATER_WHOLE_ROOT_DISPLAYS and value == LATER_WHOLE_ROOT_DISPLAYS[key])
            or (key in ANTI_BIO_REVIEW and value == ANTI_BIO_REVIEW[key]["after"])):
        return value
    if key not in VALUES:return value
    if key in ROOT_ONLY_DISPLAYS and ROOT_ONLY_DISPLAYS[key] == value:
        return value
    # The later review preserves the compound identifiers inside the three pollen derivatives.
    if key == 'uterit' and value == TAZET_REVIEW[key]['after']:
        return value
    if key in POLLEN_FAMILY_REVIEW and value == POLLEN_FAMILY_REVIEW[key]['after']:
        return value
    from reviewed_sozi_fobi import is_current_reviewed_value as is_sozi_fobi_value
    if is_sozi_fobi_value(key,value):return value
    from reviewed_mikrob_diafragm import is_current_reviewed_value as is_mikrob_diafragm_value
    if is_mikrob_diafragm_value(key,value):return value
    from reviewed_nostalgi_onk_fortres_assignments import is_current_reviewed_value as is_nof_value
    if is_nof_value(key,value):return value
    from reviewed_sperm_distinction import is_current_reviewed_value as is_sperm_value
    if is_sperm_value(key,value):return value
    # Keep the historical identifier scope intact. The later approved uve
    # shortening retains the internal inflammation identifier and must survive
    # older resync/generation stages without being rejected or rolled back.
    from reviewed_uve_assignments import is_current_reviewed_value
    if is_current_reviewed_value(key,value):return value
    decision=VALUES[key]
    if value==decision['after']:return value
    if value==decision['before']:return decision['after']
    if not primary:
        normalized_context=normalize_root((context or '').replace('/','').strip())
        for rule in SCOPED:
            if normalize_root(rule['root'])!=key:continue
            if value not in (rule['before'],rule['after']):continue
            if any(re.fullmatch(pattern,normalized_context) for pattern in rule['context_patterns']):
                return rule['after']
        if (key,value) in PRESERVED:return value
    raise ValueError(f'Unreviewed whole-root display: {root}={value!r}, context={context!r}')

def migrate_root_map(authority):
    result=dict(authority);seen=set()
    for root,value in result.items():
        key=normalize_root(root)
        if key in VALUES:
            result[root]=approved_value(root,value,primary=True);seen.add(key)
    if seen!=VALUES.keys():raise ValueError('Missing reviewed authority roots: '+str(sorted(VALUES.keys()-seen)))
    return result

def migrate_word_pairs(words):
    return {word:[[root,approved_value(root,value,word)] for root,value in pairs] for word,pairs in words.items()}

def migrate_csv(raw):
    result=[];seen=set()
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and normalize_root(row[0]) in VALUES:
            key=normalize_root(row[0])
            if key in seen or len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected reviewed CSV row: '+body)
            seen.add(key);line=row[0]+','+approved_value(row[0],row[1],primary=True)+ending
        result.append(line)
    missing=VALUES.keys()-seen
    if missing-set(SCOPE.get('currently_absent_csv_roots',[])):
        raise ValueError('Missing reviewed CSV roots: '+str(sorted(missing)))
    return ''.join(result).encode('utf-8')

def migrate_payload(payload,formatter,widths):
    result={}
    for group,rows in payload.items():
        updated=[]
        for row in rows:
            def replace(match):
                spelling=BREAK.sub('',match[2]);key=normalize_root(spelling)
                if key not in VALUES:return match[0]
                display=approved_value(key,match[1],row[0])
                if display==match[1]:return match[0]
                return formatter(spelling,display,FORMAT,widths)
            updated.append([row[0],RUBY.sub(replace,row[1]),*row[2:]])
        result[group]=updated
    return result

def encode(data):return json.dumps(data,ensure_ascii=False).encode('utf-8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write',action='store_true');action.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path);args=parser.parse_args(argv)
    pending=[];details=[]
    for language in ('JA','ZH','KO'):
        app=ROOT/f'Esperanto-Kanji-Ruby-{language}';formatter,widths=load_formatter(app)
        path=app/'app_data/置換リスト_漢字.json';before=path.read_bytes();data=json.loads(before)
        updated=migrate_payload(data,formatter,widths)
        if migrate_payload(updated,formatter,widths)!=updated:raise AssertionError('Non-idempotent mirror payload')
        pending.append((path,before,encode(updated)))
        details.append({'language':language,'groups':{group:{'rows':len(rows),'changed':sum(a!=b for a,b in zip(rows,updated[group]))} for group,rows in data.items()}})
        path=app/'app_data'/CSV_NAME;raw=path.read_bytes();pending.append((path,raw,migrate_csv(raw)))
        if language=='JA':expected_pure=encode(pure_payload(updated))
    path=HERE/'out/kanji_root.csv';raw=path.read_bytes();pending.append((path,raw,migrate_csv(raw)))
    path=HERE/'out/word_kanji.json';raw=path.read_bytes();pending.append((path,raw,encode(migrate_word_pairs(json.loads(raw)))))
    pure_path=ROOT/'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json'
    pending.append((pure_path,pure_path.read_bytes(),expected_pure))
    changes=[p for p,b,a in pending if b!=a]
    if args.check and changes:raise SystemExit('Reviewed mirrors stale: '+', '.join(str(p.relative_to(ROOT)) for p in changes))
    if args.write:
        for path,before,after in pending:
            if path!=pure_path and before!=after:atomic_bytes(path,after)
        subprocess.run([sys.executable,'-B',str(HERE/'derive_pure_kanji.py')],check=True)
        if pure_path.read_bytes()!=expected_pure:raise ValueError('Pure derivation differs')
    report={'scope_sha256':SCOPE_SHA256,'write':args.write,'changed_files':len(changes),'payloads':details,
            'files':[{'path':p.relative_to(ROOT).as_posix(),'before_sha256':hashlib.sha256(b).hexdigest(),'after_sha256':hashlib.sha256(a).hexdigest()} for p,b,a in pending]}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'changed_files':len(changes),'checked_files':len(pending)}))
if __name__=='__main__':main()
