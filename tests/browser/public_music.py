"""No-login Spotify cards and mode selection; controlled public search/widget sources."""
import io,math,struct,sys,tempfile,threading,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];TRACK='b'*22
buf=io.BytesIO()
with wave.open(buf,'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b''.join(struct.pack('<h',int(math.sin(i*.1)*1000)) for i in range(16000*6)))
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});app.natural_voice.synthesize=lambda *a,**k:buf.getvalue()
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];network=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:network.append(r.url))
   page.route('https://radio.example.org/**',lambda r:r.fulfill(body=buf.getvalue(),content_type='audio/wav'))
   page.route('https://open.spotify.com/embed/**',lambda r:r.fulfill(content_type='text/html',body='<html><body style="margin:0;background:#222;color:white"><button id="provider-play">Play in official widget fixture</button></body></html>'))
   page.route('**/api/media/radio',lambda r:r.fulfill(json={'items':[{'name':'Gong 96.3','url':'https://radio.example.org/gong','site':'https://www.radiogong.de/'}]}))
   page.route('**/api/media/spotify-search',lambda r:r.fulfill(json={'items':[{'id':TRACK,'title':'Moon Song - Example Artist | Spotify','url':'https://open.spotify.com/track/'+TRACK}]}))
   page.goto(base);page.wait_for_function('()=>!!JarvisMedia&&!!JarvisBridge&&!!JarvisFocus')
   result=page.evaluate("()=>JarvisMedia.command('Mach mal Musik an')");assert 'Radio' in result['reply'];assert page.locator('#spotify-connect-entry').count()==0
   page.locator('#mp-mode-radio').click();assert page.evaluate("JarvisMedia.request('Gong 96.3').action")=='station'
   page.evaluate("()=>JarvisMedia.command('Gong 96.3')");page.wait_for_function('()=>!document.getElementById("mp-audio").paused');assert page.locator('#jarvis-media').is_hidden()
   page.locator('#focus-window-launch').click();page.locator('#focus-mode').wait_for();page.locator('#mp-mode-song').click()
   assert page.evaluate("JarvisMedia.request('Moon Song von Example Artist').action")=='search'
   page.evaluate("()=>JarvisBridge.sendMessage('Moon Song von Example Artist')");page.locator('#mp-spotify').wait_for();assert TRACK in page.locator('#mp-spotify').get_attribute('src')
   assert page.locator('#mp-spotify').bounding_box()['height']==152;assert page.locator('#mp-dock-toggle').is_hidden();assert page.locator('.mp-dock-volume').is_hidden()
   page.frame_locator('#mp-spotify').locator('#provider-play').click()
   assert not any('youtube.com' in u or 'api/spotify/' in u or 'sdk.scdn.co' in u for u in network),network
   page.route('**/api/media/spotify-search',lambda r:r.fulfill(json={'items':[],'search_url':'https://open.spotify.com/search/Unknown','message':'No link found'}))
   page.evaluate("()=>JarvisBridge.sendMessage('Spiel Unknown Song')");page.locator('#mp-manual-fallback').wait_for();assert page.locator('#mp-spotify').count()==0
   assert page.locator('#mp-spotify-find').get_attribute('href').startswith('https://open.spotify.com/search/')
   page.locator('#mp-mode-radio').click();assert page.locator('#mp-manual-fallback').is_hidden();page.locator('#mp-mode-song').click()
   page.locator('#mp-dock-query').fill('https://open.spotify.com/intl-de/track/'+TRACK+'?si=share');page.locator('#mp-dock-search button').click();page.locator('#mp-spotify').wait_for()
   assert page.locator('#mp-manual-fallback').is_hidden()
   page.locator('#jarvis-media-dock').screenshot(path=str(ROOT/'artifacts/jarvis-spotify-linkkarte.png'))
   page.evaluate('()=>JarvisMedia.stop()');page.locator('#focus-exit').click();assert not errors,errors;browser.close()
   print('PASS: Radio/Song picker, bare requested names, real WAV radio, no OAuth/YouTube for songs, public Spotify card, manual not-found/link insertion and stable widget size. Provider search/widget fixtures; no live Spotify playback claim.')
 finally:app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
