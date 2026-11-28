"""Read-only Google connectors, album index and Takeout metadata. Run locally."""
import argparse,json,zipfile,os,re
from pathlib import Path
from backend.discovery import discover,ingest
from backend.import_albums import read_albums
SCOPES=['https://www.googleapis.com/auth/gmail.readonly','https://www.googleapis.com/auth/calendar.readonly']
def google(allow_interactive=True):
 from google.oauth2.credentials import Credentials
 from google.auth.transport.requests import Request
 from google_auth_oauthlib.flow import InstalledAppFlow
 from googleapiclient.discovery import build
 p=Path('data/google-token.json');p.parent.mkdir(exist_ok=True)
 c=Credentials.from_authorized_user_file(str(p),SCOPES) if p.exists() else None
 if c and c.expired and c.refresh_token:c.refresh(Request())
 if not c or not c.valid:
  if not allow_interactive:raise ValueError('Google authorization required')
  credentials=Path('data/credentials.json')
  if not credentials.is_file():raise SystemExit('Missing data/credentials.json. Copy your desktop OAuth client file into this private directory, then retry.')
  c=InstalledAppFlow.from_client_secrets_file(str(credentials),SCOPES).run_local_server(port=0)
 p.write_text(c.to_json());p.chmod(0o600)
 return build('gmail','v1',credentials=c),build('calendar','v3',credentials=c)
def gmail_items(s,limit):
 out=[];token=None
 from backend.main import connect
 from backend.intelligence import fingerprint
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS processed_evidence (id TEXT PRIMARY KEY)');seen={r[0] for r in c.execute('SELECT id FROM processed_evidence')}

 while len(out)<limit:
  r=s.users().messages().list(userId='me',q='{subject:"booking confirmation" subject:"e-ticket" subject:"boarding pass" subject:"train ticket" subject:"hotel booking" subject:"itinerary" subject:"flight confirmation" subject:"reservation" subject:"ticket confirmation" subject:"travel booking"} -category:promotions',maxResults=min(100,limit-len(out)),pageToken=token).execute()
  for m in r.get('messages',[]):
   x=s.users().messages().get(userId='me',id=m['id'],format='full',fields='id,snippet,payload(headers)').execute()
   h={v['name']:v['value'] for v in x.get('payload',{}).get('headers',[])}
   item='Gmail '+m['id']+' | '+h.get('Subject','')+' | '+'Message sent date (not travel date): '+h.get('Date','')+' | '+str(x.get('snippet',''))[:1000]
   if fingerprint('gmail',item) not in seen:out.append(item)
   if len(out)>=limit:break
  token=r.get('nextPageToken')
  if not token:break
 return out
def calendar_items(s,limit):
 out=[];token=None
 from backend.main import connect
 from backend.intelligence import fingerprint
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS processed_evidence (id TEXT PRIMARY KEY)');seen={r[0] for r in c.execute('SELECT id FROM processed_evidence')}

 while len(out)<limit:
  r=s.events().list(calendarId='primary',timeMin='2000-01-01T00:00:00Z',singleEvents=True,orderBy='startTime',maxResults=min(250,limit-len(out)),pageToken=token).execute()
  for x in r.get('items',[]):
   if x.get('status')=='cancelled':continue
   title=x.get('summary','');loc=x.get('location','')
   if not re.search(r'\b(trip|flight|hotel|train|vacation|travel|tour|trek|boarding|check.in|holiday|itinerary)\b',title,re.I):continue
   if re.search(r'\b(meeting|office|standup|interview|training|appointment|scrum)\b',title,re.I):continue
   item='Calendar '+x['id']+' | '+title+' | '+loc+' | '+str(x.get('start',{}))+' | '+str(x.get('end',{}))
   if fingerprint('calendar',item) not in seen:out.append(item)
   if len(out)>=limit:break
  token=r.get('nextPageToken')
  if not token:break
 return out
def metadata(path):
 # Stream JSON sidecars from ZIPs; never extract media or archive paths.
 from backend.main import connect
 import hashlib
 count=0
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS photo_evidence (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  def accept(name,raw):
   nonlocal count
   try:d=json.loads(raw)
   except (ValueError,UnicodeError):return
   if not isinstance(d,dict) or not isinstance(d.get('photoTakenTime'),dict):return
   geo=d.get('geoDataExif') or {};other=d.get('geoData') or {}
   if not isinstance(geo,dict):geo={}
   if not (geo.get('latitude') or geo.get('longitude')):geo=other if isinstance(other,dict) else {}
   lat,lon=geo.get('latitude'),geo.get('longitude')
   if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not (-90<=lat<=90 and -180<=lon<=180) or (lat==0 and lon==0):lat=lon=None
   row={'album':str(Path(name).parent.name),'title':str(d.get('title','')),'timestamp':str(d['photoTakenTime'].get('timestamp','')),'latitude':lat,'longitude':lon}
   key=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
   count+=c.execute('INSERT OR IGNORE INTO photo_evidence VALUES (?,?)',(key,json.dumps(row))).rowcount
  p=Path(path)
  if p.is_file() and p.suffix.lower()=='.zip':
   with zipfile.ZipFile(p) as z:
    for f in z.infolist():
     if f.filename.lower().endswith('.json') and f.file_size<2_000_000:accept(f.filename,z.read(f))
  elif p.is_dir():
   for f in p.rglob('*.json'):
    if not f.is_symlink() and f.stat().st_size<2_000_000:accept(str(f),f.read_bytes())
  else:raise ValueError('Expected ZIP or extracted folder')
 return count
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',choices=['albums','gmail','calendar']);p.add_argument('--path');p.add_argument('--model',default=os.getenv('ATLAS_MODEL','llama3.2:3b'));p.add_argument('--limit',type=int,default=100);a=p.parse_args()
 if a.source=='albums':print(discover(read_albums(a.path),'Google Photos album',a.model))
 else:
  g,c=google();items=gmail_items(g,a.limit) if a.source=='gmail' else calendar_items(c,a.limit)
  print(discover(items,a.source,a.model))
