import argparse, hashlib,json
from openpyxl import load_workbook
from backend.main import connect
def stable(kind,row): return hashlib.sha256(json.dumps([kind,row],default=str,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:24]
def import_file(path):
 w=load_workbook(path,data_only=True,read_only=True); counts={}
 try:
  for tab,kind,fields in [('Travel History','visits',['year','when','country','region','name','status','companions','cost','notes','source']),('Travel Goals','goals',['collection','name','city','country','region','status','when','notes'])]:
   count=0
   with connect() as c:
    for row in w[tab].iter_rows(min_row=2,values_only=True):
     d=dict(zip(fields,row))
     if not d.get('name'): continue
     count+=c.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)',(stable(kind,d),kind,json.dumps(d,default=str))).rowcount
   counts[kind]=count
 finally: w.close()
 return counts
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workbook');a=p.parse_args();print(import_file(a.workbook))
