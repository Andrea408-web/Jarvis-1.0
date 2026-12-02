"""Mac setup UI and real reviewed Desktop state machine with fake OS driver only."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});events=[]
 class Driver:
  def execute(self,step):events.append(step)
 app.desktop.driver=Driver
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://localhost:'+str(server.server_port)
 try:
  with patch('backend.mac_app.status',return_value={'supported':True,'installed':False,'path':'/Applications/Jarvis.app','running':True,'window_visible':False}),patch('backend.input_access.status',return_value={'supported':True,'trusted':True,'message':'Maus- und Tastaturzugriff freigegeben.'}),patch('backend.desktop.resolve_app',return_value={'name':'Finder','bundle':'com.apple.finder'}),sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto(base+'/index.html');page.wait_for_function('()=>!!JarvisMacDesktop&&!!JarvisBridge');page.locator('#mac-desktop-open').click();page.locator('#mac-desktop[open]').wait_for();page.locator('#mac-input-state').get_by_text('freigegeben',exact=False).wait_for();assert not events
   page.locator('#mac-mouse-prepare').click();page.locator('#mac-steps li').first.wait_for();assert page.locator('#mac-steps li').count()==3;assert not events
   page.locator('#mac-mouse-start').click();page.wait_for_function('()=>document.getElementById("mac-app-message").textContent.includes("Eingabeschritte ausgeführt")',timeout=12000)
   assert [e['type'] for e in events]==['open','move'],events;assert events[-1]['x']==.5 and events[-1]['y']==.5
   page.locator('#mac-desktop').screenshot(path=str(ROOT/'artifacts/jarvis-mac-zugriff.png'));page.locator('#mac-app-close').click()
   page.goto(base+'/index.html?native_app=1');page.wait_for_function('()=>!!JarvisDesktopView&&!!JarvisBridge');assert page.locator('#focus-mode[open]').count()==0;page.screenshot(path=str(ROOT/'artifacts/jarvis-mac-main.png'));page.locator('#mac-native-core').click();page.locator('#focus-mode[open]').wait_for();page.locator('#focus-exit').click();page.wait_for_function('()=>!document.querySelector("#focus-mode[open]")');assert page.locator('#chat-input').is_visible()
   page.goto(base+'/index.html?native_app=1&desktop_core=1');page.locator('#focus-mode[open]').wait_for();assert page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")');assert page.locator('body').get_attribute('data-native-app')=='true'
   page.evaluate("JarvisDesktopView('full')");assert not page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")');page.evaluate("JarvisDesktopView('core')");assert page.locator('#focus-mode').evaluate('e=>e.classList.contains("only-core")');page.evaluate("JarvisDesktopView('main')");page.wait_for_function('()=>!document.querySelector("#focus-mode[open]")');assert page.locator('#chat-input').is_visible();assert not errors,errors;browser.close()
  print('PASS: Mac controls show actual access state, no input before review/start, real executor reports fake-driver open/wait/move completion, native default shows full Jarvis chat, core is optional, main/core/work transitions work. No physical Mac or actual mouse movement claim.')
 finally:
  app.desktop.stop();app.workshop.stop();app.office.stop();server.shutdown();server.server_close();worker.join(2)
