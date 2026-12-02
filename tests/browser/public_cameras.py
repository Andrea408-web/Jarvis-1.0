"""Real globe + selected iframe, external operator response is a fixture only."""
import json,sys,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer,Handler,FRONTEND
from backend.public_cameras import catalogue
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
class CameraHandler(Handler):
 def _dispatch(self):
  path=self.path.split('?')[0]
  if path=='/api/public-cameras':return self._json(catalogue())
  if path in {'/public-cameras.js','/public-cameras.css','/public-cameras.json'}:
   data=(FRONTEND/path[1:]).read_bytes();self._headers(200,'text/javascript' if path.endswith('.js')else'text/css' if path.endswith('.css')else'application/json',len(data));return self.wfile.write(data)
  return super()._dispatch()
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});server=JarvisServer(('127.0.0.1',0),app);server.RequestHandlerClass=CameraHandler
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1360,'height':1000},reduced_motion='reduce');errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def route_external(route):
    external.append(route.request.url);route.fulfill(status=200,content_type='text/html',body='<html><body>Controlled operator page, no real live feed</body></html>')
   page.route('https://**/*',route_external);page.goto(base);page.wait_for_function('()=>!!JarvisBridge&&Object.keys(JarvisBridge.getSettings()).length>0');
   if not page.evaluate('!!window.JarvisPublicCameras'):page.add_script_tag(url=base+'/public-cameras.js')
   page.locator('#public-camera-open').click();page.locator('#public-camera-globe[data-loaded=true]').wait_for()
   assert page.locator('#public-camera-list [data-camera-id]').count()==7;assert not external;assert not page.locator('#public-camera-frame').count();page.locator('#public-cameras').screenshot(path=str(ROOT/'artifacts/jarvis-public-cameras.png'))
   page.locator('#public-camera-country').select_option('DE');assert page.locator('#public-camera-list [data-camera-id]').count()==3
   page.locator('[data-camera-id=zugspitze]').click();page.locator('#public-camera-frame').wait_for();page.wait_for_function('()=>document.getElementById("public-camera-frame").contentWindow!==null');assert page.locator('#public-camera-frame').get_attribute('src')=='https://zugspitze.panomax.com/';center=[float(x) for x in page.locator('#public-camera-globe').get_attribute('data-center').split(',')];assert abs(center[0]-10.985)<.02 and abs(center[1]-47.421)<.02;assert page.locator('#public-camera-source').get_attribute('href')=='https://zugspitze.panomax.com/'
   page.locator('#public-camera-failed').click();page.locator('#public-camera-frame').wait_for(state='detached');assert 'Kein Livebild bestätigt' in page.locator('#public-camera-status').inner_text()
   page.set_viewport_size({'width':390,'height':844});assert page.locator('#public-cameras').evaluate('e=>e.scrollWidth<=e.clientWidth+1');page.locator('#public-cameras header button').click();assert not page.locator('#public-camera-frame').count()
   result=page.evaluate('async()=>await JarvisPublicCameras.command("Zeig öffentliche Kameras in London")');assert 'Kamerakarte' in result['reply'];assert page.locator('#public-camera-title').inner_text()=='London · Abbey Road';assert page.locator('#public-camera-country').input_value()=='GB';assert page.evaluate('JarvisPublicCameras.request("Schalte meine Kamera an")')is False
   page.set_viewport_size({'width':1360,'height':1000});page.locator('#public-cameras header button').click();page.locator('#public-camera-frame').wait_for(state='detached');assert not errors,errors
   # Standalone device shell has no JarvisBridge; public cached data is sufficient for map selection.
   mobile=browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');mobile.route('**/api/session',lambda r:r.abort());mobile.route('https://**/*',route_external);mobile.goto(base+'/tablet?layout=phone');mobile.wait_for_function('()=>window.JarvisDeviceShellReady');
   if not mobile.evaluate('!!window.JarvisGlobe'):mobile.add_script_tag(url=base+'/globe.js')
   if not mobile.evaluate('!!window.JarvisPublicCameras'):mobile.add_script_tag(url=base+'/public-cameras.js')
   mobile.locator('#public-camera-open').click();mobile.locator('#public-camera-globe[data-loaded=true]').wait_for();assert mobile.locator('#public-camera-list [data-camera-id]').count()==7;assert not mobile.evaluate('!!window.JarvisBridge');mobile.locator('#public-cameras header button').click();browser.close()
  print('PASS: local globe, 7 curated sources, no operator request until selection, DE filtering, camera focus, embedded fixture, explicit missing-picture state, responsive layout, voice command opening, iframe cleanup and standalone device static-catalogue fallback. No real webcam availability claim.')
 finally:
  app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
