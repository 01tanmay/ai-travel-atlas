"""Conservative geography normalization and non-destructive review grouping."""
import re,unicodedata
def key(value):
 return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',str(value or '')).casefold()).split())
COUNTRIES={'usa':'United States','us':'United States','u s a':'United States','united states of america':'United States','uk':'United Kingdom','u k':'United Kingdom','great britain':'United Kingdom'}
UK={'england':'England','scotland':'Scotland','wales':'Wales','northern ireland':'Northern Ireland'}
NAMES={'alleppey':'Alappuzha','alibag':'Alibaug','trivandrum':'Thiruvananthapuram','cochin':'Kochi','benaras':'Varanasi','banaras':'Varanasi','benares':'Varanasi','allahabad':'Prayagraj','bangalore':'Bengaluru','banglore':'Bengaluru','mysore':'Mysuru','zurich':'Zürich','darjelling':'Darjeeling','bombay':'Mumbai','calcutta':'Kolkata'}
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
 if n in NAMES:
  d.setdefault('original_name',d.get('name'));d['name']=NAMES[n]
 # Curated place hints; never overwrite a user-supplied country/region.
 hints={'alibaug':('India','Maharashtra'),'akkalkot':('India','Maharashtra'),'alappuzha':('India','Kerala'),'amritsar':('India','Punjab'),'bhimashankar':('India','Maharashtra'),'tarkarli':('India','Maharashtra'),'kalsubai':('India','Maharashtra'),'tungnath':('India','Uttarakhand'),'tawang':('India','Arunachal Pradesh'),'tadoba':('India','Maharashtra'),'pune':('India','Maharashtra'),'lonavala':('India','Maharashtra'),'mahabaleshwar':('India','Maharashtra'),'kolad':('India','Maharashtra'),'igatpuri':('India','Maharashtra'),'pawankhind':('India','Maharashtra')}
 hint=hints.get(key(d.get('name')))
 if hint and not d.get('country'):
  d['country']=hint[0];d['country_source']='Curated destination hint; verify'
 if hint and d.get('country')==hint[0] and not d.get('region'):d['region']=hint[1]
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
