"""Legacy optional module: real local OAuth callback/API with synthetic Spotify transport and SDK events.
No account login, protected audio decoding or live Spotify availability is claimed.
"""
import json,sys,tempfile,threading
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from backend.spotify_connect import TOKEN,API
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
TRACK='b'*22
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False});calls=[]
 def transport(method,url,headers,body=None):
  calls.append((method,url,body))
  if url==TOKEN:return {'access_token':'synthetic-access','refresh_token':'synthetic-refresh','expires_in':3600}
  if url==API+'/me':return {'id':'synthetic-user','display_name':'Testhörer','product':'premium','images':[]}
  if '/search?' in url:return {'tracks':{'items':[{'id':TRACK,'name':'Starlight','artists':[{'name':'Example Artist'}]},{'id':'c'*22,'name':'Other Song','artists':[{'name':'Other Artist'}]}]}}
  return {}
 app.spotify.transport=transport
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);context=browser.new_context(viewport={'width':1440,'height':1000});page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   def authorize(route):
    query=parse_qs(urlsplit(route.request.url).query)
    assert query['code_challenge_method']==['S256'];assert 'client_secret' not in query
    route.fulfill(status=302,headers={'Location':query['redirect_uri'][0]+'?'+urlencode({'code':'synthetic-code','state':query['state'][0]})})
   context.route('https://accounts.spotify.com/authorize?**',authorize)
   context.route('https://sdk.scdn.co/spotify-player.js',lambda r:r.fulfill(content_type='text/javascript',body='''window.fakeSpotify={players:[],activations:0};window.Spotify={Player:class{constructor(options){this.options=options;this.events={};this.volume=options.volume;fakeSpotify.players.push(this)}addListener(name,fn){this.events[name]=fn}connect(){this.options.getOAuthToken(token=>{fakeSpotify.hadToken=!!token;setTimeout(()=>this.events.ready?.({device_id:'test-device-123456'}),0)});return Promise.resolve(true)}activateElement(){fakeSpotify.activations++;return Promise.resolve()}disconnect(){this.disconnected=true}pause(){this.events.player_state_changed?.({paused:true,track_window:{current_track:{name:'Starlight',artists:[{name:'Example Artist'}]}}});return Promise.resolve()}resume(){this.events.player_state_changed?.({paused:false,track_window:{current_track:{name:'Starlight',artists:[{name:'Example Artist'}]}}});return Promise.resolve()}seek(){return Promise.resolve()}setVolume(value){this.volume=value;return Promise.resolve()}}};window.onSpotifyWebPlaybackSDKReady?.();'''))
   page.goto(base);page.wait_for_function('()=>!!JarvisMedia&&!!JarvisBridge&&!!JarvisFocus')
   page.evaluate("async()=>{window.legacySpotify=await import('/spotify-connect.js');await legacySpotify.openSpotify()}");page.locator('#jarvis-spotify-connect').wait_for()
   assert page.locator('#sp-redirect').input_value()==base+'/api/spotify/callback'
   page.locator('#sp-client').fill('a'*32)
   with page.expect_popup():page.locator('#sp-login').click()
   page.locator('#sp-name').get_by_text('Testhörer',exact=True).wait_for(timeout=15000)
   page.wait_for_function('()=>window.fakeSpotify?.hadToken&&document.getElementById("sp-status").textContent.includes("bereit")')
   assert page.locator('#sp-product').inner_text()=='Spotify Premium'
   page.screenshot(path=str(ROOT/'artifacts/jarvis-spotify-profil.png'))
   page.locator('#sp-activate').click();page.wait_for_function('()=>!document.getElementById("jarvis-spotify-connect").open')
   assert page.evaluate('fakeSpotify.activations')==1
   result=page.evaluate("()=>legacySpotify.spotifyCommand({action:'search',query:'Starlight von Example Artist'})")
   assert result['playing'] is False
   play=[c for c in calls if c[0]=='PUT' and '/me/player/play?' in c[1]]
   assert play and play[-1][2]=={'uris':['spotify:track:'+TRACK]}
   page.locator('#jarvis-spotify-now').wait_for();assert page.locator('#sp-now-toggle').inner_text()=='Weiter'
   page.evaluate("()=>fakeSpotify.players[0].events.player_state_changed({paused:false,track_window:{current_track:{name:'Starlight',artists:[{name:'Example Artist'}]}}})")
   assert page.locator('#sp-now-toggle').inner_text()=='Pause'
   page.locator('#focus-window-launch').click();page.locator('#focus-mode').wait_for();page.wait_for_function('()=>document.getElementById("jarvis-spotify-now").parentElement.id==="focus-mode"')
   page.evaluate("()=>legacySpotify.spotifyCommand({action:'search',query:'Starlight von Example Artist'})")
   assert len([c for c in calls if c[0]=='PUT'])==2
   page.evaluate("()=>legacySpotify.spotifyCommand({action:'pause'})");assert page.locator('#sp-now-toggle').inner_text()=='Weiter'
   page.evaluate("()=>legacySpotify.spotifyCommand({action:'resume'})");assert page.locator('#sp-now-toggle').inner_text()=='Pause'
   page.evaluate("()=>legacySpotify.spotifyCommand({action:'volume',value:.55})");assert abs(page.evaluate('fakeSpotify.players[0].volume')-.55)<.001
   before=len([c for c in calls if '/search?' in c[1]]);page.route('**/api/media/search',lambda r:r.fulfill(json={'items':[],'message':'Kontrollierte YouTube-Suche'}));page.evaluate("()=>JarvisMedia.command('Spiel einen Song auf YouTube')");assert len([c for c in calls if '/search?' in c[1]])==before
   page.evaluate('()=>legacySpotify.openSpotify()');page.locator('#jarvis-spotify-connect').wait_for()
   page.locator('#sp-disconnect').click();page.wait_for_function('()=>!JarvisSpotify.connected()')
   assert page.locator('#jarvis-spotify-now').is_hidden();assert page.evaluate('fakeSpotify.players[0].disconnected')
   assert not app.spotify.sessions
   assert not page.evaluate("Object.keys(localStorage).some(key=>/spotify/i.test(key))")
   assert 'synthetic-access' not in page.content();assert 'synthetic-refresh' not in page.content()
   page.locator('#sp-close').click();page.locator('#focus-exit').click();assert not errors,errors
   browser.close();print('PASS: real PKCE callback/state, sanitized profile, official SDK protocol, gesture activation, exact track/device request, playback waits for SDK state, direct legacy module in Focus, pause/resume/volume and disconnect; synthetic account and SDK, no live Spotify/audio claim.')
 finally:app.spotify.disconnect('127.0.0.1|');app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
