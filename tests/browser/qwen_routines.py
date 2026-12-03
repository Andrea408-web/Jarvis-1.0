"""Integrated local Qwen selection and real persisted routines; no actual model/provider requests."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});app.web_routines.reader=lambda url:('<html><body>Fixture availability</body></html>',url)
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://localhost:'+str(server.server_port)
 try:
  with patch('backend.small_model.locate',return_value=(Path('server'),Path('qwen2.5-small.gguf'))),patch('backend.llamacpp.status',return_value={'ok':True}),sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto(base);page.wait_for_function('()=>!!JarvisBridge&&!!JarvisQwen&&!!JarvisWebRoutines');page.locator('#qwen-switch').click();page.locator('body.qwen-mode').wait_for();page.locator('#assistant-core-main[data-mode=qwen]').wait_for();assert app.store.settings()['ai_provider']=='llamacpp';assert not app.store.settings()['cloud_enabled'];page.wait_for_function('()=>!document.querySelector("#qwen-transition.play")');page.screenshot(path=str(root/'artifacts/jarvis-qwen.png'))
   page.locator('#focus-window-launch').click();page.locator('#focus-mode[open]').wait_for();page.wait_for_function('()=>document.querySelector("#focus-mode").dataset.mode==="qwen"');page.locator('#focus-exit').click()
   page.locator('#chat-input').fill('Prüfe https://example.com alle 10 Minuten');page.locator('#chat-form button[type=submit]').click();page.locator('#web-routines[open]').wait_for();assert page.locator('#web-routine-minutes').input_value()=='10';assert app.web_routines.list()['routines']==[]
   page.locator('#web-routine-confirm').check();page.locator('#web-routine-form button[type=submit]').click();page.locator('#web-routine-list article').wait_for();page.locator('#web-routine-list').get_by_role('button',name='Jetzt prüfen',exact=True).click();page.locator('#web-routine-list').get_by_text('Die öffentliche Webseite ist erreichbar.',exact=False).first.wait_for();assert app.web_routines.list()['routines'][0]['history']
   page.locator('#web-routine-list').get_by_role('button',name='Pausieren',exact=True).click();page.locator('#web-routine-list').get_by_role('button',name='Aktivieren',exact=True).wait_for();assert not app.web_routines.list()['routines'][0]['enabled'];page.screenshot(path=str(root/'artifacts/jarvis-web-routinen.png'));page.locator('#web-routine-close').click()
   page.locator('#chat-input').fill('Prüfe https://example.com alle 10 Minuten ob „wieder verfügbar“ da steht');page.locator('#chat-form button[type=submit]').click();page.locator('#web-routines[open]').wait_for();assert page.locator('#web-routine-kind').input_value()=='contains';assert page.locator('#web-routine-needle').input_value()=='wieder verfügbar'
   app.web_routines.reader=lambda url:('<html><body>Wieder verfügbar</body></html>',url)
   page.locator('#web-routine-confirm').check();page.locator('#web-routine-form button[type=submit]').click();page.wait_for_function('()=>document.querySelectorAll("#web-routine-list article").length===2');cards=page.locator('#web-routine-list article');target=next(c for c in cards.all() if 'Textprüfung' in c.locator('h3').inner_text());target.get_by_role('button',name='Jetzt prüfen',exact=True).click();target.get_by_text('Gesuchter Text gefunden:',exact=False).first.wait_for();page.locator('#web-routine-close').click()

   page.set_viewport_size({'width':390,'height':844});page.goto(base+'/tablet?layout=phone');page.wait_for_function('()=>window.JarvisDeviceShellReady');page.locator('#assistant-qwen').click();assert page.locator('body').get_attribute('data-mode')=='qwen';assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert not errors,errors;browser.close()
  print('PASS: Qwen local selection and work view, violet reactor, explicit routine creation, actual fixture HTTP check/history/pause, mobile Qwen tab. Model and external websites not exercised.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.office.stop();app.studio_bridge.stop()
