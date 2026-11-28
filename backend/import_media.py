"""Import explicitly selected local travel images. No network, no archive extraction."""
import argparse,hashlib,json,shutil
from pathlib import Path
from backend.main import ROOT,connect
def import_folder(path):
 p=Path(path).resolve()
 if not p.is_dir():raise ValueError('Select a travel photo folder')
 dest=ROOT/'data'/'media';dest.mkdir(parents=True,exist_ok=True)
 count=0
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  for f in p.rglob('*'):
   if f.is_symlink() or not f.is_file() or f.suffix.lower() not in ('.jpg','.jpeg','.png','.webp') or f.stat().st_size>30_000_000:continue
   with f.open('rb') as s:key=hashlib.file_digest(s,'sha256').hexdigest()
   name=key+f.suffix.lower()
   if not (dest/name).exists():shutil.copyfile(f,dest/name)
   row={'album':f.parent.name,'title':f.name,'timestamp':'','latitude':None,'longitude':None,'url':'/api/media/'+name}
   count+=c.execute('INSERT OR IGNORE INTO photo_evidence VALUES (?,?)',(key,json.dumps(row))).rowcount
 return count
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder');a=p.parse_args();print('Imported',import_folder(a.folder))
