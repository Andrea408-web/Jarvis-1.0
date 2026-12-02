"""The active app must never call a paid voice provider; actor-specific local routing."""
import io,math,struct,sys,tempfile,threading,wave
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
def tone(freq):
 b=io.BytesIO()
 with wave.open(b,'wb')as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b''.join(struct.pack('<h',int(math.sin(i*freq/16000)*4000))for i in range(8000)))
 return b.getvalue()
with tempfile.TemporaryDirectory()as d:
 app=Application(d);app.store.update_settings({'voice_enabled':False});app.natural_voice.synthesize=Mock(return_value=tone(300));app.qwen_voice.synthesize=Mock(return_value=tone(600));app.voice.transport=Mock(side_effect=AssertionError('Paid voice forbidden'))
 server=JarvisServer(('127.0.0.1',0),app);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 try:
  with sync_playwright()as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page();page.goto('http://localhost:'+str(server.server_port));page.wait_for_function('()=>!!JarvisVoice&&!!JarvisBridge')
   assert page.evaluate("async()=>await JarvisBridge.speakUntilEnd('Sir, Jarvis ist bereit.',{force:true,actor:'jarvis'})")
   app.natural_voice.synthesize.assert_called_once();app.qwen_voice.synthesize.assert_not_called()
   assert page.evaluate("async()=>await JarvisBridge.speakUntilEnd('Sir, Qwen ist bereit.',{force:true,actor:'qwen'})")
   app.qwen_voice.synthesize.assert_called_once();app.voice.transport.assert_not_called();assert app.store.settings()['voice_engine']=='natural';browser.close()
  print('PASS: two actor-specific local WAV routes, real browser playback completion, no paid voice calls. Synthetic audio, not a subjective voice-quality test.')
 finally:server.shutdown();server.server_close();t.join(2);app.desktop.stop();app.office.stop();app.studio_bridge.stop()
