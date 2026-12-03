"""Actual desktop-job start/poll UI with a recording driver; no native Mac action."""
import sys,tempfile,threading
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});executed=[];app.desktop.driver=lambda:SimpleNamespace(execute=lambda step:executed.append(step))
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort());page.goto('http://localhost:'+str(server.server_port));page.wait_for_function('()=>!!window.JarvisLocalTools?.reviewDesktop')
   plan=app.desktop.prepare({'goal':'Teste die Freigabe','steps':[{'type':'open','app':'Notizen'},{'type':'text','text':'Prüfung'}]});plan['supported']=True
   page.evaluate('(data)=>JarvisLocalTools.reviewDesktop(data)',plan);page.get_by_role('button',name='Bestätigen und starten',exact=True).click();assert not executed
   page.locator('#assistant-desktop-review input[type=checkbox]').check();page.get_by_role('button',name='Bestätigen und starten',exact=True).click();page.locator('#assistant-desktop-review [role=status]').filter(has_text='Eingabeschritte ausgeführt').wait_for(timeout=15000);assert len(executed)==2;assert 'ausgeführt' in page.locator('#assistant-desktop-review ul').inner_text();page.get_by_role('button',name='Schließen',exact=True).click();assert not errors,errors;browser.close()
  print('PASS: no desktop execution before checkbox approval, real job starts, actual events/status are polled and shown. Recording driver; no native Mac test.')
 finally:
  server.shutdown();server.server_close();thread.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
