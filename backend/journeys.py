"""Suggest journeys from confirmed, unambiguous ISO-dated visits only."""
from datetime import date,datetime,timezone
import hashlib
def iso(s):
 try:return date.fromisoformat(str(s))
 except (ValueError,TypeError):return None
import re,calendar
def visit_dates(r):
 """Conservative parsing: never invent a missing year, month or cross-month range."""
 start=iso(r.get('start')) or iso(r.get('when'))
 if start:
  end=iso(r.get('end')) or start
  return (start,end) if end>=start else (None,None)
 y=str(r.get('year') or '')
 if not re.fullmatch(r'\d{4}',y):return None,None
 text=str(r.get('when') or '').strip().lower()
 match=re.fullmatch(r'(\d{1,2})(?:\s*(?:&|and|to|[-–])\s*(\d{1,2}))?\s+([a-z]+)',text)
 if not match:return None,None
 a,b,month=match.groups()
 months={n.lower():i for i,n in enumerate(calendar.month_name) if i}
 months.update({n.lower():i for i,n in enumerate(calendar.month_abbr) if i})
 if month not in months:return None,None
 try:
  first=date(int(y),months[month],int(a));last=date(int(y),months[month],int(b or a))
  return (first,last) if last>=first else (None,None)
 except ValueError:return None,None
def suggest(rows):
 valid=[]
 for r in rows:
  if r.get('status') not in ('Recorded','Visited') or not r.get('country'):continue
  day,last=visit_dates(r)
  if day:valid.append((day,{**r,'visit_end':str(last)}))
 valid.sort(key=lambda x:x[0]);groups=[]
 for day,r in valid:
  if groups and (day-max(date.fromisoformat(x['visit_end']) for _,x in groups[-1])).days<=3 and (day-groups[-1][0][0]).days<=14:groups[-1].append((day,r))
  else:groups.append([(day,r)])
 out=[]
 for g in groups:
  ids=[r['id'] for _,r in g];names=list(dict.fromkeys(r['name'] for _,r in g))
  if len(names)<2:continue
  out.append(dict(id='journey-'+hashlib.sha256('|'.join(sorted(ids)).encode()).hexdigest()[:20],name=' · '.join(names),country=g[0][1]['country'],countries=list(dict.fromkeys(r['country'] for _,r in g)),start=str(g[0][0]),end=max(r['visit_end'] for _,r in g),itinerary=' → '.join(names),visit_ids=ids,notes='Suggested from confirmed visits close in date, including possible cross-border travel; verify before saving.'))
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
