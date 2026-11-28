"""Validation for new writes; legacy data remains readable."""
from datetime import date
import math,re
STATUSES={'visits':{'Check','Visited','Recorded','Planned','Transit','Rejected'},'goals':{'Not visited','Visited','Check','Planned'},'trips':{'Planned','Booked','Travelling','Completed','Cancelled'}}
def validate(kind,row):
 d=dict(row)
 if not isinstance(d.get('name'),str) or not d['name'].strip():raise ValueError('Name required')
 d['name']=d['name'].strip()
 if d.get('status') and d['status'] not in STATUSES[kind]:raise ValueError('Invalid status')
 if d.get('year') and not re.fullmatch(r'[0-9]{4}',str(d['year'])):raise ValueError('Year must contain four digits')
 for field,limit in [('latitude',90),('longitude',180)]:
  if d.get(field) not in (None,''):
   try:v=float(d[field])
   except (ValueError,TypeError):raise ValueError('Invalid '+field)
   if not math.isfinite(v) or abs(v)>limit:raise ValueError('Invalid '+field)
   d[field]=v
 if (d.get('latitude') in (None,'')) != (d.get('longitude') in (None,'')):raise ValueError('Both coordinates are required')
 for f in ('start','end'):
  if d.get(f):
   try:date.fromisoformat(str(d[f]))
   except ValueError:raise ValueError('Invalid '+f+' date')
 if d.get('start') and d.get('end') and d['start']>d['end']:raise ValueError('End precedes start')
 for f in ('id','map_kind','visit_start','visit_end','cover'):d.pop(f,None)
 return d
