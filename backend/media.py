"""Private image import; decode and re-encode to remove embedded metadata."""
import hashlib,io,os,datetime
from pathlib import Path
from PIL import Image,ImageOps,UnidentifiedImageError
MAX_BYTES=15*1024*1024
def save_image(raw,root):
 if not raw or len(raw)>MAX_BYTES:raise ValueError('Image must be 1–15 MB maximum')
 try:
  with Image.open(io.BytesIO(raw)) as im:
   if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height>40000000:raise ValueError('Unsupported or oversized image')
   im=ImageOps.exif_transpose(im)
   im.thumbnail((2400,2400))
   out=io.BytesIO()
   im.convert('RGB').save(out,format='JPEG',quality=88)
 except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as e:raise ValueError('Invalid image') from e
 data=out.getvalue();name=hashlib.sha256(data).hexdigest()+'.jpg'
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 dest=root/name
 if not dest.exists():
  with dest.open('xb') as f:f.write(data)
  os.chmod(dest,0o600)
 return name
def photo_record(name,title,album,day,trip_id):
 ts=''
 if day:
  ts=str(int(datetime.datetime.combine(datetime.date.fromisoformat(day),datetime.time(),tzinfo=datetime.timezone.utc).timestamp()))
 return dict(title=title[:200],album=album[:200],timestamp=ts,latitude=None,longitude=None,url='/api/media/'+name,trip_id=trip_id)
