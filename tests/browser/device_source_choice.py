"""Real device shell source selection; inference responses are explicit fixtures.
No physical iPad/iPhone or production model-quality claim.
"""
import json,sys,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'})
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
   for width,height in [(390,844),(1194,900)]:
    page=browser.new_page(viewport={'width':width,'height':height});remote=[];errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    def respond(route):
     remote.append(route.request.post_data_json);route.fulfill(content_type='application/json',body=json.dumps({'reply':'Mac-Antwort mit Quellen.','sources':[]}))
    page.route('**/api/device-ai/chat',respond)
    page.goto(url+'/tablet');page.wait_for_function('()=>window.JarvisDeviceShellReady&&window.JarvisMacConnected');page.locator('#device-voice').uncheck()
    page.locator('#assistant-dual').click();page.wait_for_url('**/index.html?dual=1');page.locator('#assistant-core-main[data-mode=dual]').wait_for()
    page.goto(url+'/tablet');page.wait_for_function('()=>window.JarvisDeviceShellReady&&window.JarvisMacConnected');page.locator('#device-voice').uncheck()
    page.evaluate("() => {window.deviceCalls=[];DeviceAI.record=async()=>({completed:true,size:400000000});DeviceAI.chat=async messages=>{deviceCalls.push(messages);return 'Antwort ausschließlich auf dem Gerät.';};}")
    def send(text):
     page.locator('#device-chat-input').fill(text);page.locator('#chat-send').click();page.wait_for_function('()=>!document.getElementById("chat-send").disabled')
    page.locator('#hud-settings summary').first.click();page.locator('#engine-mode').select_option('auto');send('Erkläre bitte den Regenbogen')
    assert len(remote)==1 and page.evaluate('deviceCalls.length')==0
    assert 'Mac' in page.locator('#assistant-note').inner_text()
    page.locator('#hud-settings summary').first.click();page.locator('#engine-mode').select_option('local');send('Warum leuchtet der Mond?')
    assert len(remote)==1 and page.evaluate('deviceCalls.length')==1
    page.locator('#hud-settings summary').first.click();page.locator('#engine-mode').select_option('auto');page.evaluate("window.dispatchEvent(new Event('offline'))");send('Erkläre bitte das Sonnenlicht')
    assert len(remote)==1 and page.evaluate('deviceCalls.length')==2
    assert not errors,errors;page.close()
   browser.close()
  print('PASS: phone and iPad automatic mode uses connected Mac even with stored device weights; explicit local and offline automatic stay on device. Model replies are fixtures.')
 finally:
  server.shutdown();server.server_close();thread.join(2);app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
