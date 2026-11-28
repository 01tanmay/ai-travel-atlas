import os, sqlite3, json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
ROOT=Path(__file__).resolve().parents[1]
DB=Path(os.environ.get('ATLAS_DB',str(ROOT/'data'/'atlas.sqlite')))
app=FastAPI(title='TravelAtlas',docs_url=None,redoc_url=None,openapi_url=None)
from backend.auth import install
install(app)
KINDS=('visits','goals','trips')
from contextlib import contextmanager
@contextmanager
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DB)
 try:
  with c:
   c.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL)')
   yield c
 finally:
  c.close()
def records(kind):
 with connect() as c: return [dict(json.loads(p),id=i) for i,p in c.execute('SELECT id,payload FROM records WHERE kind=? ORDER BY rowid',(kind,))]
class Record(BaseModel):
 data:dict
@app.get('/api/state')
def state():
 from backend.geo import enrich
 from backend.journeys import visit_dates
 result={k:[enrich(r) for r in records(k)] for k in KINDS}
 for r in result['visits']:
  a,b=visit_dates(r)
  if a:r.update(visit_start=str(a),visit_end=str(b))
 return result
@app.put('/api/{kind}/{id}')
def put(kind:str,id:str,record:Record):
 if kind not in KINDS: raise HTTPException(404)
 from backend.normalize import normalize
 from backend.validation import validate
 try:d=validate(kind,normalize(record.data))
 except ValueError as e:raise HTTPException(422,str(e))
 with connect() as c:
  existing=c.execute('SELECT kind FROM records WHERE id=?',(id,)).fetchone()
  if existing and existing[0]!=kind: raise HTTPException(409,'Record kind mismatch')
  c.execute('INSERT INTO records VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',(id,kind,json.dumps(d)))
 return {'ok':True}
@app.delete('/api/{kind}/{id}')
def delete(kind:str,id:str):
 if kind not in KINDS: raise HTTPException(404)
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS trash (id TEXT PRIMARY KEY,kind TEXT,payload TEXT)')
  c.execute('INSERT OR REPLACE INTO trash SELECT id,kind,payload FROM records WHERE id=? AND kind=?',(id,kind))
  c.execute('DELETE FROM records WHERE id=? AND kind=?',(id,kind))
 return {'ok':True}
@app.post('/api/merge')
def merge_records(record:Record):
 from backend.discovery import merge
 try:return merge(str(record.data.get('keep','')),str(record.data.get('remove','')))
 except ValueError as e:raise HTTPException(400,str(e))
@app.get('/api/map/world')
def map_world():
 p=ROOT/'frontend'/'world.geojson'
 if not p.exists():raise HTTPException(404,'Run setup for map data')
 return FileResponse(p,media_type='application/geo+json')
@app.get('/api/map/regions')
def map_regions(country:str):
 p=ROOT/'data'/'maps'/'regions.geojson'
 if not p.exists():raise HTTPException(404,'Run setup for region data')
 j=json.loads(p.read_text())
 return {'type':'FeatureCollection','features':[f for f in j['features'] if f['properties'].get('country')==country]}
@app.post('/api/reconcile')
def reconcile_records():
 from backend.normalize import reconcile
 return reconcile()
@app.get('/api/health')
def health():return {'status':'ok'}
@app.get('/api/integrations')
def integrations():
 return {'google_authorized':(ROOT/'data'/'google-token.json').is_file(),'album_available':(Path.home()/'Downloads'/'Takeout'/'archive_browser.html').is_file()}
@app.post('/api/synchronize')
def synchronize(record:Record):
 if os.getenv('ATLAS_USERNAME'):raise HTTPException(403,'Google sync is local-only in authenticated deployments')
 from backend.sync import google,gmail_items,calendar_items
 from backend.discovery import discover
 from backend.import_albums import read_albums
 source=record.data.get('source')
 if source not in ('gmail','calendar','albums'):raise HTTPException(400,'Unknown source')
 try:
  if source=='albums':
   p=Path.home()/'Downloads'/'Takeout'/'archive_browser.html'
   if not p.is_file():raise HTTPException(404,'Album index not found')
   items=read_albums(p)
  else:
   if not (ROOT/'data'/'google-token.json').is_file():raise HTTPException(409,'Authorize Google locally first')
   g,c=google(allow_interactive=False)
   items=gmail_items(g,100) if source=='gmail' else calendar_items(c,100)
  return discover(items,'Google Photos album' if source=='albums' else source,'llama3.2:3b')
 except HTTPException:raise
 except Exception as e:raise HTTPException(502,'Synchronization failed: '+type(e).__name__)
@app.get('/api/journey-suggestions')
def journey_suggestions():
 from backend.journeys import suggest
 return suggest(records('visits'))
@app.post('/api/journey-suggestions')
def accept_journey(record:Record):
 from backend.journeys import suggest
 suggestions={r['id']:r for r in suggest(records('visits'))}
 r=suggestions.get(str(record.data.get('id','')))
 if not r:raise HTTPException(404,'Suggestion no longer available')
 with connect() as c:
  c.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)',(r['id'],'trips',json.dumps({**r,'status':'Completed'})))
 return {'ok':True}
@app.get('/api/audit')
def evidence_audit():
 from backend.intelligence import audit
 from backend.geo import enrich
 return audit([enrich(r) for r in records('visits')])
@app.get('/api/goal-suggestions')
def goal_suggestions():
 from backend.normalize import key
 visits=[r for r in records('visits') if r.get('status') in ('Recorded','Visited') and r.get('country')]
 return [dict(id=g['id'],name=g['name'],collection=g.get('collection','')) for g in records('goals') if g.get('status')!='Visited' and g.get('country') and any(key(v['name'])==key(g['name']) and key(v['country'])==key(g['country']) for v in visits)]
@app.post('/api/photo-upload')
def photo_upload_disabled():
 raise HTTPException(410,'Photo storage is disabled; album titles remain available as evidence')
@app.get('/api/journey-detail/{trip_id}')
def journey_detail(trip_id:str):
 t=next((r for r in records('trips') if r['id']==trip_id),None)
 if not t:raise HTTPException(404)
 return {'trip':t,'visits':[r for r in records('visits') if r['id'] in (t.get('visit_ids') or [])]}
@app.post('/api/bulk-confirm')
def bulk_confirm(record:Record):
 ids=record.data.get('ids')
 if not isinstance(ids,list) or not ids or len(ids)>1000 or not all(isinstance(i,str) for i in ids):raise HTTPException(422,'Invalid selection')
 ids=list(dict.fromkeys(ids))
 from backend.geo import enrich
 with connect() as c:
  rows=[]
  for i in ids:
   hit=c.execute("SELECT payload FROM records WHERE id=? AND kind='visits'",(i,)).fetchone()
   if not hit:raise HTTPException(404,'Visit missing')
   r=enrich(json.loads(hit[0]))
   if r.get('status')!='Check' or not r.get('country'):raise HTTPException(422,'Every candidate requires a country and pending status')
   r['status']='Visited';rows.append((json.dumps(r),i))
  c.executemany('UPDATE records SET payload=? WHERE id=?',rows)
 return {'confirmed':len(rows)}
@app.get('/api/export')
def export_records():
 from fastapi.responses import JSONResponse
 with connect() as c:
  out={k:[] for k in KINDS}
  for i,k,p in c.execute('SELECT id,kind,payload FROM records'):
   if k in out:out[k].append(dict(json.loads(p),id=i))
 return JSONResponse({'schema':1,**out},headers={'Content-Disposition':'attachment; filename="travelatlas-records.json"'})
@app.post('/api/restore')
def restore_records(record:Record):
 from backend.validation import validate
 from backend.normalize import normalize
 if record.data.get('schema')!=1:raise HTTPException(422,'Unsupported backup schema')
 rows=[]
 for k in KINDS:
  items=record.data.get(k,[])
  if not isinstance(items,list):raise HTTPException(422,'Invalid backup')
  for r in items:
   if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not r['id']:raise HTTPException(422,'Invalid record')
   try:payload=validate(k,normalize(r))
   except ValueError as e:raise HTTPException(422,str(e))
   rows.append((r['id'],k,json.dumps(payload)))
 with connect() as c:
  before=c.total_changes
  c.executemany('INSERT OR IGNORE INTO records VALUES (?,?,?)',rows)
  added=c.total_changes-before
 return {'added':added,'skipped':len(rows)-added}
@app.get('/api/trash')
def trash_records():
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS trash (id TEXT PRIMARY KEY,kind TEXT,payload TEXT)')
  return [{'id':i,'kind':k,'name':json.loads(p).get('name')} for i,k,p in c.execute('SELECT id,kind,payload FROM trash')]
@app.post('/api/restore-deleted')
def restore_deleted(record:Record):
 i=record.data.get('id')
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS trash (id TEXT PRIMARY KEY,kind TEXT,payload TEXT)')
  r=c.execute('SELECT id,kind,payload FROM trash WHERE id=?',(i,)).fetchone()
  if not r:raise HTTPException(404,'Deleted record missing')
  if c.execute('SELECT 1 FROM records WHERE id=?',(i,)).fetchone():raise HTTPException(409,'ID already exists')
  c.execute('INSERT INTO records VALUES (?,?,?)',r);c.execute('DELETE FROM trash WHERE id=?',(i,))
 return {'ok':True}
@app.get('/api/export-excel')
def export_excel():
 from openpyxl import Workbook
 from fastapi.responses import Response
 from io import BytesIO
 w=Workbook();w.remove(w.active)
 fields={'visits':['year','when','country','region','name','status','companions','cost','notes','source'],'goals':['collection','name','city','country','region','status','when','notes'],'trips':['name','country','start','end','status','companions','itinerary','notes']}
 for k,title in [('visits','Travel History'),('goals','Travel Goals'),('trips','Journeys')]:
  sheet=w.create_sheet(title);sheet.append(fields[k])
  for r in records(k):
   values=[]
   for f in fields[k]:
    v=r.get(f)
    if isinstance(v,str) and v.startswith(('=','+','-','@')):v="'"+v
    values.append(v if isinstance(v,(str,int,float,bool,type(None))) else json.dumps(v))
   sheet.append(values)
 out=BytesIO();w.save(out)
 return Response(out.getvalue(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="travelatlas.xlsx"'})
@app.post('/api/undo-merge')
def undo_merge(record:Record):
 from backend.merge_journal import undo
 try:
  with connect() as c:
   c.execute('BEGIN IMMEDIATE')
   return undo(c,record.data.get('id'))
 except LookupError as e:raise HTTPException(404,str(e))
 except ValueError as e:raise HTTPException(409,str(e))
@app.get('/api/merged')
def merged_records():
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS merge_archive (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  return [{'id':i,'name':json.loads(p).get('name')} for i,p in c.execute('SELECT id,payload FROM merge_archive')]

@app.get('/api/duplicates')
def duplicates():
 from backend.dedup import review
 from backend.geo import enrich
 return review([enrich(r) for r in records('visits')])
@app.post('/api/merge-safe')
def merge_safe():
 from backend.dedup import review,same_visit
 from backend.geo import enrich
 merged=0
 # One transaction; re-evaluate current records rather than trusting stale client IDs.
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  c.execute('CREATE TABLE IF NOT EXISTS merge_archive (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  rows={i:dict(enrich(json.loads(p)),id=i) for i,p in c.execute("SELECT id,payload FROM records WHERE kind='visits'")}
  while True:
   pairs=review(list(rows.values()))['safe']
   if not pairs:break
   for pair in pairs:
    a,b=rows[pair['keep']],rows[pair['remove']]
    if b.get('status')!='Check' or not same_visit(a,b):continue
    original=c.execute('SELECT payload FROM records WHERE id=?',(b['id'],)).fetchone()[0]
    before=c.execute('SELECT payload FROM records WHERE id=?',(a['id'],)).fetchone()[0]
    c.execute('INSERT OR IGNORE INTO merge_archive VALUES (?,?)',(b['id'],original))
    a['evidence']=list(dict.fromkeys((a.get('evidence') or [])+(b.get('evidence') or [])+[str(b.get('source',''))+': '+str(b.get('notes',''))]))
    for f in ('country','region','year','when'):
     if not a.get(f):a[f]=b.get(f)
    from backend.merge_journal import log_merge
    after=json.dumps({k:v for k,v in a.items() if k!='id'})
    log_merge(c,a['id'],b['id'],before,after)
    c.execute('UPDATE records SET payload=? WHERE id=?',(after,a['id']))
    c.execute('DELETE FROM records WHERE id=?',(b['id'],));del rows[b['id']];merged+=1
 return {'merged':merged}
@app.post('/api/bulk-geography')
def bulk_geography(record:Record):
 from backend.normalize import normalize
 from backend.validation import validate
 ids=record.data.get('ids');patch=record.data.get('patch')
 if not isinstance(ids,list) or not ids or len(ids)>1000 or not all(isinstance(i,str) for i in ids):raise HTTPException(422,'Invalid selection')
 if not isinstance(patch,dict) or not patch or any(k not in ('country','region') or not isinstance(v,str) for k,v in patch.items()):raise HTTPException(422,'Invalid geography patch')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  changes=[]
  for i in dict.fromkeys(ids):
   hit=c.execute("SELECT payload FROM records WHERE id=? AND kind='visits'",(i,)).fetchone()
   if not hit:raise HTTPException(404,'Visit missing')
   r=json.loads(hit[0])
   if r.get('status')!='Check':raise HTTPException(422,'Only pending discoveries can be bulk edited')
   if any(r.get(k)!=v for k,v in patch.items()):
    for f in ('latitude','longitude','coordinate_source'):r.pop(f,None)
   try:r=validate('visits',normalize({**r,**patch}))
   except ValueError as e:raise HTTPException(422,str(e))
   changes.append((json.dumps(r),i))
  c.executemany('UPDATE records SET payload=? WHERE id=?',changes)
 return {'updated':len(changes)}
@app.post('/api/journey-links')
def journey_links(record:Record):
 trip_id=record.data.get('trip_id');ids=record.data.get('ids')
 if not isinstance(trip_id,str) or not isinstance(ids,list) or not all(isinstance(i,str) for i in ids):raise HTTPException(422,'Invalid links')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE')
  hit=c.execute("SELECT payload FROM records WHERE id=? AND kind='trips'",(trip_id,)).fetchone()
  if not hit:raise HTTPException(404,'Journey missing')
  ids=list(dict.fromkeys(ids))
  for i in ids:
   v=c.execute("SELECT payload FROM records WHERE id=? AND kind='visits'",(i,)).fetchone()
   if not v or json.loads(v[0]).get('status') not in ('Visited','Recorded'):raise HTTPException(422,'Only confirmed visits can be linked')
  trip=json.loads(hit[0]);trip['visit_ids']=ids
  c.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(trip),trip_id))
 return {'linked':len(ids)}
front=ROOT/'frontend'/'dist'
app.mount('/',StaticFiles(directory=front if front.exists() else ROOT/'frontend',html=True),name='frontend')
