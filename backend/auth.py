"""Optional authenticated isolated deployment, one private workspace per instance."""
import os,base64,hmac
from starlette.responses import Response
def install(app):
 user=os.getenv('ATLAS_USERNAME','');password=os.getenv('ATLAS_PASSWORD','')
 if bool(user)!=bool(password):raise RuntimeError('Configure both ATLAS_USERNAME and ATLAS_PASSWORD')
 if password and len(password)<16:raise RuntimeError('Use an ATLAS_PASSWORD of at least 16 characters')
 @app.middleware('http')
 async def guard(request,call_next):
  if user:
   expected=base64.b64encode((user+':'+password).encode()).decode()
   actual=request.headers.get('authorization','')
   if not hmac.compare_digest(actual.encode(),('Basic '+expected).encode()):
    return Response('Authentication required',status_code=401,headers={'WWW-Authenticate':'Basic realm="Private TravelAtlas", charset="UTF-8"','Cache-Control':'no-store'})
   if request.method not in ('GET','HEAD','OPTIONS'):
    origin=request.headers.get('origin')
    # Require same-origin browser mutations; non-browser clients may omit Origin.
    if origin and origin.rstrip('/') not in ('http://'+request.headers.get('host',''),'https://'+request.headers.get('host','')):
     return Response('Cross-origin request denied',status_code=403)
  response=await call_next(request)
  if request.url.path.startswith('/api/') or user:response.headers['Cache-Control']='no-store'
  response.headers['X-Content-Type-Options']='nosniff'
  response.headers['Referrer-Policy']='no-referrer'
  return response
