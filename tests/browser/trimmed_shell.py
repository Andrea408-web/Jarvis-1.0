"""Actual pared-down desktop shell and preserved local voice-message entry.

No model, native contact import, call, message send or microphone recording is used.
"""
import sys,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False})
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.route('https://**/*',lambda r:r.abort())
   page.goto(base+'/index.html');page.wait_for_function('()=>!!JarvisBridge&&!!JarvisExtras&&!!JarvisFocus&&!!DeviceStore&&!!JarvisAstra')
   assert page.locator('#jarvis-app-open').count()==0
   assert page.locator('#jarvis-app-menu').count()==0
   assert page.locator('[data-voice-message-open]').is_visible()
   assert page.get_by_role('button',name='Zu Astra wechseln',exact=True).is_visible()
   assert page.locator('a[href="/aeris"]').is_visible()
   assert page.locator('#focus-window-launch').is_visible()
   assert page.locator('.jarvis-saved-projects').is_visible()
   assert not page.get_by_role('button',name='Techniklabor',exact=True).count()
   assert page.locator('#technik-lab').count()==0
   # A pre-existing browser-local build survives the new shell and voice panel.
   saved={'title':'Vorhandener Entwurf','fixture':True,'parts':[{'name':'Bisheriges Bauteil','shape':'box','size':[20,10,15],'position':[0,5,0],'material':'wood'}]}
   page.evaluate('async value=>DeviceStore.set("jarvis-workshop-v1",value)',saved)
   page.locator('[data-voice-message-open]').click()
   page.locator('#mac-contacts-dialog[open]').wait_for()
   assert page.url==base+'/index.html'
   frame=page.frame_locator('#mac-contacts-frame')
   frame.locator('#desk-voice-kind').wait_for(state='visible')
   assert frame.locator('#desk-voice-start').is_visible()
   assert frame.locator('#desk-voice-kind').input_value()=='own'
   assert not page.locator('#focus-mode[open]').count()
   page.locator('#mac-contacts-dialog button').first.click()
   page.wait_for_function('()=>document.getElementById("mac-contacts-frame").getAttribute("src")==="about:blank"')
   assert page.evaluate('()=>DeviceStore.get("jarvis-workshop-v1")')==saved
   assert page.locator('.jarvis-saved-projects').is_visible()
   assert not errors,errors
   page.screenshot(path=str(ROOT/'artifacts/jarvis-aufgeraeumt.png'))
   browser.close()
  print('PASS: no phone-shaped app launcher or old Techniklabor, direct Astra/Aeris/Workbench/saved-build entries, real voice-message panel on desktop without mode switch; saved local build unchanged. No model, send, call or recording claim.')
 finally:
  app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
