"""One visible setup click, no model dependency or GB download; native installer fixture."""
import sys,tempfile,threading,time
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory()as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});app.natural_voice.status=lambda:{'installed':True};entered=threading.Event();release=threading.Event();voice=Mock();voice.status.return_value={'installed':True,'message':'Bereit.'}
 def install(*args):entered.set();release.wait(3);return voice
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
 try:
  with patch('backend.small_voice_setup.install',side_effect=install)as installer,sync_playwright()as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];model_requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:model_requests.append(r.url)if '/api/qwen-runtime/'in r.url else None);page.route('https://**/*',lambda r:r.abort());page.route('**/api/qwen-runtime/**',lambda r:r.fulfill(status=503,content_type='application/json',body='{"error":"Model setup fixture unavailable"}'))
   page.goto('http://localhost:'+str(server.server_port));page.locator('#assistant-setup-open').click();page.locator('#assistant-setup[open]').wait_for();page.locator('#setup-voice-status').filter(has_text='Ein Klick').wait_for();text=page.locator('#assistant-setup').inner_text();assert '2 GB'not in text and '3B'not in text;assert page.locator('#setup-model-install').count()==0;assert page.locator('#setup-voice-approved').count()==0;assert not model_requests
   page.screenshot(path=str(root/'artifacts/jarvis-stimmen-einfach.png'))
   page.locator('#setup-qwen-install').click();assert entered.wait(1);page.locator('#setup-qwen-install[aria-busy=true]').wait_for();assert page.locator('#setup-qwen-install').is_disabled();release.set();page.locator('#setup-voice-status').filter(has_text='Fertig.').wait_for();installer.assert_called_once();assert page.locator('#setup-qwen-test').is_enabled();assert page.locator('#setup-dual-test').is_enabled();assert not model_requests;assert not errors,errors;browser.close()
  print('PASS: one setup click, missing model service does not block voices, no large-model requests or checkbox maze, actual worker states/ready tests. Native installation is a fixture.')
 finally:
  release.set();server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
