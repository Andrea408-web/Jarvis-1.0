"""View switching without model/voice installation, inference or download calls."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory()as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':True});server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
 try:
  with patch('backend.small_model.locate',side_effect=ValueError('No model installed'))as locate,patch('backend.llamacpp.status',return_value={'ok':False})as status,patch('backend.easy_setup.prepare',side_effect=AssertionError('No model download'))as download,patch.object(app.qwen_voice_setup,'start',side_effect=AssertionError('No voice download'))as voice,sync_playwright()as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];calls=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:calls.append(r.url));page.route('https://**/*',lambda r:r.abort());page.goto('http://localhost:'+str(server.server_port));page.wait_for_function('()=>!!window.JarvisBridge&&!!window.JarvisQwen?.select')
   page.route('**/api/status',lambda r:r.fulfill(status=503,content_type='application/json',body='{"error":"Status unavailable"}'));page.locator('#qwen-switch').click();page.locator('body.qwen-mode').wait_for();page.locator('#assistant-core-main[data-mode=qwen]').wait_for();assert app.store.settings()['assistant_identity']=='qwen';assert page.locator('dialog[open]').count()==0
   page.locator('#assistant-mode-switch [data-work-mode=jarvis]').click();page.wait_for_function('()=>!document.body.classList.contains("qwen-mode")');assert app.store.settings()['assistant_identity']=='jarvis'
   page.locator('#chat-input').fill('Öffne Gwen');page.locator('#chat-form').evaluate('e=>e.requestSubmit()');page.locator('body.qwen-mode').wait_for();assert page.locator('dialog[open]').count()==0
   assert not any('/api/assistant-speech'in c or '/api/chat'in c for c in calls),calls
   download.assert_not_called();voice.assert_not_called();locate.assert_not_called();assert not errors,errors;browser.close()
  print('PASS: Qwen/Jarvis views and spoken Gwen alias switch without model files, a running inference engine, voice installation, auto-speech or download. No readiness claimed.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
