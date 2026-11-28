"""Actual inline audio transport plus controlled provider events; no live availability claim."""
import io,math,struct,sys,tempfile,threading,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright

buf=io.BytesIO()
with wave.open(buf,'wb') as wav:
 wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
 wav.writeframes(b''.join(struct.pack('<h',int(math.sin(i*2*math.pi*440/16000)*1200)) for i in range(16000*12)))
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']);page=browser.new_page(viewport={'width':1440,'height':960});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.add_init_script("window.mediaOpenEvents=0;addEventListener('jarvis:media-open',()=>mediaOpenEvents++);window.recStarts=0;window.SpeechRecognition=class{start(){recStarts++;window.lastRec=this;this.onstart?.()}abort(){}stop(){}};")
   page.route('https://radio.example.org/**',lambda r:r.fulfill(body=buf.getvalue(),content_type='audio/wav'))
   page.route('https://stream.antenne.de/**',lambda r:r.fulfill(body=buf.getvalue(),content_type='audio/wav'))
   page.route('https://www.youtube.com/iframe_api',lambda r:r.fulfill(content_type='text/javascript',body="window.fakeYT=[];window.YT={Player:class{constructor(frame,config){this.frame=frame;this.events=config.events;fakeYT.push(this);setTimeout(()=>this.events.onReady?.({target:this}),0)}playVideo(){this.playRequested=true}pauseVideo(){this.pauseRequested=true}setVolume(v){this.volume=v}destroy(){this.destroyed=true}}};window.onYouTubeIframeAPIReady?.();"))
   page.route('https://www.youtube-nocookie.com/embed/**',lambda r:r.fulfill(content_type='text/html',body='<p>Official visible-player transport fixture</p>'))
   page.route('**/api/media/search',lambda r:r.fulfill(json={'items':[{'id':'AbC123_efGh','title':'Moon Song by Artist'},{'id':'BbC123_efGh','title':'Different song'}],'message':'Kontrollierte Treffer'}))
   page.route('**/api/media/radio',lambda r:r.fulfill(json={'items':[{'name':'Radio Gong 96.3','url':'https://radio.example.org/gong.mp3','site':'https://www.radiogong.de/'}]}))
   page.goto(base+'/index.html');page.wait_for_function('()=>!!JarvisMedia&&!!JarvisBridge&&!!JarvisFocus');assert page.evaluate("()=>JarvisMedia.request('Mach mal Musik an').action")=='radio'
   # A denied play promise must be shown as permission-needed, not playing.
   result=page.evaluate("async()=>{window.actualPlay=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){return Promise.reject(new DOMException('controlled denial','NotAllowedError'))};try{return await JarvisMedia.command('Mach mal Musik an')}finally{HTMLMediaElement.prototype.play=actualPlay}}")
   assert result['playing'] is False and 'Klick' in result['reply'];page.locator('#jarvis-media-dock').wait_for();assert page.locator('#jarvis-media').is_hidden();assert page.evaluate('mediaOpenEvents')==0
   page.locator('#mp-dock-toggle').click();page.wait_for_function("()=>!document.getElementById('mp-audio').paused&&document.getElementById('mp-audio').currentTime>.05");assert page.evaluate("document.getElementById('jarvis-media-dock').dataset.playing")=='true'
   page.locator('#focus-window-launch').click();page.locator('#focus-mode').wait_for();page.wait_for_function("()=>document.getElementById('jarvis-media-dock').parentElement.id==='focus-mode'")
   page.locator('#focus-talk').click();page.locator('#allow-mic').click();page.wait_for_function('()=>JarvisConversation.active()&&recStarts>0')
   page.evaluate("()=>JarvisBridge.sendMessage('Mach mal Musik an')");assert page.evaluate('JarvisConversation.active()');page.wait_for_function('()=>JarvisBridge.interaction().recording');assert page.locator('#jarvis-media').is_hidden();assert page.locator('#focus-mode').is_visible();assert page.evaluate('mediaOpenEvents')==0
   page.evaluate("()=>JarvisBridge.sendMessage('Musik leiser')");assert abs(page.locator('#mp-audio').evaluate('e=>e.volume')-.55)<.001
   page.evaluate("()=>JarvisBridge.sendMessage('Musik Pause')");assert page.locator('#mp-audio').evaluate('e=>e.paused')
   page.evaluate("()=>JarvisBridge.sendMessage('Musik weiter')");page.wait_for_function("()=>!document.getElementById('mp-audio').paused")
   page.evaluate("()=>JarvisBridge.sendMessage('Musik stoppen')");assert page.locator('#jarvis-media-dock').is_hidden();assert page.evaluate('JarvisConversation.active()')
   assert page.evaluate("JarvisMedia.request('Spiel Gong 96.3').query")=='Gong 96.3'
   assert page.evaluate("JarvisMedia.request('Ich möchte Moon Song hören').action")=='search';assert page.evaluate("JarvisMedia.request('Spiel Moon Song von Artist').query")=='Moon Song von Artist';assert page.evaluate("JarvisMedia.request('Spiel den Song Radio Ga Ga').action")=='search';assert page.evaluate("JarvisMedia.request('Spiel Moon Song auf Spotify').action")=='spotify-help'
   page.evaluate("()=>JarvisMedia.command('Spiel Gong 96.3')");page.wait_for_function("()=>document.getElementById('mp-dock-title').textContent==='Radio Gong 96.3'&&!document.getElementById('mp-audio').paused");assert page.locator('#jarvis-media').is_hidden();assert page.evaluate("JarvisMedia.request('Nächster Sender').query")=='Bayern 3';page.locator('#mp-station-controls').evaluate('e=>e.open=true');page.locator('#jarvis-media-dock').screenshot(path=str(Path(__file__).resolve().parents[2]/'artifacts/jarvis-sender-song-auswahl.png'))
   page.evaluate("()=>JarvisMedia.stop()")
   # One uniquely matching public result requests an official, visible embed.
   result=page.evaluate("()=>JarvisMedia.command('Spiel Moon Song')")
   assert result['playing'] is False;assert 'geladen' in result['reply'];page.locator('#mp-youtube').wait_for();assert page.locator('#jarvis-media').is_hidden();box=page.locator('#mp-youtube').bounding_box();assert box['width']>=200 and box['height']>=200
   assert page.evaluate('fakeYT.length')==1;page.evaluate('fakeYT[0].events.onStateChange({data:1})');assert page.evaluate("document.getElementById('jarvis-media-dock').dataset.playing")=='true';assert page.evaluate('mediaOpenEvents')==0
   # Multiple matching songs require a small choice list, never a radio substitute.
   page.route('**/api/media/search',lambda r:r.fulfill(json={'items':[{'id':'AbC123_efGh','title':'Moon Song live'},{'id':'BbC123_efGh','title':'Moon Song acoustic'}]}))
   page.evaluate('()=>JarvisMedia.stop()');result=page.evaluate("()=>JarvisMedia.command('Spiel Moon Song')");assert result['playing'] is False;assert page.locator('#mp-dock-results #mp-results button').count()==2;assert page.locator('#jarvis-media').is_hidden();assert page.locator('#mp-youtube').count()==0
   page.route('**/api/media/search',lambda r:r.fulfill(json={'items':[{'id':'AbC123_efGh','title':'Unrelated news report'}]}));result=page.evaluate("()=>JarvisMedia.command('Spiel Moon Song')");assert result['playing'] is False;assert page.locator('#mp-youtube').count()==0;assert page.locator('#mp-dock-results #mp-results button').count()==1
   page.route('**/api/media/search',lambda r:r.fulfill(json={'items':[{'id':'AbC123_efGh','title':'Artist - Moon Song (Official Audio)'},{'id':'BbC123_efGh','title':'Artist - Moon Song live'}]}))
   result=page.evaluate("()=>JarvisMedia.command('Spiel Moon Song von Artist')");assert result['playing'] is False;page.locator('#mp-youtube').wait_for();assert 'AbC123_efGh' in page.locator('#mp-youtube').get_attribute('src')
   result=page.evaluate("()=>JarvisMedia.command('Spotify verbinden')");assert 'Spotify-Verbindung' in result['reply'];page.locator('#jarvis-spotify-connect').wait_for();assert page.locator('#sp-client').count()==1;page.locator('#sp-close').click()
   page.evaluate('()=>JarvisMedia.stop()');page.evaluate("()=>JarvisMedia.command('Öffne Player')");page.locator('#jarvis-media').wait_for();assert page.evaluate('mediaOpenEvents')==1
   page.locator('#mp-close').click();page.locator('#focus-exit').click();assert not errors,errors;browser.close()
   print('PASS: real radio WAV playback after denied autoplay, truthful mini status, no automatic modal/media-open, Focus top-layer dock, conversation preserved, volume/pause/resume/stop, unique song official visible embed waits for actual provider state, ambiguous song choices, explicit Player still opens. Search/radio/provider events controlled; no live provider/Safari claim.')
 finally:app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
