"""Extract folder names from a Takeout HTML index without reading media."""
import argparse,json,re
from html.parser import HTMLParser
from pathlib import Path
from backend.import_excel import stable
from backend.main import connect
class Albums(HTMLParser):
 def __init__(self):
  super().__init__();self.depth=0;self.parts=[];self.names=[]
 def handle_starttag(self,tag,attrs):
  if self.depth: self.depth+=1
  elif 'extracted-folder-name' in dict(attrs).get('class','').split(): self.depth=1;self.parts=[]
 def handle_endtag(self,tag):
  if self.depth:
   self.depth-=1
   if not self.depth: self.names.append(''.join(self.parts).strip())
 def handle_data(self,data):
  if self.depth:self.parts.append(data)
def read_albums(path):
 p=Albums();p.feed(Path(path).read_text(encoding='utf-8'));return sorted(set(n for n in p.names if n and not re.fullmatch(r'Photos from \d{4}',n) and n not in ('Archive','Trash','Locked Folder','Failed Videos')))
def import_selected(path,selected):
 available=set(read_albums(path));count=0
 with connect() as c:
  for name in selected:
   if name not in available: raise ValueError('Album not in index')
   row={'name':name,'status':'Check','source':'Google Photos album title','notes':'Candidate only; verify place and date'}
   count+=c.execute('INSERT OR IGNORE INTO records VALUES (?,?,?)',(stable('visits',row),'visits',json.dumps(row))).rowcount
 return count
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('html');p.add_argument('--select',nargs='*');a=p.parse_args()
 if a.select: print('Imported',import_selected(a.html,a.select))
 else: print('\n'.join(read_albums(a.html)))
