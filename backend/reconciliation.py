"""Local reconciliation shared by CLI and API. No network or model calls."""
import json
from backend.geo import enrich
from backend.dedup import review,same_visit
from backend.merge_journal import log_merge

def snapshot(c):
 return {i:dict(json.loads(p),id=i) for i,p in c.execute("SELECT id,payload FROM records WHERE kind='visits'")}

def stats(rows):
 pending=[r for r in rows.values() if r.get('status')=='Check']
 return {'visits':len(rows),'pending':len(pending),'unknown_country':sum(not r.get('country') for r in pending),'confirmed':sum(r.get('status') in ('Visited','Recorded') for r in rows.values())}

def plan(c):
 original=snapshot(c);rows={i:enrich(r) for i,r in original.items()}
 normalized=[i for i in rows if rows[i]!=original[i]]
 pairs=[]
 # Simulate the same ordered operations used during apply.
 while True:
  candidates=review(list(rows.values()))['safe']
  if not candidates:break
  for pair in candidates:
   a,b=rows[pair['keep']],rows[pair['remove']]
   if b.get('status')!='Check' or not same_visit(a,b):raise ValueError('Unsafe candidate')
   pairs.append(pair)
   combine(a,b)
   del rows[b['id']]
 return {'before':stats(original),'after':stats(rows),'normalized':len(normalized),'merges':pairs,'review_groups':review(list(rows.values()))['groups']}

def combine(a,b):
 a['evidence']=list(dict.fromkeys((a.get('evidence') or [])+(b.get('evidence') or [])+[str(b.get('source',''))+': '+str(b.get('notes',''))]))
 for f in ('country','region','year','when'):
  if not a.get(f):a[f]=b.get(f)

def payload(r):
 return json.dumps({k:v for k,v in r.items() if k!='id'})

def apply(c,normalize=True):
 original=snapshot(c);rows={i:enrich(r) for i,r in original.items()}
 normalized=0
 if normalize:
  for i,r in rows.items():
   if r!=original[i]:
    r.setdefault('original_geography',{k:original[i].get(k) for k in ('name','country','region')})
    c.execute('UPDATE records SET payload=? WHERE id=?',(payload(r),i));normalized+=1
 c.execute('CREATE TABLE IF NOT EXISTS merge_archive (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
 merged=0
 while True:
  pairs=review(list(rows.values()))['safe']
  if not pairs:break
  for pair in pairs:
   a,b=rows[pair['keep']],rows[pair['remove']]
   if b.get('status')!='Check' or not same_visit(a,b):raise ValueError('Unsafe candidate')
   before=c.execute('SELECT payload FROM records WHERE id=?',(a['id'],)).fetchone()[0]
   removed=c.execute('SELECT payload FROM records WHERE id=?',(b['id'],)).fetchone()[0]
   c.execute('INSERT OR IGNORE INTO merge_archive VALUES (?,?)',(b['id'],removed))
   combine(a,b);after=payload(a)
   log_merge(c,a['id'],b['id'],before,after)
   c.execute('UPDATE records SET payload=? WHERE id=?',(after,a['id']))
   c.execute('DELETE FROM records WHERE id=?',(b['id'],));del rows[b['id']];merged+=1
 return {'before':stats(original),'after':stats(snapshot(c)),'normalized':normalized,'merged':merged}
