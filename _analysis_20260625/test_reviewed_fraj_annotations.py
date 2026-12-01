"""Semantic and fail-closed checks for the narrowly reviewed fraj change."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest import mock
import reviewed_fraj_annotations as a
import build_fake_coarse_transition_app_review as identity

def formatter(piece,meaning,_fmt,_widths):return f'<ruby>{piece}<rt>{meaning}</rt></ruby>'

class FrajAnnotationTests(unittest.TestCase):
    def test_noun_and_verb_contexts_have_independent_expected_meanings(self):
        samples=[('frajo','o',False),('morufrajo','o',False),('frajaĵo','<ruby>aĵ<rt>事物</rt></ruby>o',False),
                 ('frajujo','<ruby>uj<rt>容器</rt></ruby>o',False),('fraji','i',True),('frajas','<ruby>as<rt>現在</rt></ruby>',True),
                 ('frajado','<ruby>ad<rt>継続</rt></ruby>o',True),('frajanta','<ruby>ant<rt>分詞</rt></ruby>a',True)]
        expected={'JA':('魚・カエルなどの卵の集まり','産卵する'),'ZH':('鱼、蛙等的卵块','产卵'),'KO':('물고기·개구리 등의 알 덩어리','산란하다')}
        for lang,(noun,verb) in expected.items():
            old={'JA':'産卵する','ZH':'卵','KO':'알'}[lang]
            for key,tail,is_verb in samples:
                with self.subTest(language=lang,word=key):
                    html=formatter('fraj',old,None,None)+tail
                    data={'global':[[key,html,'fixed-id']]}
                    result=a.migrate_annotation_payload(data,lang,formatter,{})
                    self.assertEqual(a.RUBY.search(result['global'][0][1])[2],verb if is_verb else noun)
                    self.assertEqual(result['global'][0][0::2],data['global'][0][0::2])
                    self.assertEqual(a.original(result['global'][0][1]),a.original(html))

    def test_frajt_and_separate_pieces_are_not_rewritten(self):
        data={'global':[['frajto','<ruby>frajt<rt>運賃</rt></ruby>o','x'],['frajo','<ruby>f<rt>f</rt></ruby><ruby>raj<rt>ray</rt></ruby>o','y']]}
        self.assertEqual(a.migrate_annotation_payload(data,'JA',formatter,{}),data)

    def test_root_local_gloss_and_lexical_csv_keep_noun_sense(self):
        row=['fraj','<ruby>fraj<rt>産卵する</rt></ruby>','same']
        value=a.migrate_annotation_payload({a.LOCAL:[row]},'JA',formatter,{})
        self.assertEqual(a.RUBY.search(value[a.LOCAL][0][1])[2],'魚・カエルなどの卵の集まり')
        raw='fraj,[生]卵塊\nfrajt,運賃\n'.encode()
        self.assertEqual(a.migrate_annotation_csv(raw,'JA').decode(),'fraj,魚・カエルなどの卵の集まり\nfrajt,運賃\n')

    def test_unknown_glosses_and_missing_csv_roots_fail_closed(self):
        with self.assertRaises(ValueError):a.migrate_annotation_csv(b'frajt,freight\n','JA')
        with self.assertRaises(ValueError):a.migrate_word_annotations({'fraj':[['fraj','unreviewed']]},'JA')

    def test_fraj_manifest_mutation_is_rejected(self):
        _,current=identity.localized_root_sets()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.json';path.write_bytes(identity.FRAJ_CSV_REVIEW.read_bytes()+b' ')
            with mock.patch.object(identity,'FRAJ_CSV_REVIEW',path):
                with self.assertRaisesRegex(ValueError,'manifest identity changed'):identity.normalize_reviewed_fraj_sources(current)

    def test_fraj_reverse_patch_has_to_restore_exact_baseline_bytes(self):
        _,current=identity.localized_root_sets()
        # Undo the later, separately pinned three-root layer before testing
        # the historical fraj reverse patch against its original byte identity.
        current,dot_greft_bytes=identity.normalize_reviewed_dot_greft_sources(current)
        current,sperm_bytes=identity.normalize_reviewed_sperm_sources(current,dot_greft_bytes)
        sperm_bytes={**dot_greft_bytes,**sperm_bytes}
        current,prior_bytes=identity.normalize_reviewed_nof_sources(current,sperm_bytes)
        prior_bytes={**sperm_bytes,**prior_bytes}
        data=json.loads(identity.FRAJ_CSV_REVIEW.read_bytes())
        data['changes'][0]['old_row']='fraj,unreviewed';raw=json.dumps(data,ensure_ascii=False).encode()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.json';path.write_bytes(raw)
            with mock.patch.object(identity,'FRAJ_CSV_REVIEW',path),mock.patch.object(identity,'FRAJ_CSV_REVIEW_SHA256',identity.sha256_bytes(raw)):
                with self.assertRaisesRegex(ValueError,'reverse patch differs'):identity.normalize_reviewed_fraj_sources(current,prior_bytes)

if __name__=='__main__':unittest.main()
