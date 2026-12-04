"""Main-page modes and approved Safari workflow; DOM effects use a real browser.
Native Apple Events and model responses are fixtures, not a real Mac/model test.
"""
import copy,json,sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from backend.browser_workspace import DOM
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
fixture={'url':'https://example.com/form','title':'Kontaktformular','window_id':42,'text':'Kontakt aufnehmen','controls':[{'ref':'1','tag':'input','type':'text','label':'Betreff','href':''}]}
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'});actions=[];models=[]
 def native(payload):
  if payload.get('operation')=='tabs':return {'tabs':[{k:fixture[k] for k in ('window_id','url','title')}|{'tab_index':0}]}
  if payload.get('action'):actions.append(payload);return {'ok':True,'message':'Text ins bestätigte Feld eingetragen.'}
  return copy.deepcopy(fixture)
 app.browser_workspace.transport=native
 def model(path,payload=None):
  if path=='/health':return {'status':'ok'}
  models.append(payload);prompt=payload['messages'][-1]['content']
  if payload.get('response_format'):
   text=json.dumps({'tool':'browser_prepare','args':{'action':'fill','ref':'1','text':'Bitte um Rückruf'}}) if 'Bisherige Werkzeugergebnisse' in prompt else json.dumps({'tool':'browser_inspect','args':{}})
  else:text='Sir, die Texteingabe ins gelesene Feld Betreff ist vorbereitet und wartet auf deine Bestätigung.'
  return {'choices':[{'finish_reason':'stop','message':{'content':text}}]}
 app.llamacpp.endpoint_transport=model
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
 try:
  with patch('backend.small_model.locate',return_value=(Path('server'),Path('qwen2.5-small.gguf'))),patch('backend.llamacpp.status',return_value={'ok':True}),sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto('http://localhost:'+str(server.server_port));page.wait_for_function('()=>!!window.JarvisBrowserWorkspace&&!!window.JarvisDual');page.locator('#qwen-switch').click();page.locator('body.qwen-mode').wait_for();page.locator('#assistant-core-main[data-mode=qwen]').wait_for();page.wait_for_timeout(1700);assert page.locator('dialog[open]').count()==0
   page.screenshot(path=str(root/'artifacts/jarvis-qwen-core-workspace.png'))
   page.locator('#browser-connect-open').click();page.locator('.browser-workspace-dialog input[type=checkbox]').check();page.get_by_role('button',name='Geöffneten Tab verbinden',exact=True).click();page.locator('.browser-workspace-dialog [role=status]').filter(has_text='Verbunden:').wait_for();page.locator('.browser-workspace-dialog').get_by_role('button',name='Schließen',exact=True).click()
   page.locator('#chat-input').fill('Bitte ergänze den Betreff im verbundenen Safari-Formular');page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.locator('#messages [data-actor=qwen]').wait_for();page.locator('.assistant-live-task [role=status]').filter(has_text='Abgeschlossen').wait_for();assert not actions;assert len(models)==3,models
   page.get_by_role('button',name='Browseraktion prüfen',exact=True).click();page.get_by_role('button',name='Bestätigen und ausführen',exact=True).click();assert not actions
   page.locator('.browser-workspace-dialog input[type=checkbox]').check();page.get_by_role('button',name='Bestätigen und ausführen',exact=True).click();page.locator('.browser-workspace-dialog [role=status]').filter(has_text='eingetragen').wait_for();assert len(actions)==1;page.locator('.browser-workspace-dialog').get_by_role('button',name='Schließen',exact=True).click()
   page.locator('#dual-mode-open').click();page.locator('#assistant-core-main[data-mode=dual]').wait_for();page.wait_for_timeout(1700);assert page.locator('dialog[open]').count()==0;page.screenshot(path=str(root/'artifacts/jarvis-dual-core-workspace.png'))
   page.locator('#chat-input').fill('Prüft gemeinsam das verbundene Formular');page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.wait_for_function('()=>document.querySelectorAll(".assistant-live-task [role=status]").length===2&&Array.from(document.querySelectorAll(".assistant-live-task [role=status]")).every(e=>e.textContent.includes("Abgeschlossen"))');assert page.locator('#messages [data-actor=jarvis]').count()==2;assert page.locator('#messages [data-actor=qwen]').count()==2;assert len(actions)==1;assert not errors,errors
   # Both modes must reach the existing command handler before inference.
   page.evaluate("() => {const old=JarvisExtras.command;window.openCommands=[];JarvisExtras.command=async text=>{if(text==='Öffne YouTube'){openCommands.push(text);return {reply:'Öffnen an die vorhandene Desktop-Steuerung übergeben.',proposals:[]};}return old(text);};}")
   previous=len(models)
   for mode in ('dual','qwen'):
    if mode=='qwen':page.locator('#qwen-switch').click();page.locator('body.qwen-mode').wait_for()
    page.locator('#chat-input').fill('Öffne YouTube');page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.wait_for_function("n=>window.openCommands.length===n",arg=1 if mode=='dual' else 2)
    page.wait_for_function('()=>!JarvisBridge.interaction().busy')
   assert len(models)==previous;assert not errors,errors
   # Artifact requests in DUAL must reach the real chat/workbench dispatcher,
   # not be converted to a text-only collaboration job.
   page.locator('#dual-mode-open').click()
   routed=[]
   def artifact(route):
    routed.append(route.request.post_data_json['text']);route.fulfill(content_type='application/json',body=json.dumps({'reply':'Arbeitsauftrag im Dispatcher angekommen.','proposals':[]}))
   page.route('**/api/chat',artifact)
   for text in ('Baue mir ein 3D-Modell einer Tischlampe','Erstelle mir eine Website für einen Radladen'):
    page.locator('#chat-input').fill(text);page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.wait_for_function('()=>!JarvisBridge.interaction().busy');assert routed[-1]==text
   page.unroute('**/api/chat',artifact);assert len(models)==previous
   # Test the exact native DOM script separately on a rendered public-URL fixture.
   dom=browser.new_page();dom.route('https://example.com/**',lambda r:r.fulfill(content_type='text/html',body='<html><body><label>Betreff<input name="subject" value="DoNotRead"></label><input type="password" name="password" value="DoNotRead"><span hidden>HiddenSecret</span><button onclick="this.dataset.count=String(Number(this.dataset.count||0)+1)">Weiter</button></body></html>'));dom.goto('https://example.com/form')
   def run(arg):return dom.evaluate('(v)=>JSON.parse((0,eval)("(function(ARG){return "+v.source+";})("+JSON.stringify(v.arg)+")"))',{'arg':arg,'source':DOM})
   data=run({});assert len(data['controls'])==2;assert 'DoNotRead' not in json.dumps(data);assert 'HiddenSecret' not in data['text']
   target=data['controls'][0];run({'action':'fill','target':target,'text':'Neuer Betreff','url':data['url']});assert dom.locator('input[name=subject]').input_value()=='Neuer Betreff'
   target=data['controls'][1];run({'action':'click','target':target,'text':'','url':data['url']});assert dom.locator('button').get_attribute('data-count')=='1'
   dom.locator('button').evaluate('e=>e.textContent="Geändert"')
   try:run({'action':'click','target':target,'text':'','url':data['url']});raise AssertionError('Changed target clicked')
   except Exception as e:assert 'Ziel hat sich geändert' in str(e),e
   assert dom.locator('button').get_attribute('data-count')=='1';browser.close()
  print('PASS: main-page Qwen/dual, real sequential jobs, visible approval before browser action, exact DOM fill/click and changed-target rejection, no credential/hidden-value extraction. Native Safari transport/model are fixtures.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
