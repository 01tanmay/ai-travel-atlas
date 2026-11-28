import unittest,tempfile
from pathlib import Path
from backend import main
from backend.discovery import ingest,merge
class TestDiscovery(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=main.DB;main.DB=Path(self.tmp.name)/'test.sqlite'
 def tearDown(self):
  main.DB=self.old;self.tmp.cleanup()
 def test_candidates_and_repeat(self):
  row={'name':'Example','country':'India','year':'2024','source':'album','notes':'example'}
  self.assertEqual(ingest([row])['added'],1)
  self.assertEqual(ingest([row])['added'],0)
  self.assertEqual(main.records('visits')[0]['status'],'Check')
 def test_repeat_year_not_merged(self):
  main.put('visits','a',main.Record(data={'name':'Example','country':'India','year':'2024','when':'January','status':'Visited'}))
  ingest([{'name':'Example','country':'India','year':'2024','when':'June','source':'album'}])
  self.assertEqual(len(main.records('visits')),2)
 def test_merge(self):
  main.put('visits','a',main.Record(data={'name':'Example','status':'Visited'}))
  main.put('visits','b',main.Record(data={'name':'Example','status':'Check','source':'album'}))
  merge('a','b');self.assertEqual(len(main.records('visits')),1)
  self.assertEqual(main.records('visits')[0]['status'],'Visited')
