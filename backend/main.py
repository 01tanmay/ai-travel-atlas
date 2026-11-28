import os, sqlite3, json, re
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
ROOT=Path(__file__).resolve().parents[1]
DB=Path(os.environ.get('ATLAS_DB',str(ROOT/'data'/'atlas.sqlite')))
app=FastAPI(title='TravelAtlas',docs_url=None,redoc_url=None,openapi_url=None)
from backend.auth import install
install(app)
MEDIA=Path(os.getenv('ATLAS_MEDIA',str(DB.parent/'media')))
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
 d=normalize(record.data); d.pop('id',None)
 if not str(d.get('name','')).strip(): raise HTTPException(422,'Name required')
 with connect() as c:
  existing=c.execute('SELECT kind FROM records WHERE id=?',(id,)).fetchone()
  if existing and existing[0]!=kind: raise HTTPException(409,'Record kind mismatch')
  c.execute('INSERT INTO records VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',(id,kind,json.dumps(d)))
 return {'ok':True}
@app.delete('/api/{kind}/{id}')
def delete(kind:str,id:str):
 if kind not in KINDS: raise HTTPException(404)
 with connect() as c: c.execute('DELETE FROM records WHERE id=? AND kind=?',(id,kind))
 return {'ok':True}
@app.get('/api/photos')
def photos(offset:int=0,limit:int=48,album:str=''):
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  where=" WHERE instr(lower(json_extract(payload,'$.album')),lower(?))>0" if album else ''
  args=(album,) if album else ()
  rows=[json.loads(p) for (p,) in c.execute('SELECT payload FROM photo_evidence'+where+' ORDER BY id LIMIT ? OFFSET ?',args+(max(1,min(limit,200)),max(0,offset)))]
  total=c.execute('SELECT COUNT(*) FROM photo_evidence'+where,args).fetchone()[0]
 return {'total':total,'items':rows}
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
@app.get('/api/media/{name}')
def media(name:str):
 if not re.fullmatch(r'[a-f0-9]{64}\.(jpg|jpeg|png|webp)',name):raise HTTPException(404)
 p=MEDIA/name
 if not p.is_file() or p.is_symlink():raise HTTPException(404)
 return FileResponse(p)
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
@app.get('/api/trip-photos/{trip_id}')
def trip_photos(trip_id:str):
 from backend.journeys import matching_photos
 t=next((r for r in records('trips') if r['id']==trip_id),None)
 if not t:raise HTTPException(404)
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  return matching_photos(t,(json.loads(p) for (p,) in c.execute('SELECT payload FROM photo_evidence')))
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
async def photo_upload(request:Request,title:str='Photo',album:str='Travel memories',day:str='',trip_id:str='',cover:bool=False,visit_id:str=''):
 from backend.media import save_image,photo_record,MAX_BYTES
 import hashlib
 from starlette.concurrency import run_in_threadpool
 raw=bytearray()
 async for chunk in request.stream():
  raw.extend(chunk)
  if len(raw)>MAX_BYTES:raise HTTPException(413,'Image exceeds 15 MB')
 if trip_id and not any(r['id']==trip_id for r in records('trips')):raise HTTPException(404,'Journey not found')
 if visit_id and not any(r['id']==visit_id for r in records('visits')):raise HTTPException(404,'Visit not found')
 try:
  name=await run_in_threadpool(save_image,bytes(raw),MEDIA)
  row=photo_record(name,title,album,day,trip_id)
 except ValueError as e:raise HTTPException(422,str(e))
 if visit_id:row['visit_id']=visit_id
 ident=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  c.execute('INSERT OR IGNORE INTO photo_evidence VALUES (?,?)',(ident,json.dumps(row)))
  if cover and (trip_id or visit_id):
   target=trip_id or visit_id
   kind='trips' if trip_id else 'visits'
   existing=c.execute('SELECT payload FROM records WHERE id=? AND kind=?',(target,kind)).fetchone()
   if existing:
    value=json.loads(existing[0]);value['cover']=row['url']
    c.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(value),target))
 return row
@app.get('/api/journey-detail/{trip_id}')
def journey_detail(trip_id:str):
 from backend.journeys import matching_photos
 t=next((r for r in records('trips') if r['id']==trip_id),None)
 if not t:raise HTTPException(404)
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  photos=[json.loads(p) for (p,) in c.execute('SELECT payload FROM photo_evidence')]
 linked=[p for p in photos if p.get('trip_id')==trip_id]
 return {'trip':t,'visits':[r for r in records('visits') if r['id'] in (t.get('visit_ids') or [])],'photos':linked,'possible_photos':matching_photos(t,[p for p in photos if not p.get('trip_id')])}
front=ROOT/'frontend'/'dist'
app.mount('/',StaticFiles(directory=front if front.exists() else ROOT/'frontend',html=True),name='frontend')
