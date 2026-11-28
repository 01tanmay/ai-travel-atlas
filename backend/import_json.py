import argparse,json
from pathlib import Path
from backend.main import connect
from backend.import_excel import stable
def import_file(path):
 data=json.loads(Path(path).read_text())
 with connect() as c:
  for kind in ('visits','goals','trips'):
   for row in data.get(kind,[]): c.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)',(stable(kind,row),kind,json.dumps(row)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('path');a=p.parse_args();import_file(a.path)
