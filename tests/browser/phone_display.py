"""Wish-first reuse wizard and actual tiny offline display. OCR transport is a fixture."""
import io,sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port);stopped=False;picture=io.BytesIO();Image.new('RGB',(600,400),'white').save(picture,format='PNG')
 try:
  with patch('backend.phone_display.native_vision.analyze',return_value={'available':True,'text':'Modellname iPhone 6\nModellnummer A1549\niOS-Version 12.5.7\nSeriennummer PRIVATE-SERIAL\nIMEI 012345678901234','labels':[]}) as vision,sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':1000});errors=[];posts=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:posts.append(r.url) if r.method=='POST' else None)
   page.add_init_script('window.recStarted=0;window.SpeechRecognition=class{start(){recStarted++;window.phoneRec=this}abort(){}};window.cameraRequests=0;navigator.mediaDevices.getUserMedia=()=>{cameraRequests++;return Promise.reject(Error("controlled camera denial"))}')
   page.goto(base+'/index.html');page.wait_for_function('()=>!!JarvisBridge&&!!JarvisPhoneDisplayRequest');page.evaluate("()=>JarvisBridge.sendMessage('Ich will mein altes iPhone als Jarvis-Display nutzen')");page.wait_for_url(base+'/phone-display');assert page.locator('#phone-plan').is_visible();assert page.locator('#phone-identify').is_hidden();assert page.evaluate('cameraRequests')==0;assert posts==[]
   page.locator('[data-idea=core]').click();page.locator('#phone-wish-talk').click();assert page.evaluate('recStarted')==1;page.evaluate('phoneRec.onresult({results:[[{transcript:"Ich möchte den Kern und eine Uhr auf meinem Schreibtisch sehen."}]]})');assert page.locator('#phone-plan').is_visible();page.locator('#phone-place').fill('Schreibtisch');page.locator('#phone-wish-form button.primary').click();page.locator('#phone-identify').wait_for();page.locator('#phone-photo').set_input_files({'name':'info.png','mimeType':'image/png','buffer':picture.getvalue()})
   page.wait_for_function('()=>document.getElementById("phone-model").value==="iPhone 6"');assert page.locator('#phone-ios').input_value()=='12.5.7';assert not page.locator('#phone-confirm').is_checked();assert 'PRIVATE-SERIAL' not in page.content() and '012345678901234' not in page.content();assert page.locator('#phone-photo').input_value()=='';vision.assert_called_once()
   page.locator('#phone-device-form button.primary').click();assert page.locator('#phone-guide').is_hidden();page.locator('#phone-confirm').check();page.locator('#phone-device-form button.primary').click();page.locator('#phone-guide').wait_for();assert 'iPhone 6' in page.locator('#phone-summary').inner_text();assert '/mobile' in page.locator('#phone-steps').inner_text();assert 'Schreibtisch' in page.locator('#phone-summary').inner_text();page.screenshot(path=str(ROOT/'artifacts/jarvis-iphone-anleitung.png'),full_page=True)
   assert not any('/api/chat' in p or '/api/agents' in p for p in posts),posts
   page.goto(base+'/display');page.wait_for_function('()=>document.getElementById("display-time").textContent!=="--:--"');page.locator('#display-core-button').click();assert page.locator('#display-controls').is_hidden();page.locator('#display-core-button').click();page.locator('#display-offline').click();page.locator('#display-offline-status').get_by_text('Display offline gespeichert.',exact=False).wait_for();page.wait_for_function('()=>!!navigator.serviceWorker.controller')
   page.set_viewport_size({'width':667,'height':375});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');page.screenshot(path=str(ROOT/'artifacts/jarvis-altes-iphone-display.png'))
   server.shutdown();server.server_close();thread.join(2);stopped=True;page.reload(wait_until='domcontentloaded');page.wait_for_function('()=>document.getElementById("display-time").textContent!=="--:--"');page.locator('#display-connection').get_by_text('Mac nicht erreichbar',exact=False).wait_for();assert page.locator('#display-core').is_visible();assert not errors,errors;browser.close()
  assert not app.store.history();print('PASS: user wish required before scan; real scan route uses controlled local OCR; confirmation mandatory, no serial/IMEI/raw text displayed, no chat/model calls; ES5 display actually reloads with server off after explicit offline save. Physical old iPhone/Apple Vision accuracy untested.')
 finally:
  app.office.stop();app.workshop.stop();app.desktop.stop()
  if not stopped:server.shutdown();server.server_close();thread.join(2)
