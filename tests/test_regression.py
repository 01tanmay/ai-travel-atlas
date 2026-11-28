import unittest,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from backend import main
from backend.discovery import ingest
class RegressionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=main.DB;main.DB=Path(self.tmp.name)/'test.sqlite';self.c=TestClient(main.app)
 def tearDown(self):
  self.c.close();main.DB=self.old;self.tmp.cleanup()
 def put(self,i,**kw):
  return self.c.put('/api/visits/'+i,json={'data':dict(name='Example',country='India',status='Check',**kw)})
 def test_atomic(self):
  self.put('a');r=self.c.post('/api/bulk-confirm',json={'data':{'ids':['a','missing']}})
  self.assertEqual(r.status_code,404);self.assertEqual(main.records('visits')[0]['status'],'Check')
  self.assertEqual(self.c.post('/api/bulk-confirm',json={'data':{'ids':['a']}}).status_code,200)
 def test_validation(self):
  self.assertEqual(self.put('a',latitude=91,longitude=1).status_code,422)
  self.assertEqual(self.put('a',year='abc').status_code,422)
 def test_export_restore_trash(self):
  self.put('a');backup=self.c.get('/api/export').json()
  self.assertEqual(self.c.delete('/api/visits/a').status_code,200)
  self.assertEqual(self.c.post('/api/restore-deleted',json={'data':{'id':'a'}}).status_code,200)
  self.assertEqual(self.c.post('/api/restore',json={'data':backup}).json()['skipped'],1)
  self.assertEqual(self.c.get('/api/export-excel').status_code,200)
 def test_month_not_exact(self):
  self.put('a',year='2025',when='January')
  ingest([dict(name='Example',country='India',year='2025',when='January',source='gmail',notes='booking')])
  self.assertEqual(len(main.records('visits')),2)
