"""Suggest journeys from confirmed, unambiguous ISO-dated visits only."""
from datetime import date,datetime,timezone
import hashlib
def iso(s):
 try:return date.fromisoformat(str(s))
 except (ValueError,TypeError):return None
def suggest(rows):
 valid=[]
 for r in rows:
  if r.get('status') not in ('Recorded','Visited') or not r.get('country'):continue
  day=iso(r.get('start')) or iso(r.get('when'))
  if day:valid.append((day,r))
 valid.sort(key=lambda x:x[0]);groups=[]
 for day,r in valid:
  if groups and groups[-1][-1][1]['country']==r['country'] and (day-groups[-1][-1][0]).days<=3 and (day-groups[-1][0][0]).days<=14:groups[-1].append((day,r))
  else:groups.append([(day,r)])
 out=[]
 for g in groups:
  ids=[r['id'] for _,r in g];names=list(dict.fromkeys(r['name'] for _,r in g))
  if len(names)<2:continue
  out.append(dict(id='journey-'+hashlib.sha256('|'.join(sorted(ids)).encode()).hexdigest()[:20],name=' · '.join(names),country=g[0][1]['country'],start=str(g[0][0]),end=str(g[-1][0]),itinerary=' → '.join(names),visit_ids=ids,notes='Suggested from confirmed visits close in date; verify before saving.'))
 return out
def matching_photos(trip,photos):
 start,end=iso(trip.get('start')),iso(trip.get('end'))
 if not start or not end:return []
 out=[]
 for p in photos:
  try:day=datetime.fromtimestamp(int(p.get('timestamp')),timezone.utc).date()
  except (ValueError,TypeError,OverflowError,OSError):continue
  if start<=day<=end:out.append(p)
  if len(out)>=100:break
 return out
