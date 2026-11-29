"""Actual capability selection, website artifact and pinned core; controlled model transport."""
import json,sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
site=json.dumps({'title':'Fahrradwerkstatt Nord','intro':'Reparatur und Pflege für dein Fahrrad.','sections':[{'title':'Reparieren','text':'Beschreibe, welches Problem dein Fahrrad hat.'},{'title':'Pflegen','text':'Plane die regelmäßige Pflege deiner Bremsen und Reifen.'},{'title':'Vorbeikommen','text':'Ergänze Adresse und Öffnungszeiten vor Veröffentlichung.'}]})
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'});release=threading.Event();entered=threading.Event();count=[0]
 def model(*args,**kwargs):
  count[0]+=1
  if count[0]==2:entered.set();release.wait(10)
  return site
 app.code_room._generate=Mock(side_effect=model);app.llamacpp.chat=Mock(side_effect=AssertionError('Capability guide/website must not fall back to text chat'))
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto(base+'/index.html');page.wait_for_function('()=>!!JarvisBridge&&!!JarvisFocus&&!!JarvisCapabilities');assert page.locator('.core-svg').evaluate('e=>getComputedStyle(e).filter')=='none';assert page.locator('.core-svg .ring-line').first.evaluate('e=>getComputedStyle(e).stroke')=='rgb(232, 197, 107)';assert page.evaluate('typeof JarvisPhoneDisplayRequest')=='undefined';page.wait_for_load_state('networkidle');page.screenshot(path=str(ROOT/'artifacts/jarvis-gold-normal.png'));page.evaluate("()=>JarvisBridge.sendMessage('Jarvis, was kann ich machen?')");page.locator('#jarvis-capabilities[open]').wait_for();assert count[0]==0;assert page.locator('[data-capability=phone]').count()==0
   page.locator('[data-capability=website]').click();page.locator('#cap-input').fill('meine Fahrradwerkstatt, freundlich und hell');page.locator('#jarvis-capabilities').screenshot(path=str(ROOT/'artifacts/jarvis-moeglichkeiten.png'));page.locator('#cap-go').click()
   page.locator('#focus-mode[open]').wait_for();page.locator('#focus-preview').wait_for();page.frame_locator('#focus-preview').locator('h1').get_by_text('Fahrradwerkstatt Nord',exact=True).wait_for();assert page.locator('#focus-download').get_attribute('href').startswith('/site/')
   assert not page.locator('#task-board[open]').count();assert count[0]==1
   with page.expect_popup() as view:page.locator('#focus-open-site').click()
   large=view.value;large.locator('h1').get_by_text('Fahrradwerkstatt Nord',exact=True).wait_for();large.close()
   page.locator('#focus-minimal').click();assert page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")')
   page.evaluate("()=>JarvisBridge.sendMessage('Erstelle eine Website für meine Fahrradwerkstatt in Blau')");assert entered.wait(3);assert page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")');page.wait_for_function('()=>document.getElementById("focus-mode").dataset.working==="true"');page.locator('#focus-mode').screenshot(path=str(ROOT/'artifacts/jarvis-kern-arbeit.png'));release.set()
   page.locator('#focus-core-summary').get_by_text('Deine Website ist fertig.',exact=False).wait_for();assert page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")');page.locator('#focus-result-open').click();assert page.locator('#focus-preview').is_visible()
   app.code_room._generate=Mock(return_value='defektes JSON')
   page.evaluate("()=>JarvisBuildOpen('Entwirf einen Kabelhalter als 3D-Modell')");page.locator('#focus-copy-error').wait_for();assert 'keine gültigen 3D-Bauteile' in page.locator('#focus-answer').inner_text()
   page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.copiedDiagnostic=text}}})");page.locator('#focus-copy-error').click();assert page.evaluate('JSON.parse(copiedDiagnostic).kind')=='3d';app.llamacpp.chat.assert_not_called();assert not errors,errors;browser.close()
  print('PASS: no-model capabilities question; real website job/artifact inline; pinned core survives work/result and shows actual work; failing real 3D pipeline exposes copyable diagnostics. Controlled model data; no actual model quality claim.')
 finally:
  release.set();app.workbench.clear();app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
