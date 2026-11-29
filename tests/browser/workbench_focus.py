"""Spoken design requests show actual fixture geometry and guide inside Focus.

Controlled speech and design responses verify the UI/data contract. They do not
claim physical microphone accuracy, model quality, manufacturability or VR optics.
"""
import copy
import sys
import tempfile
import threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
TEXT='Bau mir eine LED-Tischlampe'
PARTS=[
 {'id':'body','name':'Gedrehte Hülse','shape':'lathe','size':[90,150,90],'position':[0,75,0],'rotation':[0,0,0],'material':'metal','profile':[[.18,-.5],[.46,-.4],[.4,.1],[.22,.5]]},
 {'id':'light','name':'LED-Ring','shape':'torus','size':[105,105,8],'position':[0,155,0],'rotation':[90,0,0],'material':'light'},
 {'id':'fastener','name':'Kleine Befestigung','shape':'cylinder','size':[.5,2,.5],'position':[35,140,0],'rotation':[0,0,0],'material':'metal'}]
READY={'id':'a'*32,'state':'ready','stage':'done','message':'Ungeprüfter Konzeptentwurf erstellt.','title':'Tischleuchte als Konzept','parts':PARTS,'questions':[],
 'guide':{'overview':'Konzept mit gedrehter Hülse und sichtbarem LED-Ring.','materials':[{'name':p['name'],'material':p['material'],'size':p['size'],'shape':p['shape']} for p in PARTS],
          'tools':['Maßband','Schraubendreher'],'steps':[{'title':'Passung prüfen','body':'Maße der Hülse vor der Montage mit dem LED-Modul abgleichen.','checks':['Halterung passt ohne Zug auf die Leitung.'],'verified':False}],
          'limits':['Konzept, nicht gefertigt oder technisch geprüft.'],'feasibility':{'status':'concept_only','summary':'Mechanik und Wärmeabfuhr müssen geprüft werden.','questions':['Welches fertige LED-Modul möchtest du verwenden?']}}}
RUNNING={'id':READY['id'],'state':'running','stage':'generating','message':'Dein Entwurf wird berechnet.'}

with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'speech_auto_send':True,'ai_provider':'llamacpp'})
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 status=copy.deepcopy(RUNNING);sent=[];polled=[];cancelled=[]
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
   page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.route('https://**/*',lambda r:r.abort())
   page.add_init_script('window.recStarts=0;window.SpeechRecognition=class{start(){recStarts++;window.currentRec=this;this.onstart?.()}stop(){}abort(){}};')
   page.route('**/api/agents',lambda r:r.fulfill(json={'jobs':[]}))
   page.route('**/api/desktop',lambda r:r.fulfill(json={'supported':True,'plan':None}))
   def chat(route):
    sent.append(route.request.post_data_json)
    if len(sent)>1:
     route.fulfill(json={'reply':'Der LED-Ring sitzt über der Hülse. Die Wärmeabfuhr bleibt noch zu prüfen.','proposals':[],'pending':None})
    else:
     route.fulfill(json={'reply':'Der Konzeptauftrag läuft. Ich zeige den Entwurf und die Anleitung hier, sobald sie vorliegen.','view':'workbench','workbench':RUNNING,'proposals':[],'pending':None})
   page.route('**/api/chat',chat)
   def job_status(route):
    polled.append(route.request.post_data_json)
    route.fulfill(json=status)
   page.route('**/api/workbench/jobs/status',job_status)
   def cancel(route):
    cancelled.append(route.request.post_data_json)
    route.fulfill(json={**status,'state':'cancelled','stage':'cancelled','message':'Auftrag gestoppt.'})
   page.route('**/api/workbench/jobs/cancel',cancel)
   page.goto('http://127.0.0.1:'+str(server.server_port))
   page.wait_for_function('()=>!!window.JarvisBridge&&!!window.JarvisFocus')
   assert page.evaluate('recStarts')==0
   page.evaluate('()=>JarvisBridge.listen()');page.locator('#allow-mic').click();page.wait_for_function('()=>recStarts===1')
   page.evaluate('''text=>{const r=currentRec;const row=[{transcript:text}];row.isFinal=true;r.onresult({results:[row]});r.onend();}''',TEXT)
   page.locator('#focus-workbench').wait_for()
   assert sent and sent[-1]=={'text':TEXT},sent
   assert page.locator('#focus-mode').is_visible()
   assert not page.locator('#focus-workbench canvas[data-rendered-parts]').count() or int(page.locator('#focus-workbench canvas[data-rendered-parts]').first.get_attribute('data-rendered-parts') or 0)==0
   status=copy.deepcopy(READY)
   page.wait_for_function('()=>document.querySelector("#focus-workbench canvas")?.dataset.renderedParts==="3"',timeout=10000)
   assert 'Vorentwurf und die Anleitung sind da' in page.locator('#focus-answer').inner_text()
   assert polled and polled[-1]=={'id':READY['id']},polled
   page.locator('.workbench-guide').get_by_text('Passung prüfen',exact=True).wait_for()
   assert 'Maße der Hülse' in page.locator('.workbench-guide').inner_text()
   assert 'LED-Ring' in page.locator('.workbench-materials').inner_text()
   assert 'nicht gefertigt' in page.locator('.workbench-guide').inner_text()
   page.locator('.workbench-part-list button').first.click()
   assert 'Gedrehte Hülse' in page.locator('.workbench-part-info').inner_text()
   page.locator('.workbench-part-list button').get_by_text('Kleine Befestigung',exact=True).click();page.locator('.workbench-part-zoom').click();assert '0.5 × 2 × 0.5 mm' in page.locator('.workbench-part-info').inner_text()
   page.locator('.workbench-explode').fill('70');page.wait_for_function('()=>document.querySelector("#focus-workbench canvas").dataset.exploded==="0.7"')
   page.locator('.workbench-explode').fill('0');page.locator('.workbench-home').click()
   page.locator('#workbench-wire').check();assert page.locator('#workbench-wire').is_checked()
   assert page.locator('#focus-talk').is_visible()
   assert page.locator('#focus-form').is_hidden()
   assert page.locator('#build-dialog').count()==0 or page.locator('#build-dialog').is_hidden()
   page.locator('#focus-mode').evaluate('e=>e.scrollTop=0')
   page.screenshot(path=str(ROOT/'artifacts/jarvis-workbench-focus.png'))
   page.wait_for_function('()=>recStarts>=2',timeout=7000)
   question='Erkläre mir den LED-Ring und die Wärmeabfuhr'
   page.evaluate('''text=>{const r=currentRec;const row=[{transcript:text}];row.isFinal=true;r.onresult({results:[row]});r.onend();}''',question)
   page.locator('#focus-answer').get_by_text('Der LED-Ring sitzt über der Hülse. Die Wärmeabfuhr bleibt noch zu prüfen.',exact=True).wait_for()
   assert sent[-1]=={'text':question},sent
   assert page.locator('#focus-workbench canvas').is_visible()
   assert page.locator('.workbench-guide').is_visible()
   page.wait_for_function('()=>recStarts>=3',timeout=7000)
   # Failure after a valid result must not invent replacement geometry.
   page.evaluate("data=>JarvisFocus.result({reply:'Überarbeitung fehlgeschlagen; der letzte gültige Entwurf bleibt erhalten.',view:'workbench',workbench:data})",{**READY,'state':'error','message':'Keine gültige neue Geometrie geliefert.'})
   assert page.locator('#focus-mode').is_visible()
   page.evaluate("()=>JarvisFocus.result({reply:'Gespräch gelöscht.',cleared:true,proposals:[]})");assert not page.locator('#focus-workbench canvas').count();assert page.locator('#focus-workbench').is_hidden()
   page.locator('#focus-exit').click();page.wait_for_function('()=>!JarvisFocus.active()')
   assert not errors,errors
   browser.close()
   print('PASS: spoken request reaches chat, running workbench has no fake geometry, local 3D scene and inline guide render from ready fixture, parts and wireframe controls usable, voice controls remain available. Controlled model/recognition fixtures only.')
 finally:
  app.office.stop();app.workshop.stop();app.desktop.stop()
  if hasattr(app,'workbench') and hasattr(app.workbench,'stop'):app.workbench.stop()
  server.shutdown();server.server_close();thread.join(2)
