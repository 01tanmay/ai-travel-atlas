import json,sqlite3,tempfile,unittest
from pathlib import Path
from backend.reconcile_cli import run
class ReconcileCLITests(unittest.TestCase):
 def test_preview_apply_backup_and_repeat(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'atlas.sqlite'
   with sqlite3.connect(p) as c:
    c.execute('CREATE TABLE records(id TEXT PRIMARY KEY,kind TEXT,payload TEXT)')
    for i,n,y,status in [('a','Alibag','2025','Visited'),('b','Alibaug','2025','Check'),('c','Alibaug','2024','Check')]:
     c.execute('INSERT INTO records VALUES (?,?,?)',(i,'visits',json.dumps(dict(name=n,year=y,when=y+'-01-01',status=status,country='India'))))
   raw=p.read_bytes();preview=run(p)
   self.assertEqual(len(preview['merges']),1);self.assertEqual(p.read_bytes(),raw)
   result=run(p,True);self.assertEqual(result['merged'],1)
   with sqlite3.connect(result['backup']) as c:self.assertEqual(c.execute('SELECT count(*) FROM records').fetchone()[0],3)
   self.assertEqual(run(p,True)['merged'],0)
 def test_missing_db(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(FileNotFoundError):run(Path(tmp)/'missing.sqlite')
