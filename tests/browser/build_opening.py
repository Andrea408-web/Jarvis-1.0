"""Real chat yes-to-open route with controlled speech/model text, no geometry claims."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'speech_auto_send':True,'ai_provider':'llamacpp'})
 app.llamacpp.chat=Mock(return_value={'reply':'Wir können einen neuen Gegenstand planen. Soll ich das Techniklabor öffnen?','proposed_actions':[]})
 app.code_room._generate=Mock(side_effect=AssertionError('Opening a view is not generation'))
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.add_init_script('window.recStarts=0;window.SpeechRecognition=class{start(){recStarts++;window.currentRec=this;this.onstart?.()}stop(){}abort(){}};')
   page.goto(base+'/index.html');page.wait_for_function('()=>!!window.JarvisBridge&&!!window.JarvisFocus')
   page.evaluate("()=>JarvisBridge.sendMessage('Ich möchte über eine neue Bastelidee sprechen.')")
   page.locator('#messages').get_by_text('Soll ich die 3D-Bauansicht öffnen?',exact=False).wait_for()
   assert not page.locator('#focus-mode[open]').count()
   page.evaluate('()=>JarvisBridge.listen()');page.locator('#allow-mic').click();page.wait_for_function('()=>recStarts===1')
   page.evaluate('()=>{const r=currentRec,row=[{transcript:"Ja bitte"}];row.isFinal=true;r.onresult({results:[row]});r.onend();}')
   page.locator('#focus-workbench').wait_for();assert page.locator('#focus-mode').is_visible();page.locator('#focus-answer').get_by_text('Was möchtest du',exact=False).wait_for()
   page.wait_for_function('()=>recStarts>=2');assert page.locator('#technik-lab').count()==0;app.code_room._generate.assert_not_called();app.llamacpp.chat.assert_called_once()
   page.goto(base+'/index.html?workbench=1');page.locator('#focus-workbench').wait_for();assert page.locator('#focus-mode').is_visible();assert 'workbench=' not in page.url
   assert page.locator('#technik-lab').count()==0;assert not errors,errors;browser.close()
  print('PASS: actual chat offer, spoken yes opens owner-scoped build view, asks real missing details, microphone resumes, direct Aeris/TV URL entry works; no generation/model-quality claim.')
 finally:
  app.workbench.clear();app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
