"""Real notices/speech/follow-up UI. Only Apple Events and sound generation are fixtures."""
import sys,tempfile,threading
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from backend.voice_mix import encode
from tests.test_connections import MAIL
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp','voice_enabled':True,'connections_enabled':{'calendar':True,'mail':True,'reminders':False}});spoken=[];calls=[];mails=[dict(MAIL)];start=datetime.now().astimezone()+timedelta(minutes=8)
 def apple(p):
  calls.append(p)
  if p['op']=='calendar_list':return {'ok':True,'items':[{'title':'Privater QA Termin 847','start':start.isoformat(),'end':(start+timedelta(hours=1)).isoformat(),'calendar':'Privat','location':'Zu Hause'}]}
  if p['op']=='mail_list':return {'ok':True,'total':len(mails),'items':mails}
  raise AssertionError(p)
 app.connections.transport=apple;app.natural_voice.status=Mock(return_value={'installed':True,'supported':True,'name':'Thorsten'});app.natural_voice.synthesize=lambda text,*a,**kw:(spoken.append(text),encode([0.]*3200))[1];app.llamacpp.endpoint_transport=Mock(side_effect=AssertionError('No mail content to model'))
 server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort());page.goto(base);page.wait_for_function('()=>!!JarvisProactive&&Object.keys(JarvisBridge.getSettings()).length>0');page.locator('#workspace-tools-open').click();page.locator('#proactive-open').click();panel=page.locator('#proactive-dialog');panel.wait_for(state='visible');assert not app.proactive.config['enabled'];assert not calls
   panel.locator('[name=enabled]').check();panel.locator('[name=mail]').check();panel.locator('[name=quiet]').uncheck();panel.get_by_role('button',name='Einstellungen übernehmen',exact=True).click();gate=page.locator('#setup-code-dialog');gate.wait_for(state='visible');gate.locator('input').fill('hehe');gate.get_by_role('button',name='Einrichtung freischalten').click();gate.wait_for(state='hidden');panel.get_by_role('button',name='Einstellungen übernehmen',exact=True).click();panel.locator('[data-status]').filter(has_text='Gespeichert').wait_for();panel.get_by_role('button',name='Jetzt wirklich prüfen').click();panel.locator('[data-status]').filter(has_text='vorgemerkt').wait_for();assert not spoken;panel.evaluate('e=>e.scrollTop=0');page.screenshot(path=str(ROOT/'artifacts/jarvis-hinweise-einstellungen.png'));panel.get_by_role('button',name='Schließen',exact=True).click()
   page.evaluate('JarvisProactive.check({force:true})');page.wait_for_function('()=>document.querySelector("#proactive-notice [data-audio]")?.textContent.includes("abgespielt")');assert any('Termin' in s for s in spoken);assert not any('Privater QA Termin 847' in s for s in spoken);assert not app.proactive.queue;count=len(spoken);page.evaluate('JarvisProactive.check({force:true})');assert len(spoken)==count
   mails.insert(0,{**MAIL,'native_id':'8847','message_id':'new-private-847','subject':'Dringend vertraulich Budget 947'});app.proactive.tick(force=True);app.proactive.last_spoken=None;page.evaluate('JarvisBridge.setTaskBusy(true)');page.evaluate('JarvisProactive.check({force:true})');assert len(spoken)==count and app.proactive.queue;page.evaluate('JarvisBridge.setTaskBusy(false)');page.evaluate('window.originalInteraction=JarvisBridge.interaction;JarvisBridge.interaction=()=>({...originalInteraction(),pendingDialogue:true})');page.evaluate('JarvisProactive.check({force:true})');assert len(spoken)==count and app.proactive.queue;page.evaluate('JarvisBridge.interaction=originalInteraction');page.evaluate('JarvisProactive.check({force:true})');page.wait_for_function('()=>document.querySelector("#proactive-notice [data-audio]")?.textContent.includes("abgespielt")');assert any('Eine neue Mail' in s for s in spoken);assert not any('Budget 947' in s for s in spoken);assert not app.proactive.queue;page.screenshot(path=str(ROOT/'artifacts/jarvis-gesprochener-hinweis.png'))
   page.evaluate("JarvisBridge.sendMessage('ja')");page.locator('#connections-dialog').wait_for(state='visible');page.get_by_text('Dringend vertraulich Budget 947',exact=True).wait_for();assert app.store.history()==[];assert page.evaluate("!JSON.stringify(localStorage).includes('Budget 947')");page.evaluate("JarvisBridge.sendMessage('Hinweise aus')");page.wait_for_function('()=>!JarvisBridge.interaction().busy');assert not app.proactive.config['enabled'];assert {p['op'] for p in calls}<={'mail_list','calendar_list'};app.llamacpp.endpoint_transport.assert_not_called();assert not errors,errors;browser.close()
  print('PASS: opt-in code gate, actual metadata poll, no speech while settings/busy, existing-mail baseline, spoken calendar and new matching mail, privacy defaults, no repeated notice, Ja opens actual inbox, voice stop inside Mail, no mail bodies/model/storage. Apple and WAV boundaries are fixtures.')
 finally:server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
