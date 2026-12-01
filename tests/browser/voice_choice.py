"""Explicit optional provider selection; synthetic keys/audio, no real provider requests."""
import io,math,os,struct,subprocess,sys,tempfile,threading,wave
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{'ELEVENLABS_API_KEY':''}):
 wavepath=Path(folder)/'sample.wav'
 with wave.open(str(wavepath),'wb') as wav:
  wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(b''.join(struct.pack('<h',int(math.sin(i*.1)*1200)) for i in range(16000*3)))
 mp3path=Path(folder)/'sample.mp3';subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(wavepath),str(mp3path)],check=True)
 app=Application(folder);app.store.update_settings({'voice_enabled':False});app.natural_voice.synthesize=Mock(return_value=wavepath.read_bytes());app.voice.transport=Mock(return_value=mp3path.read_bytes())
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':1280,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto(base);page.wait_for_function('()=>!!JarvisBridge&&!!JarvisVoice');page.locator('#settings-top').click();page.locator('#voice-choice-id').fill('public_fixture_voice');page.locator('#voice-choice-test').click();page.locator('#voice-choice-status').get_by_text('ausdrücklich freigeben',exact=False).wait_for();app.voice.transport.assert_not_called();assert app.store.settings()['voice_engine']=='natural'
   page.locator('[name=elevenlabs_enabled]').check();page.locator('#voice-choice-test').click();page.locator('#voice-choice-status').get_by_text('API-Schlüssel',exact=False).wait_for();app.voice.transport.assert_not_called();assert app.store.settings()['voice_engine']=='natural'
   os.environ['ELEVENLABS_API_KEY']='synthetic-test-key';page.locator('#voice-choice-activate').click();page.wait_for_function('()=>JarvisBridge.getSettings().voice_engine==="elevenlabs"');app.voice.transport.assert_not_called();page.wait_for_function('()=>!document.getElementById("voice-choice-activate").disabled');assert 'keine Hörprobe angefordert' in page.locator('#voice-choice-status').inner_text()
   with page.expect_response(lambda r:r.url.endswith('/api/voice')):page.locator('#voice-choice-test').click()
   page.wait_for_function('()=>!!document.getElementById("jarvis-audio-player")&&document.getElementById("jarvis-audio-player").src.startsWith("blob:")&&!document.getElementById("jarvis-audio-player").paused');app.voice.transport.assert_called_once();assert app.voice.transport.call_args.args[1]['text'].startswith('Zu Ihren Diensten')
   assert page.evaluate('async()=>(await fetch(document.getElementById("jarvis-audio-player").src)).headers.get("Content-Type")')=='audio/mpeg'
   page.reload();page.wait_for_function('()=>!!JarvisBridge&&JarvisBridge.getSettings().voice_engine==="elevenlabs"');page.locator('#settings-top').click();assert page.locator('#voice-engine').input_value()=='elevenlabs';assert page.locator('#voice-choice-id').input_value()=='public_fixture_voice'
   page.evaluate('()=>JarvisBridge.openVoiceProfiles()')
   with page.expect_response(lambda r:r.url.endswith('/api/voice')):page.locator('.voice-preset-card[data-preset=clear]').click()
   assert app.store.settings()['voice_engine']=='elevenlabs';assert app.store.settings()['elevenlabs_enabled'];app.natural_voice.synthesize.assert_not_called()
   page.evaluate('()=>{JarvisBridge.stopAudio();document.getElementById("voice-dialog").close();}')
   # The mini-window/device route must use the same selected voice, without a Thorsten fallback.
   mime=page.evaluate("async()=>{const b=await JarvisBridge.api('/api/speech',{method:'POST',body:JSON.stringify({text:'Mini-Fenster'})});return b.type;}")
   assert mime=='audio/mpeg';assert app.voice.transport.call_count==3;app.natural_voice.synthesize.assert_not_called()
   from backend.providers import ProviderError
   app.voice.transport.side_effect=ProviderError('Fixture provider unavailable',503)
   failure=page.evaluate("async()=>{try{await JarvisBridge.api('/api/speech',{method:'POST',body:JSON.stringify({text:'Kein Rückfall'})});return '';}catch(e){return e.message;}}")
   assert 'Fixture provider unavailable' in failure;app.natural_voice.synthesize.assert_not_called();app.voice.transport.side_effect=None
   page.locator('#voice-choice-thorsten').click();page.wait_for_function('()=>JarvisBridge.getSettings().voice_engine==="natural"');assert not app.store.settings()['elevenlabs_enabled'];app.natural_voice.synthesize.assert_called_once();assert app.voice.transport.call_count==4;assert not errors,errors;browser.close()
  print('PASS: ID activation without dropdown, explicit checkbox/key, no audio on activation, MP3 preview, reload/preset persistence, selected mini/device route, provider error without Thorsten fallback, explicit return to local WAV. Synthetic provider only.')
 finally:
  app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
