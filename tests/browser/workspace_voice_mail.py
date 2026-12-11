"""Real browser speech-event/mail flow; ASR, native Apple apps and TTS are fixtures."""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from backend.voice_mix import encode
from tests.test_connections import MAIL
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
FAKE_ASR=r'''window.__recognizers=[];window.SpeechRecognition=class{constructor(){window.__recognizers.push(this);this.running=false;}start(){this.running=true;setTimeout(()=>this.onstart?.(),0);}abort(){this.running=false;this.onend?.();}stop(){this.abort();}feed(text){const row=[{transcript:text}];row.isFinal=true;this.onresult?.({results:[row]});this.running=false;this.onend?.();}};'''
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.setup_gate.unlock('hehe');app.store.update_settings({'voice_enabled':True,'ai_provider':'llamacpp'});calls=[];spoken=[];models=[];mail={**MAIL,'subject':'Termin am Freitag'}
 def native(p):
  calls.append(p)
  if p['op']=='connect':return {'ok':True,'entries':[{'name':'iCloud'}]}
  if p['op']=='mail_list':return {'ok':True,'total':1,'items':[mail.copy()]}
  if p['op']=='mail_read':return {'ok':True,'item':{**mail,'text':'Bitte bestätige deinen Termin.'}}
  if p['op']=='mail_reply_target':return {'ok':True,'target':'Alice <alice@example.test>'}
  if p['op'] in {'mail_reply_send','mail_reply_draft','mail_archive'}:return {'ok':True,'message':'Apple Mail hat den Antwort-Versand angenommen.'}
  raise AssertionError(p)
 app.connections.transport=native;app.connections.connect('mail');app.natural_voice.status=Mock(return_value={'installed':True,'supported':True,'name':'Thorsten'})
 def tts(text,*args,**kwargs):spoken.append(text);return encode([0.]*3200)
 app.natural_voice.synthesize=tts
 def model(path,payload=None):
  if path=='/health':return {'status':'ok'}
  models.append(payload);return {'choices':[{'finish_reason':'stop','message':{'content':'Sir, die Nachricht bittet um eine Terminbestätigung.'}}]}
 app.llamacpp.endpoint_transport=model;app.confirmed_send.sender=Mock();server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://localhost:'+str(server.server_port)
 try:
  with patch('backend.apple_contacts.search',return_value={'contacts':[{'name':'Paul Beispiel','emails':['paul@example.test']}],'temporary':True}),sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.add_init_script(FAKE_ASR);page.route('https://**/*',lambda r:r.abort())
   def supported(route):
    value=route.fetch().json();value.update(can_configure=True,supported=True);route.fulfill(json=value)
   page.route('**/api/connections/status',supported);page.goto(base);page.wait_for_function('()=>!!JarvisWorkspace&&!!JarvisWakeWords&&!!JarvisConnections');page.wait_for_timeout(1200)
   assert page.locator('.topbar button:visible').count()<=8;assert not page.locator('#desktop-tools-menu').is_visible();assert not page.locator('.chat-empty .suggestion').first.is_visible();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   page.screenshot(path=str(root/'artifacts/jarvis-arbeitsraum-neu.png'))
   page.locator('#workspace-tools-open').click();page.get_by_label('Werkzeuge durchsuchen').fill('verbindungen');page.locator('#workspace-tools').get_by_role('button',name='Verbindungen',exact=True).wait_for();page.screenshot(path=str(root/'artifacts/jarvis-werkzeuge-neu.png'));page.locator('#workspace-tools [data-close]').click()
   page.locator('#mic-button').click();page.locator('#allow-mic').click();page.wait_for_function('()=>__recognizers.some(r=>r.running)');page.locator('#hud-settings summary').first.click();page.locator('#wake-words-enabled').check()
   def say(text):
    page.wait_for_function('()=>!JarvisBridge.interaction().busy&&JarvisBridge.interaction().mode!=="speaking"&&__recognizers.some(r=>r.running)',timeout=20000)
    page.wait_for_function('text=>{if(JarvisBridge.interaction().busy||JarvisBridge.interaction().mode==="speaking")return false;const r=__recognizers.filter(r=>r.running).at(-1);if(!r)return false;r.feed(text);return true;}',arg=text,timeout=20000)
   say('Hey Jarvis');page.wait_for_function('()=>JarvisWakeWords.armed()');say('Zeig meine Mails');panel=page.locator('#connections-dialog');panel.wait_for(state='visible');panel.get_by_text('Termin am Freitag',exact=True).wait_for()
   say('erste Mail');panel.locator('[data-detail] pre').filter(has_text='Bitte bestätige').wait_for();say('Fasse sie zusammen');panel.locator('[data-detail] pre').filter(has_text='Terminbestätigung').wait_for();assert models
   say('Antworte darauf, dass ich morgen komme');panel.get_by_role('button',name='Bestätigen und ausführen',exact=True).wait_for();assert not any(c['op']=='mail_reply_send' for c in calls)
   say('ja');page.wait_for_function('()=>!JarvisBridge.interaction().busy');assert not any(c['op']=='mail_reply_send' for c in calls)
   say('Senden bestätigen');panel.get_by_role('status').filter(has_text='Antwort-Versand angenommen').wait_for();assert sum(c['op']=='mail_reply_send' for c in calls)==1
   say('Schreib eine E-Mail an Paul, dass ich später komme');panel.get_by_role('button',name='Kontakt 1:',exact=False).wait_for();say('Kontakt eins');assert panel.get_by_label('E-Mail-Empfänger').input_value()=='paul@example.test'
   say('Betreff lautet Besprechung');assert panel.get_by_label('Mail-Betreff').input_value()=='Besprechung';say('Versand prüfen');panel.get_by_role('button',name='Senden bestätigen',exact=True).wait_for();app.confirmed_send.sender.assert_not_called();say('Senden bestätigen');page.wait_for_timeout(1500);app.confirmed_send.sender.assert_called_once();payload=app.confirmed_send.sender.call_args.args[0];assert payload['address']=='paul@example.test' and payload['text']=='ich später komme'
   page.wait_for_function('()=>JarvisBridge.interaction().mode!=="speaking"');page.screenshot(path=str(root/'artifacts/jarvis-mail-gespraech-neu.png'));assert any('ungelesene' in t for t in spoken);assert not errors,errors
   page.evaluate('JarvisConversation.stop()');panel.get_by_role('button',name='Schließen',exact=True).click()
   for width,height,layout in [(820,1180,'ipad'),(390,844,'phone')]:
    page.set_viewport_size({'width':width,'height':height});page.goto(base+'/tablet?layout='+layout);page.wait_for_function('()=>!!window.JarvisWorkspace');page.wait_for_timeout(1200);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');page.screenshot(path=str(root/('artifacts/jarvis-'+layout+'-neu.png')))
   browser.close()
  print('PASS: quieter yellow workspace, grouped searchable tools, real ASR-event wake and continuous conversation inside Mail, spoken read/summary/reply, Ja never sends, explicit confirmation sends once, named contact choice and new-mail voice flow. Apple/ASR/audio boundaries are fixtures.')
 finally:
  server.shutdown();server.server_close();worker.join(2);app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
