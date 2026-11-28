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
   page.goto('http://127.0.0.1:8765')
   page.get_by_text('Your travel journal',exact=True).wait_for()
   page.get_by_role('button',name='Explore',exact=True).click()
   page.get_by_text('Show unverified discoveries').wait_for()
   page.get_by_text('Show unverified discoveries').click()
   page.get_by_role('button',name='Journeys',exact=True).click()
   page.get_by_role('button',name='Travel timeline',exact=True).click()
   assert page.get_by_role('button',name='Photo memories').count()==0
   page.get_by_role('button',name='Collections',exact=True).click()
   page.get_by_text('Travel collections',exact=True).wait_for()
   assert not errors,errors
   browser.close()
 finally:
  proc.terminate();proc.wait(timeout=10)
