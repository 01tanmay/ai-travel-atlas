"""One-way workbook synchronization with stable IDs and three-way conflict checks."""
import json,re
from datetime import date,datetime
from openpyxl import load_workbook
from backend.main import connect
from backend.validation import validate
from backend.normalize import normalize,key
from backend.workbook import SCHEMA,headers

def scalar(v):
 if isinstance(v,datetime):return v.date().isoformat()
 if isinstance(v,date):return v.isoformat()
 return v if v is not None else ''

def parse(path):
 w=load_workbook(path,data_only=True,read_only=True);out=[];seen=set()
 try:
  for tab,(kind,id_header,fields) in SCHEMA.items():
   if tab not in w.sheetnames:raise ValueError('Upgrade workbook first: missing '+tab)
   ws=w[tab]
   cols={str(v).strip():i for i,v in enumerate(next(ws.values)) if v is not None}
   if id_header not in cols or any(k not in cols for k in fields):raise ValueError('Upgrade workbook first: missing columns in '+tab)
   for number,row in enumerate(ws.iter_rows(min_row=2,values_only=True),2):
    def get(label):return row[cols[label]] if label in cols and cols[label]<len(row) else None
    data={v:scalar(get(k)) for k,v in fields.items()}
    if not data['name']:continue
    i=str(get(id_header) or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',i) or i in seen:raise ValueError(tab+' row '+str(number)+': missing or duplicate permanent ID')
    seen.add(i)
    data=validate(kind,normalize(data))
    out.append((i,kind,data,str(get('Legacy ID') or '')))
 finally:w.close()
 return out

def equivalent(a,b):
 return (a if a is not None else '')==(b if b is not None else '')

def sync(path,source='workbook'):
 rows=parse(path)
 result=dict(inserted=0,updated=0,unchanged=0,adopted=0,conflicts=[],missing=[])
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  c.execute('CREATE TABLE IF NOT EXISTS workbook_links (source TEXT, external_id TEXT, record_id TEXT, baseline TEXT, PRIMARY KEY(source,external_id))')
  links={i:(rid,json.loads(base)) for i,rid,base in c.execute('SELECT external_id,record_id,baseline FROM workbook_links WHERE source=?',(source,))}
  records={i:(k,json.loads(p)) for i,k,p in c.execute('SELECT id,kind,payload FROM records')}
  for ext,kind,incoming,legacy in rows:
   if ext in links:
    rid,base=links[ext]
    if rid not in records or records[rid][0]!=kind:
     result['conflicts'].append({'id':ext,'reason':'Linked local record missing'});continue
    local=records[rid][1];changed={k:v for k,v in incoming.items() if not equivalent(v,base.get(k))}
    conflicts=[k for k,v in changed.items() if not equivalent(local.get(k),base.get(k)) and not equivalent(local.get(k),v)]
    if conflicts:result['conflicts'].append({'id':ext,'reason':'Both sides edited','fields':conflicts});continue
    merged={**local,**changed}
    if any(k in changed for k in ('name','country','region')):
     for k in ('latitude','longitude','coordinate_source'):merged.pop(k,None)
    if changed:c.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(merged),rid));result['updated']+=1
    else:result['unchanged']+=1
   else:
    rid=legacy if legacy in records and records[legacy][0]==kind else None
    if not rid:
     # If the previous hash record was merged or edited, avoid guessing identity.
     possible=[i for i,(k,r) in records.items() if k==kind and key(r.get('name'))==key(incoming['name']) and (kind!='goals' or key(r.get('collection'))==key(incoming.get('collection'))) and (kind!='visits' or not r.get('year') or not incoming.get('year') or str(r['year'])==str(incoming['year']))]
     if possible:result['conflicts'].append({'id':ext,'reason':'Possible existing record; manual migration required','candidates':possible});continue
     rid='sheet-'+ext
     if rid in records:result['conflicts'].append({'id':ext,'reason':'ID collision'});continue
     c.execute('INSERT INTO records VALUES (?,?,?)',(rid,kind,json.dumps(incoming)));records[rid]=(kind,incoming);result['inserted']+=1
    else:
     # Initial migration preserves local edits and evidence; first workbook snapshot becomes baseline.
     local=records[rid][1];merged={**incoming,**local};c.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(merged),rid));result['adopted']+=1
   c.execute('INSERT OR REPLACE INTO workbook_links VALUES (?,?,?,?)',(source,ext,rid,json.dumps(incoming)))
  result['missing']=sorted(set(links)-{r[0] for r in rows})
 return result
