"""Offline, conservative geocoding using a public city gazetteer."""
import csv,io,zipfile
from functools import lru_cache
from pathlib import Path
from backend.normalize import key,normalize
@lru_cache(maxsize=1)
def gazetteer():
 p=Path(__file__).resolve().parents[1]/'data'/'maps'/'cities15000.zip'
 out={}
 if not p.exists():return out
 with zipfile.ZipFile(p) as z, z.open('cities15000.txt') as f:
  for r in csv.reader(io.TextIOWrapper(f,encoding='utf-8'),delimiter='\t'):
   if len(r)<19:continue
   for n in {key(r[1]),key(r[2])}:
    out.setdefault(n,[]).append((r[1],r[8],float(r[4]),float(r[5])))
 return out
COUNTRY_CODES={'India':'IN','United Kingdom':'GB','United States':'US','Germany':'DE','Switzerland':'CH','Spain':'ES','Belgium':'BE','France':'FR','Italy':'IT','Netherlands':'NL','Japan':'JP','Australia':'AU','Canada':'CA','United Arab Emirates':'AE','Singapore':'SG','Thailand':'TH','Nepal':'NP'}
def enrich(row):
 d=normalize(row)
 if d.get('latitude') not in (None,'') and d.get('longitude') not in (None,''):return d
 code=COUNTRY_CODES.get(d.get('country'))
 if not code and d.get('country'):
  try:
   import pycountry
   code=pycountry.countries.lookup(str(d['country'])).alpha_2
  except (LookupError,ImportError):pass
 candidates=gazetteer().get(key(d.get('name')),[])
 if code:candidates=[x for x in candidates if x[1]==code]
 elif d.get('country'):return d
 elif len(candidates)==1:
  reverse={v:k for k,v in COUNTRY_CODES.items()}
  if candidates[0][1] not in reverse:
   try:
    import pycountry
    reverse[candidates[0][1]]=pycountry.countries.get(alpha_2=candidates[0][1]).name
   except (AttributeError,ImportError):return d
  d['country']=reverse[candidates[0][1]];d['country_source']='Unique GeoNames city match; verify'
 if len(candidates)==1:
  _,_,lat,lon=candidates[0]
  d.update(latitude=lat,longitude=lon,coordinate_source='GeoNames city centre')
 return d
