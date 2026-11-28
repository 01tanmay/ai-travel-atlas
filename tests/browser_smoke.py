"""Isolated browser smoke test; never reads real travel data."""
import os,tempfile,subprocess,time,urllib.request,sys
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp:
 env={**os.environ,'ATLAS_DB':tmp+'/atlas.sqlite','ATLAS_MEDIA':tmp+'/media'}
 proc=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8765'],env=env)
 try:
  for i in range(60):
   try:
    urllib.request.urlopen('http://127.0.0.1:8765/api/health',timeout=1).close();break
   except OSError:time.sleep(.5)
  else:raise RuntimeError('Server not ready')
  with sync_playwright() as p:
   browser=p.chromium.launch()
   page=browser.new_page(viewport={'width':1280,'height':900})
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   for ident,name,status,when in [('a','Bangalore','Visited','2025-01-01'),('b','Bengaluru','Check','2025-01-01'),('c','Goa','Check','2024-01-01')]:
    assert page.request.put('http://127.0.0.1:8765/api/visits/'+ident,data={'data':dict(name=name,country='India',status=status,when=when,year=when[:4],notes=ident)}).ok
   page.goto('http://127.0.0.1:8765')
   page.get_by_text('Your travel journal',exact=True).wait_for()
   page.get_by_role('button',name='Explore',exact=True).click()
   page.get_by_text('Show unverified discoveries').wait_for()
   page.get_by_text('Show unverified discoveries').click()
   page.get_by_role('button',name='Journeys',exact=True).click()
   page.get_by_role('button',name='Travel timeline',exact=True).click()
   assert page.get_by_role('button',name='Photo memories').count()==0
   page.get_by_role('button',name='Bucket List',exact=True).click()
   page.get_by_text('Travel collections',exact=True).wait_for()
   assert page.locator('nav button').filter(has_text='Discover').count()==0
   page.get_by_role('button',name='Advanced tools',exact=True).click()
   page.locator('nav button').filter(has_text='Discover').click()
   page.get_by_role('button',name='Merge safe duplicates (1)',exact=True).wait_for()
   page.on('dialog',lambda dialog:dialog.accept())
   page.get_by_role('button',name='Merge safe duplicates (1)',exact=True).click()
   page.get_by_text('1 duplicate evidence records merged',exact=True).wait_for()
   assert len(page.request.get('http://127.0.0.1:8765/api/state').json()['visits'])==2
   page.get_by_role('button',name='Settings',exact=True).click()
   page.get_by_text('Data management',exact=True).wait_for()
   assert page.request.get('http://127.0.0.1:8765/api/export').ok
   page.set_viewport_size({'width':390,'height':844})
   page.get_by_role('button',name='Home',exact=True).click()
   page.get_by_text('Your travel journal',exact=True).wait_for()
   page.wait_for_timeout(350)
   assert not errors,errors
   browser.close()
 finally:
  proc.terminate();proc.wait(timeout=10)
