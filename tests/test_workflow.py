import unittest,tempfile,pathlib,sys,json,threading
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]))
import server as s
from evaluate import distance,tokens
class Workflow(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();s.DB=pathlib.Path(self.tmp.name)/'test.db';s.init();self.patient=s.api('POST','/api/start',{},'')[0]['session']
  self.id=self.call('/cases',{'title':'Fictional test appointment'})['id']
  t=self.call('/invite',{'role':'staff'})['ticket'];self.staff=self.call('/session',{'ticket':t})['session']
  with s.db() as c:
   m=s.auth(c,self.patient);c.execute('UPDATE cases SET segments=? WHERE id=?',(s.encode([{'id':'1','start':0,'end':2,'original':'i do not have a fever','text':'i do not have a fever','category':'Concern','confidence':.95,'verified':False,'note':''}]),self.id))
 def tearDown(self):self.tmp.cleanup()
 def call(self,p,b=None,method=None,token=None):return s.api(method or ('POST' if b is not None else 'GET'),'/api'+p,b or {},token or self.patient)[0]
 def review(self):return self.call('/cases/'+self.id+'/segments/1',{'version':1,'text':'I do not have a fever.','category':'Concern','verified':True,'note':'Compared to fictional reference'},'PATCH')
 def test_complete_patient_staff_clarification_and_immutable_handoff(self):
  with self.assertRaises(s.Problem):self.call('/cases/'+self.id+'/confirm',{'version':1})
  self.review();self.call('/cases/'+self.id+'/confirm',{'version':2})
  self.call('/cases/'+self.id+'/question',{'version':3,'text':'When did the cough start?'},token=self.staff)
  with self.assertRaises(s.Problem):self.call('/cases/'+self.id+'/ready',{'version':4},token=self.staff)
  q=self.call('/cases/'+self.id)['questions'][0]
  self.call('/cases/'+self.id+'/answer/'+q['id'],{'version':4,'text':'Three days ago.'})
  self.call('/cases/'+self.id+'/ready',{'version':5},token=self.staff)
  rel=self.call('/cases/'+self.id+'/release',{'version':6});self.assertTrue(rel['sha256']);self.assertEqual(rel['segments'][0]['original'],'i do not have a fever')
  self.assertEqual(rel['questions'][0]['answer'],'Three days ago.')
  with self.assertRaises(s.Problem):self.call('/cases/'+self.id+'/reopen',{'version':7})
 def test_role_permissions_and_tenant_isolation(self):
  with self.assertRaises(s.Problem) as e:self.call('/cases/'+self.id+'/segments/1',{'version':1},'PATCH',self.staff)
  self.assertEqual(e.exception.status,403)
  with self.assertRaises(s.Problem):self.call('/cases/'+self.id+'/ready',{'version':1})
  other=self.call('/start',{})['session']
  with self.assertRaises(s.Problem) as e:self.call('/cases/'+self.id,token=other)
  self.assertEqual(e.exception.status,404)
 def test_stale_edit_and_patient_reopen(self):
  self.review()
  with self.assertRaises(s.Problem) as e:self.review()
  self.assertEqual(e.exception.status,409)
  self.call('/cases/'+self.id+'/confirm',{'version':2});self.call('/cases/'+self.id+'/reopen',{'version':3})
  self.assertEqual(self.call('/cases/'+self.id)['status'],'draft')
 def test_single_use_session_link(self):
  t=self.call('/invite',{'role':'staff'})['ticket'];self.call('/session',{'ticket':t})
  with self.assertRaises(s.Problem):self.call('/session',{'ticket':t})
 def test_source_time_grouping(self):
  ws=[{'word':'not','start':1.,'end':1.2,'conf':.4},{'word':'today','start':1.3,'end':1.6,'conf':.9},{'word':'later','start':3.,'end':3.5,'conf':.95}]
  seg=s.groups(ws);self.assertEqual(len(seg),2);self.assertEqual(seg[0]['original'],'not today');self.assertEqual(seg[1]['start'],3.);self.assertFalse(seg[0]['verified'])
 def test_audio_and_wer_validation(self):
  with self.assertRaises(ValueError):s.validate_wav(b'not a wave')
  self.assertEqual(distance(tokens('I do not have fever'),tokens('I do have a fever')),2)
 def test_sample_gallery_is_repeatable_isolated_and_uses_matching_audio(self):
  state=self.call('/state');samples=[x for x in state['cases'] if x['demo']]
  self.assertEqual(len(samples),8);self.assertEqual({x['status'] for x in samples},{'draft','patient_confirmed','needs_reply','ready','locked'})
  self.assertEqual(self.call('/demo-records',{})['added'],0)
  for item in samples:
   detail=self.call('/cases/'+item['id'])
   self.assertEqual([x['event'] for x in detail['audit']],['demo.loaded'])
   self.assertFalse(any(x['role'] in ('patient','staff') for x in detail['audit']))
   with s.db() as c:
    raw=s.audio_bytes(c,s.case(c,item['id'],s.auth(c,self.patient)))
    if detail['has_audio']:self.assertEqual(s.digest(raw),detail['audio_sha'])
    else:self.assertIsNone(raw)
   if item['status']=='locked':
    release=detail['release'];self.assertIn('demo',release)
    body={k:v for k,v in release.items() if k!='sha256'}
    self.assertEqual(s.digest(s.encode(body)),release['sha256'])
  other=self.call('/start',{})['session']
  self.assertNotEqual({x['id'] for x in samples},{x['id'] for x in self.call('/state',token=other)['cases']})
  with self.assertRaises(s.Problem):self.call('/cases/'+samples[0]['id'],token=other)
 def test_sample_conversation_can_continue_and_keeps_provenance(self):
  item=next(x for x in self.call('/state')['cases'] if x['demo'] and x['demo']['template_key']=='medicine-reply')
  c=self.call('/cases/'+item['id']);q=c['questions'][0]
  with self.assertRaises(s.Problem):self.call('/cases/'+c['id']+'/ready',{'version':c['version']},token=self.staff)
  self.call('/cases/'+c['id']+'/answer/'+q['id'],{'version':c['version'],'text':'I will bring the label.'})
  self.call('/cases/'+c['id']+'/ready',{'version':c['version']+1},token=self.staff)
  release=self.call('/cases/'+c['id']+'/release',{'version':c['version']+2})
  self.assertEqual(release['questions'][0]['answer'],'I will bring the label.')
  self.assertEqual(release['demo']['template_key'],'medicine-reply')
  for i in range(3):self.call('/cases',{'title':'Additional fictional note'})
  self.assertEqual(len(self.call('/state')['cases']),12)
  with self.assertRaises(s.Problem):self.call('/cases',{'title':'Over quota'})
  self.assertEqual(self.call('/demo-records',{})['added'],0)
if __name__=='__main__':unittest.main(verbosity=2)
