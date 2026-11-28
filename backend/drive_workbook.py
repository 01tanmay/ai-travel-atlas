"""Read-only Google Drive workbook access with independent OAuth token."""
import argparse,io,json,os,re,tempfile
from pathlib import Path
from backend.main import ROOT
from backend.workbook import upgrade
from backend.workbook_sync import sync
SCOPE=['https://www.googleapis.com/auth/drive.readonly']
CONFIG=ROOT/'data'/'workbook-config.json'
TOKEN=ROOT/'data'/'drive-token.json'
def service(interactive=False):
 from google.oauth2.credentials import Credentials
 from google.auth.transport.requests import Request
 from google_auth_oauthlib.flow import InstalledAppFlow
 from googleapiclient.discovery import build
 c=Credentials.from_authorized_user_file(str(TOKEN),SCOPE) if TOKEN.exists() else None
 if c and c.expired and c.refresh_token:c.refresh(Request())
 if not c or not c.valid:
  if not interactive:raise ValueError('Authorize Drive using scripts/workbook.sh authorize')
  c=InstalledAppFlow.from_client_secrets_file(str(ROOT/'data'/'credentials.json'),SCOPE).run_local_server(port=0)
 TOKEN.parent.mkdir(exist_ok=True);TOKEN.write_text(c.to_json());TOKEN.chmod(0o600)
 return build('drive','v3',credentials=c)
def configured():
 return CONFIG.exists() and TOKEN.exists()
def file_id():
 i=json.loads(CONFIG.read_text())['file_id']
 if not re.fullmatch(r'[A-Za-z0-9_-]+',i):raise ValueError('Invalid Drive ID')
 return i
def download(target):
 from googleapiclient.http import MediaIoBaseDownload
 i=file_id();api=service();meta=api.files().get(fileId=i,fields='mimeType,size').execute()
 if meta['mimeType']!='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet':raise ValueError('Expected original XLSX file')
 if int(meta.get('size',0))>20*1024*1024:raise ValueError('Workbook too large')
 with open(target,'wb') as f:
  request=api.files().get_media(fileId=i);downloader=MediaIoBaseDownload(f,request);done=False
  while not done:_,done=downloader.next_chunk()
def synchronize():
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'source.xlsx';download(p);return sync(p,'drive:'+file_id())
def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['authorize','prepare','sync']);p.add_argument('--file-id');p.add_argument('--output',default='data/TravelAtlas-upgraded.xlsx');a=p.parse_args()
 if a.action=='authorize':
  if not a.file_id or not re.fullmatch(r'[A-Za-z0-9_-]+',a.file_id):p.error('Provide --file-id')
  service(True);CONFIG.write_text(json.dumps({'file_id':a.file_id}));CONFIG.chmod(0o600);print('Drive read-only authorization saved')
 elif a.action=='prepare':
  with tempfile.TemporaryDirectory() as t:
   path=Path(t)/'source.xlsx';download(path)
   output=Path(a.output)
   if output.exists():raise FileExistsError('Output exists; choose another path')
   output.parent.mkdir(parents=True,exist_ok=True);upgrade(path,output);output.chmod(0o600);print('Upgraded copy:',output)
 else:print(json.dumps(synchronize(),indent=2))
if __name__=='__main__':main()
