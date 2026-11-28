import unittest,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from backend import main
from backend.dedup import review
from backend.normalize import normalize
class DedupTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=main.DB;main.DB=Path(self.tmp.name)/'test.sqlite';self.c=TestClient(main.app)
 def tearDown(self):
  self.c.close();main.DB=self.old;self.tmp.cleanup()
 def add(self,i,name,when,year='2025',status='Check'):
  r=self.c.put('/api/visits/'+i,json={'data':dict(name=name,country='India',when=when,year=year,status=status,notes=i,source='album')})
  self.assertEqual(r.status_code,200)
 def test_alias(self):
  self.assertEqual(normalize({'name':'Alibag'})['region'],'Maharashtra')
  self.assertEqual(normalize({'name':'Alleppey'})['name'],'Alappuzha')
 def test_exact_and_repeat(self):
  self.add('a','Bangalore','2025-01-01',status='Visited');self.add('b','Bengaluru','2025-01-01');self.add('c','Bangalore','2024-01-01','2024')
  self.assertEqual(len(self.c.get('/api/duplicates').json()['safe']),1)
  self.assertEqual(self.c.post('/api/merge-safe').json()['merged'],1)
  self.assertEqual({r['id'] for r in main.records('visits')},{'a','c'})
  self.assertEqual(self.c.post('/api/merge-safe').json()['merged'],0)
  self.assertEqual(self.c.post('/api/undo-merge',json={'data':{'id':'b'}}).status_code,200)
 def test_unknown_date(self):
  self.add('a','Pune','');self.add('b','Pune','')
  self.assertEqual(self.c.post('/api/merge-safe').json()['merged'],0)
 def test_conflicting_year(self):
  self.add('a','Goa','','2015');self.add('b','Goa','','2018')
  self.assertEqual(self.c.post('/api/merge',json={'data':{'keep':'a','remove':'b'}}).status_code,400)
 def test_similarity_is_review_only(self):
  rows=[dict(id='a',name='Darjeeling',country='India',status='Check'),dict(id='b',name='Darjeelingg',country='India',status='Check')]
  self.assertEqual(len(review(rows)['groups']),1);self.assertFalse(review(rows)['safe'])
