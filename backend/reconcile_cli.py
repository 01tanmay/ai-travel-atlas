"""Preview or apply local reconciliation. The default never writes to SQLite."""
import argparse,datetime,json,os,sqlite3,sys
from pathlib import Path
from backend.reconciliation import plan,apply

def run(path,execute=False):
 path=Path(path).resolve()
 if not path.is_file():raise FileNotFoundError('Database not found: '+str(path))
 if not execute:
  with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as c:return plan(c)
 # Hold a writer reservation during backup and mutation, preventing concurrent writers.
 c=sqlite3.connect(path,timeout=10)
 try:
  c.execute('BEGIN IMMEDIATE')
  folder=path.parent/'backups';folder.mkdir(mode=0o700,exist_ok=True)
  backup=folder/('reconcile-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite')
  fd=os.open(backup,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
  with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as source,sqlite3.connect(backup) as target:
   source.backup(target)
   if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise RuntimeError('Backup integrity check failed')
  result=apply(c);c.commit()
  result['backup']=str(backup)
  return result
 except BaseException:
  c.rollback();raise
 finally:c.close()

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--db',default=os.environ.get('ATLAS_DB','data/atlas.sqlite'))
 p.add_argument('--apply',action='store_true',help='Back up and apply safe changes')
 p.add_argument('--details',action='store_true',help='Show candidate names and IDs (private)')
 a=p.parse_args();result=run(a.db,a.apply)
 if not a.details and not a.apply:
  result['merges']=len(result['merges']);result['review_groups']=len(result['review_groups'])
 print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
