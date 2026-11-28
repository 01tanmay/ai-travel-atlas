"""Conservative geography normalization and non-destructive review grouping."""
import re,unicodedata
def key(value):
 return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',str(value or '')).casefold()).split())
COUNTRIES={'usa':'United States','us':'United States','u s a':'United States','united states of america':'United States','uk':'United Kingdom','u k':'United Kingdom','great britain':'United Kingdom'}
UK={'england':'England','scotland':'Scotland','wales':'Wales','northern ireland':'Northern Ireland'}
NAMES={'bangalore':'Bengaluru','banglore':'Bengaluru','mysore':'Mysuru','zurich':'Zürich','darjelling':'Darjeeling','bombay':'Mumbai','calcutta':'Kolkata'}
def normalize(row):
 d=dict(row)
 c=key(d.get('country'))
 if c in UK:
  d['region']=d.get('region') or UK[c];d['country']='United Kingdom'
 elif c in COUNTRIES:d['country']=COUNTRIES[c]
 elif c in ('unknown','none','n a',''):d['country']=''
 elif c in ('india','united kingdom','united states','switzerland','germany','spain','belgium'):d['country']=c.title()
 if 'album' in str(d.get('source','')).lower() and d.get('status')=='Check':
  name=str(d.get('name',''))
  match=re.fullmatch(r'(.+?)\s*[_’\x27]\s*(\d{2}|\d{4})\s*',name)
  if match:
   y=int(match[2]);y=y+2000 if y<100 else y
   if 2000<=y<=__import__('datetime').date.today().year and (not d.get('year') or str(d['year'])==str(y)):
    d.setdefault('original_album_title',name);d['name']=match[1].strip();d['year']=str(y)
 regions={'orissa':'Odisha','uttaranchal':'Uttarakhand','pondicherry':'Puducherry','jammu and kashmir':'Jammu and Kashmir'}
 if key(d.get('region')) in regions:d['region']=regions[key(d['region'])]
 n=key(d.get('name'))
 if n in NAMES:d['name']=NAMES[n]
 return d
def reconcile():
 from backend.main import connect
 import json
 changed=0
 with connect() as c:
  for i,p in c.execute("SELECT id,payload FROM records WHERE kind IN ('visits','goals','trips')").fetchall():
   old=json.loads(p)
   from backend.geo import enrich
   new=enrich(old)
   if new!=old:
    new.setdefault('original_geography',{k:old.get(k) for k in ('name','country','region')})
    c.execute('UPDATE records SET payload=? WHERE id=?',(json.dumps(new),i));changed+=1
 return {'normalized':changed}
