"""Conservative destination grouping and evidence reconciliation."""
from difflib import SequenceMatcher
from backend.normalize import normalize,key
from backend.journeys import visit_dates

def canonical(row):
 return key(normalize(row).get('name'))

def compatible(a,b):
 for f in ('country','region','year'):
  if a.get(f) and b.get(f) and key(a[f])!=key(b[f]):return False
 aa,ab=visit_dates(a);ba,bb=visit_dates(b)
 if aa and ba and (ab<ba or bb<aa):return False
 if a.get('when') and b.get('when') and not (aa and ba) and key(a['when'])!=key(b['when']):return False
 return True

def same_visit(a,b):
 if canonical(a)!=canonical(b) or not compatible(a,b):return False
 if not a.get('country') or not b.get('country'):return False
 aa,ab=visit_dates(a);ba,bb=visit_dates(b)
 if aa and ba and (aa,ab)==(ba,bb):return True
 # Identical source evidence, not just an identical name or year.
 return bool(a.get('notes') and key(a.get('source'))==key(b.get('source')) and a['notes']==b.get('notes'))

def review(rows):
 rows=[normalize(r) for r in rows if r.get('status') in ('Check','Visited','Recorded')]
 rows.sort(key=lambda r:(r['status']=='Check',r['id']))
 groups={}
 for r in rows:groups.setdefault(canonical(r),[]).append(r)
 duplicates=[];safe=[]
 for name,g in groups.items():
  if not name or len(g)<2 or not any(r['status']=='Check' for r in g):continue
  duplicates.append({'name':g[0]['name'],'ids':[r['id'] for r in g],'reason':'Same normalized destination'})
  # Select non-overlapping pairs, recompute after every transaction.
  used=set()
  for i,a in enumerate(g):
   if a['id'] in used:continue
   for b in g[i+1:]:
    if b['id'] in used or b['status']!='Check':continue
    if same_visit(a,b):
     safe.append({'keep':a['id'],'remove':b['id'],'name':a['name']});used.update([a['id'],b['id']]);break
 similar=[]
 names=sorted(groups)
 # Bound fuzzy work for large libraries; exact alias groups remain complete.
 buckets={}
 for name in names:buckets.setdefault(name[:2],[]).append(name)
 for i,a in enumerate(names):
  if len(a)<5:continue
  if len(similar)>=100:break
  for b in buckets.get(a[:2],[]):
   if b<=a:continue
   if len(b)<5 or abs(len(a)-len(b))>3 or a[0]!=b[0]:continue
   if SequenceMatcher(None,a,b).ratio()<.87:continue
   if not any(r['status']=='Check' for r in groups[a]+groups[b]):continue
   if not any(compatible(x,y) for x in groups[a] for y in groups[b]):continue
   similar.append({'name':groups[a][0]['name']+' / '+groups[b][0]['name'],'ids':[r['id'] for r in groups[a]+groups[b]],'reason':'Similar spelling; verify destination'})
 return {'groups':duplicates+similar[:100],'safe':safe}
