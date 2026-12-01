"""Meaning-sensitive, closed-scope generator checks for dot/greft."""
import unittest, tempfile
from pathlib import Path
from unittest import mock
import reviewed_dot_greft as m
import reviewed_dot_greft_annotations as a

def fmt(root,value,_format,_widths):return '<ruby>'+root+'<rt>'+value+'</rt></ruby>'

class DotGreftGenerationTests(unittest.TestCase):
 def test_exact_identifiers_and_unknown_value_rejection(self):
  for root,old,new in [('dot','嫁妆','妆'),('greft','嫁接','移植'),('tualet','妆','妆ᵀ')]:
   self.assertEqual(m.approved_value(root,old),new);self.assertEqual(m.approved_value(root,new),new)
   with self.assertRaises(ValueError):m.approved_value(root,new+'x')
 def test_piece_boundaries_and_unrelated_values_are_preserved(self):
  before={'natur/dot/it':[['natur','自然'],['dot','嫁妆'],['it','it']],'doti':[['doti','identity']],'greft/o/baz':[['greft','嫁接'],['o','o'],['baz','基']]}
  after=m.migrate_word_pairs(before)
  self.assertEqual(list(before),list(after));self.assertEqual(after['doti'],before['doti'])
  self.assertEqual(after['natur/dot/it'],[['natur','自然'],['dot','妆'],['it','it']]);self.assertEqual(after['greft/o/baz'],[['greft','移植'],['o','o'],['baz','基']])
 def test_general_and_contextual_meanings_have_independent_expectations(self):
  for lang,dot,greft,endow,medical,plant in [('JA','持参金・婚姻財産／（転義）資質などを与える','接ぎ木／組織・器官の移植','資質などを与える','組織・器官の移植','接ぎ木'),('ZH','嫁妆、婚姻财产／（转义）赋予资质等','嫁接／组织、器官移植','赋予资质等','组织、器官移植','嫁接'),('KO','지참금·혼인 재산／（비유）자질 등을 부여하다','접목／조직·기관 이식','자질 등을 부여하다','조직·기관 이식','접목')]:
   for root,key,wanted in [('dot','dot',dot),('dot','natur/dot/it',endow),('greft','greft',greft),('greft','kor/greft',medical),('greft','burĝon/greft',plant),('greft','greft/o/baz',plant)]:
    old=a.OLD[lang][root];result=a.migrate_word_annotations({key:[[root,old],['o','o']]},lang)
    self.assertEqual(result[key],[[root,wanted],['o','o']]);self.assertEqual(a.migrate_word_annotations(result,lang),result)
 def test_complete_annotation_root_only_and_unknown_gloss_rejection(self):
  source={'dotin':[['dotin','untouched']], 'tualet':[['tualet','衣装']]}
  self.assertEqual(a.migrate_word_annotations(source,'JA'),source)
  with self.assertRaises(ValueError):a.migrate_word_annotations({'dot':[['dot','unapproved']]},'JA')
 def test_contextual_ruby_keeps_all_original_pieces_and_tokens(self):
  before={'global':[['naturdotit',fmt('natur','自然',None,None)+fmt('dot','持参金',None,None)+fmt('it','受動完了',None,None),'$123$']]}
  after=a.migrate_annotation_payload(before,'JA',fmt,{})
  self.assertEqual(after['global'][0],['naturdotit',fmt('natur','自然',None,None)+fmt('dot','資質などを与える',None,None)+fmt('it','受動完了',None,None),'$123$'])
 def test_csv_preserves_rows_and_rejects_duplicate_target(self):
  raw='dot,持参金\ngreft,移植\ntualet,衣装\n'.encode();out=a.migrate_annotation_csv(raw,'JA')
  self.assertEqual(out.decode().splitlines(),['dot,持参金・婚姻財産／（転義）資質などを与える','greft,接ぎ木／組織・器官の移植','tualet,衣装'])
  with self.assertRaises(ValueError):a.migrate_annotation_csv(raw+b'dot,\n','JA')
 def test_pinned_source_review_restores_exact_prior_identity(self):
  import build_fake_coarse_transition_app_review as identity
  _,current=identity.localized_root_sets();prior,raws=identity.normalize_reviewed_dot_greft_sources(current)
  for lang in ('ja','zh','ko'):
   self.assertEqual(prior[lang]['csv_rows'],current[lang]['csv_rows'])
   self.assertEqual(identity.sha256_bytes(raws[prior[lang]['csv']]),prior[lang]['csv_sha256'])
   self.assertNotEqual(prior[lang]['csv_sha256'],current[lang]['csv_sha256'])
 def test_source_review_manifest_mutation_fails_closed(self):
  import build_fake_coarse_transition_app_review as identity
  _,current=identity.localized_root_sets()
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'bad.json';p.write_bytes(identity.DOT_GREFT_CSV_REVIEW.read_bytes()+b' ')
   with mock.patch.object(identity,'DOT_GREFT_CSV_REVIEW',p):
    with self.assertRaisesRegex(ValueError,'manifest identity changed'):identity.normalize_reviewed_dot_greft_sources(current)
if __name__=='__main__':unittest.main()
