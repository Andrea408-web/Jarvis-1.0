"""Real browser handoff/popups/greetings; Mac execution and audio are explicit fixtures."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from backend.voice_mix import encode
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'});models=[];starts=[]
 app.llamacpp.endpoint_transport=lambda *args:models.append(args) or {'status':'ok'}
 plan={'id':'test-plan','state':'review','goal':'Öffne YouTube','completed':0,'steps':[{'type':'website','url':'https://www.youtube.com'}],'message':'Öffnen vorbereitet.'}
 app.desktop.prepare=Mock(return_value={'supported':True,'plan':plan});app.desktop.start=Mock(side_effect=lambda ident:starts.append(ident) or {'supported':True,'plan':{**plan,'state':'running'}})
 app.companion_window.open=Mock(side_effect=ValueError('Das native Fenster ist in diesem Linux-Test nicht verfügbar.'))
 app.qwen_voice.synthesize=Mock(return_value=encode([0.]*1600));app.dual_voice.synthesize=app.qwen_voice.synthesize
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://localhost:'+str(server.server_port)
 try:
  with patch('backend.input_access.status',return_value={'supported':True,'trusted':False,'message':'Systemeinstellungen → Datenschutz & Sicherheit → Bedienungshilfen öffnen.'}),sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];jobs=[]
   page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:jobs.append(r.url) if r.method=='POST' and r.url.endswith('/api/dual-assistants/jobs') else None)
   page.route('https://**/*',lambda r:r.abort());page.goto(base);page.wait_for_function('()=>!!window.JarvisDesktopControl&&!!window.JarvisAssistantCompanion&&!!window.JarvisDual')
   def send(text):
    page.locator('#chat-input').fill(text);page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.wait_for_function('()=>!JarvisBridge.interaction().busy')
   for mode in ['jarvis','qwen','dual']:
    page.locator('[data-work-mode='+mode+']').click();send('Hallo');page.get_by_text('Schön, dich zu hören.',exact=False).last.wait_for();assert not page.locator('.assistant-live-task').count()
   assert not jobs;assert not starts
   page.locator('[data-work-mode=jarvis]').click();send('Öffne YouTube');page.get_by_role('button',name='Mit Qwen ausführen',exact=True).click();page.get_by_text('Der Öffnen-Auftrag läuft',exact=False).last.wait_for();page.wait_for_function('()=>!JarvisBridge.interaction().busy');assert starts==['test-plan'];assert app.companion_window.open.call_count==1
   with page.expect_popup() as pop:
    page.get_by_role('button',name='Kleinen Browser-Begleiter öffnen',exact=True).click()
   popup=pop.value;popup.on('pageerror',lambda e:errors.append(str(e)));popup.wait_for_load_state();popup.get_by_role('status').filter(has_text='Bereit').wait_for();assert popup.locator('#name').inner_text()=='QWEN'
   popup.locator('details').evaluate('e=>e.open=true');popup.locator('#input').fill('Hallo');popup.locator('form').evaluate('e=>e.requestSubmit()');popup.locator('#messages').filter(has_text='Schön, dich zu hören.').wait_for();assert not jobs
   popup.locator('details').evaluate('e=>e.open=false');popup.evaluate('scrollTo(0,0)')
   popup.screenshot(path=str(root/'artifacts/qwen-neuer-begleiter.png'));popup.close()
   send('Bewege meine Maus');page.locator('#mac-desktop[open]').wait_for();page.locator('#mac-input-state').filter(has_text='Bedienungshilfen').wait_for();assert starts==['test-plan'];page.locator('#mac-app-close').click()
   page.locator('[data-work-mode=dual]').click();send('Öffne YouTube');assert app.companion_window.open.call_args.args[0].endswith('/assistant-companion?actor=dual');assert len(starts)==2
   with page.expect_popup() as pop:
    page.get_by_role('button',name='Kleinen Browser-Begleiter öffnen',exact=True).last.click()
   popup=pop.value;popup.on('pageerror',lambda e:errors.append(str(e)));popup.wait_for_load_state();popup.get_by_role('status').filter(has_text='Bereit').wait_for();assert popup.locator('#name').inner_text()=='JARVIS × QWEN'
   popup.locator('#core[data-mode=dual]').wait_for();popup.screenshot(path=str(root/'artifacts/dual-neuer-begleiter.png'));popup.close()
   for route in ['/astra.js','/astra.css','/astra-panel.html','/astra-panel.js']:
    assert page.request.get(base+route).status==404,route
   assert page.get_by_role('button',name='Astra',exact=True).count()==0
   assert not errors,errors;browser.close()
  print('PASS: greeting bypass in all three modes; Jarvis→Qwen action handoff; real small browser popup; missing native support offers explicit fallback; mouse instructions before any action; Dual gets its own actor; Astra routes removed. Native Mac execution/audio are fixtures.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
