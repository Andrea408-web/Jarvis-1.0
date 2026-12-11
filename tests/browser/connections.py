"""Real browser/server integration. Apple Events/model replies are fixtures, no real mail accessed."""
import sys,tempfile,threading,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from tests.test_connections import MAIL
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.setup_gate.unlock('hehe');app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'});calls=[]
 def native(p):
  calls.append(p)
  if p['op']=='connect':return {'ok':True,'entries':[{'name':'iCloud'}]}
  if p['op']=='mail_list':return {'ok':True,'total':1,'items':[MAIL.copy()]}
  if p['op']=='mail_read':return {'ok':True,'item':{**MAIL,'text':'PRIVATE-INBOX: Bitte bestätige unseren Termin. <script>window.pwned=1</script>'}}
  if p['op']=='mail_archive_preview':return {'ok':True,'target':'Archiv','target_id':'archive-one'}
  if p['op'] in {'mail_archive','mail_reply_draft','reminder_create'}:return {'ok':True,'message':'Apple-Auftrag bestätigt.'}
  if p['op']=='calendar_list':return {'ok':True,'items':[{'title':'Projektbesprechung','start':'2026-12-09T10:00:00Z','end':'2026-12-09T11:00:00Z','location':'Zu Hause','calendar':'Privat'}]}
  if p['op']=='reminders_list':return {'ok':True,'items':[{'title':'Milch kaufen','due':'','list':'Privat'}]}
  raise AssertionError(p)
 app.connections.transport=native;app.llamacpp.endpoint_transport=lambda *args:{'choices':[{'finish_reason':'stop','message':{'content':'Sir, hier ist dein Termin zusammengefasst.'}}]}
 original_subject=MAIL['subject']
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://localhost:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   def supported(route):
    data=route.fetch().json();data.update(supported=True,can_configure=True);route.fulfill(json=data)
   page.route('**/api/connections/status',supported);page.goto(base);page.wait_for_function('()=>!!window.JarvisConnections');assert not calls
   page.locator('#workspace-tools-open').click();page.locator('#connections-open').click();panel=page.locator('#connections-dialog');panel.wait_for(state='visible');assert not calls
   mail=panel.locator('.connection-service').filter(has_text='Apple Mail');mail.get_by_role('button',name='Verbinden',exact=True).click();panel.get_by_text('Projekt <img src=x onerror=alert(1)>',exact=True).wait_for();assert not page.evaluate('window.pwned');assert panel.locator('[data-list] img').count()==0
   panel.get_by_role('button',name='Nachricht ansehen',exact=True).click();panel.locator('[data-detail] pre').filter(has_text='PRIVATE-INBOX').wait_for();assert not page.evaluate('window.pwned')
   panel.get_by_label('Frage oder Auftrag zur Nachricht').fill('Fasse die Mail zusammen');panel.get_by_role('button',name='Jarvis lokal fragen',exact=True).click();panel.locator('[data-detail] pre').filter(has_text='Termin zusammengefasst').wait_for();assert app.store.history()==[]
   panel.get_by_role('button',name='Archivieren …',exact=True).click();panel.get_by_role('button',name='Bestätigen und ausführen',exact=True).wait_for();assert not any(c['op']=='mail_archive' for c in calls)
   panel.get_by_role('button',name='Abbrechen',exact=True).click();panel.get_by_role('button',name='Archivieren …',exact=True).click();panel.get_by_role('button',name='Bestätigen und ausführen',exact=True).click();panel.get_by_role('status').filter(has_text='Apple-Auftrag bestätigt').wait_for();assert sum(c['op']=='mail_archive' for c in calls)==1
   for service,name in [('calendar','Kalender'),('reminders','Erinnerungen')]:
    panel.locator('.connection-service').filter(has_text=name).get_by_role('button',name='Verbinden',exact=True).click();panel.get_by_role('status').filter(has_text='Einträge').wait_for()
   panel.get_by_label('Erinnerungstitel').fill('Unterlagen mitnehmen');panel.get_by_role('button',name='Erinnerung prüfen',exact=True).click();assert not any(c['op']=='reminder_create' for c in calls);panel.get_by_role('button',name='Bestätigen und ausführen',exact=True).click();panel.get_by_role('status').filter(has_text='Apple-Auftrag bestätigt').wait_for();assert calls[-1]['title']=='Unterlagen mitnehmen'
   MAIL['subject']='Projektbesprechung am Mittwoch'
   panel.get_by_role('button',name='Überblick',exact=True).click();panel.get_by_role('status').filter(has_text='Frisch geladener').wait_for();page.screenshot(path=str(root/'artifacts/jarvis-verbindungen.png'))
   panel.get_by_role('button',name='Schließen',exact=True).click();assert not panel.inner_text().find('PRIVATE-INBOX')>=0;assert not page.evaluate('JSON.stringify(localStorage).includes("PRIVATE-INBOX")');assert not errors,errors
   # Same connector page is usable on a phone/iPad, with server-checked local setup.
   mobile=browser.new_page(viewport={'width':390,'height':844});mobile.route('**/api/connections/status',supported);mobile.goto(base+'/connections');mobile.locator('#connections-dialog').wait_for(state='visible');assert mobile.locator('#connections-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth+1');mobile.wait_for_function('()=>document.querySelector("#connections-dialog").getAttribute("aria-busy")!=="true"');mobile.unroute_all(behavior='wait');mobile.close();page.unroute_all(behavior='wait');browser.close()
  print('PASS: explicit connect, real read/ask requests, inert mail text, no DB/localStorage mail cache, cancel and confirm before archive/reminder creation, fresh overview, compact phone panel. Mac and model are fixtures.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
