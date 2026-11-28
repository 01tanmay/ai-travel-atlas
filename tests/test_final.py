import unittest,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from backend import main
from backend.dedup import review
from backend.evaluation import score
from backend.journeys import suggest
class FinalTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=main.DB;main.DB=Path(self.tmp.name)/'test.sqlite';self.c=TestClient(main.app)
 def tearDown(self):
  self.c.close();main.DB=self.old;self.tmp.cleanup()
 def add(self,i,**kw):
  data=dict(name='Example',country='India',status='Check',year='2025',when='2025-01-01');data.update(kw)
  self.assertEqual(self.c.put('/api/visits/'+i,json={'data':data}).status_code,200)
 def test_cross_border(self):
  rows=[dict(id='a',name='Paris',country='France',status='Visited',when='2025-01-01'),dict(id='b',name='Brussels',country='Belgium',status='Visited',when='2025-01-02')]
  self.assertEqual(suggest(rows)[0]['countries'],['France','Belgium'])
 def test_full_undo(self):
  self.add('a',status='Visited');self.add('b',notes='booking')
  before=main.records('visits')
  self.assertEqual(self.c.post('/api/merge-safe').json()['merged'],1)
  self.assertTrue(self.c.post('/api/undo-merge',json={'data':{'id':'b'}}).json()['full_undo'])
  self.assertEqual(sorted(before,key=lambda x:x['id']),sorted(main.records('visits'),key=lambda x:x['id']))
 def test_bulk(self):
  self.add('a');self.add('b',status='Visited')
  self.assertEqual(self.c.post('/api/bulk-geography',json={'data':{'ids':['a','b'],'patch':{'region':'Goa'}}}).status_code,422)
  self.assertFalse(main.records('visits')[0].get('region'))
  self.assertEqual(self.c.post('/api/bulk-geography',json={'data':{'ids':['a'],'patch':{'region':'Goa'}}}).json()['updated'],1)
 def test_links(self):
  self.add('a',status='Visited')
  self.c.put('/api/trips/t',json={'data':{'name':'Trip','status':'Completed'}})
  self.assertEqual(self.c.post('/api/journey-links',json={'data':{'trip_id':'t','ids':['a']}}).json()['linked'],1)
  self.assertEqual(self.c.get('/api/journey-detail/t').json()['visits'][0]['id'],'a')
 def test_score(self):
  self.assertEqual(score(['Bangalore','Goa'],['Bengaluru','Pune']),(1,1,1))
 def test_large_dataset(self):
  rows=[dict(id=str(i),name='Destination '+str(i),country='India',status='Check') for i in range(1000)]
  result=review(rows);self.assertFalse(result['safe']);self.assertLessEqual(len(result['groups']),100)
