import os, sqlite3, json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
ROOT=Path(__file__).resolve().parents[1]
DB=Path(os.environ.get('ATLAS_DB',str(ROOT/'data'/'atlas.sqlite')))
app=FastAPI(title='TravelAtlas')
KINDS=('visits','goals','trips')
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DB)
 c.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL)')
 return c
def records(kind):
 with connect() as c: return [dict(json.loads(p),id=i) for i,p in c.execute('SELECT id,payload FROM records WHERE kind=? ORDER BY rowid',(kind,))]
class Record(BaseModel):
 data:dict
@app.get('/api/state')
def state(): return {k:records(k) for k in KINDS}
@app.put('/api/{kind}/{id}')
def put(kind:str,id:str,record:Record):
 if kind not in KINDS: raise HTTPException(404)
 d=record.data.copy(); d.pop('id',None)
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
def photos():
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  rows=[json.loads(p) for (p,) in c.execute('SELECT payload FROM photo_evidence LIMIT 1000')]
  total=c.execute('SELECT COUNT(*) FROM photo_evidence').fetchone()[0]
 return {'total':total,'items':rows}
@app.post('/api/merge')
def merge_records(record:Record):
 from backend.discovery import merge
 try:return merge(str(record.data.get('keep','')),str(record.data.get('remove','')))
 except ValueError as e:raise HTTPException(400,str(e))
app.mount('/',StaticFiles(directory=ROOT/'frontend',html=True),name='frontend')
