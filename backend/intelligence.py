"""Non-destructive evidence audit. No inferred visit is automatically confirmed."""
import re,json,hashlib
from backend.normalize import key
from backend.journeys import visit_dates
def routine(row):
 if str(row.get('source','')).lower()!='calendar':return False
 title=str(row.get('notes','')).split('|')
 return len(title)>1 and bool(re.search(r'\b(meeting|office|standup|stand.up|training|interview|appointment|scrum|daily sync)\b',title[1],re.I))
def exact_key(row):
 a,b=visit_dates(row)
 if not a or not row.get('country'):return None
 return (key(row.get('name')),key(row['country']),key(row.get('region')),str(a),str(b))
def audit(rows):
 groups={}
 for r in rows:
  k=exact_key(r)
  if k and r.get('status') in ('Check','Visited','Recorded'):groups.setdefault(k,[]).append(r)
 matches=[]
 for group in groups.values():
  if len(group)<2:continue
  confirmed=[r for r in group if r['status']!='Check']
  if len(confirmed)>1:continue
  keep=confirmed[0] if confirmed else group[0]
  for r in group:
   if r['id']!=keep['id'] and r['status']=='Check':matches.append({'keep':keep['id'],'remove':r['id'],'name':r['name']})
 pending=[r for r in rows if r.get('status')=='Check']
 return {'pending':len(pending),'routine':sum(routine(r) for r in pending),'unknown_country':sum(not r.get('country') for r in pending),'exact_matches':matches}
def fingerprint(source,item):
 return hashlib.sha256((source+'\0'+item).encode()).hexdigest()
