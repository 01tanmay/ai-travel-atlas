import tempfile,unittest,json
from pathlib import Path
from backend import main
from backend.import_json import import_file
from backend.import_albums import read_albums,import_selected
class TestCore(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=main.DB;main.DB=Path(self.tmp.name)/'test.db'
 def tearDown(self):
  main.DB=self.old;self.tmp.cleanup()
 def test_persistence(self):
  main.put('visits','id',main.Record(data={'name':'Example','status':'Check'}))
  self.assertEqual(main.state()['visits'][0]['status'],'Check')
  main.delete('visits','id');self.assertEqual(main.state()['visits'],[])
 def test_import_repeat(self):
  p=Path(self.tmp.name)/'a.json';p.write_text(json.dumps({'trips':[{'name':'Example','status':'Planned'}]}))
  import_file(p);import_file(p);self.assertEqual(len(main.records('trips')),1)
 def test_album_selection(self):
  p=Path(self.tmp.name)/'a.html';p.write_text('<div class="extracted-folder-name">Example trip</div><div class="extracted-folder-name">Photos from 2025</div>')
  self.assertEqual(read_albums(p),['Example trip'])
  self.assertEqual(import_selected(p,['Example trip']),1)
  self.assertEqual(import_selected(p,['Example trip']),0)
  self.assertEqual(main.records('visits')[0]['status'],'Check')
