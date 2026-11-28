"""Actual chat dispatch and inline source cards with controlled public page data."""
import sys,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});app.web.reader=lambda url:('<title>Apple · öffentliche Testquelle</title><p>Apple beschreibt auf seiner Website die eigenen Produkte und stellt dort Informationen über Computer, Telefone und weitere Geräte bereit.</p>',url)
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto('http://127.0.0.1:'+str(server.server_port));page.wait_for_function('()=>!!JarvisFocus&&!!JarvisBridge')
   page.evaluate("()=>JarvisBridge.sendMessage('Zeig mir von dem Unternehmen Apple so ein bisschen irgendwas')")
   page.locator('#focus-company').wait_for();assert page.locator('#focus-company>h2').inner_text()=='Apple'
   assert 'Computer, Telefone' in page.locator('.company-grid').inner_text();assert page.locator('.company-grid a').get_attribute('href')=='https://www.apple.com/de/'
   assert 'abgerufen' in page.locator('.company-stamp').inner_text();assert page.locator('#focus-talk').is_visible()
   page.screenshot(path=str(ROOT/'artifacts/jarvis-unternehmen-quellen.png'));page.locator('#focus-exit').click();assert not errors,errors;browser.close();print('PASS: actual company chat route, automatic inline view, source excerpt/time/link, voice control available; controlled page, no live-company-data claim.')
 finally:app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
