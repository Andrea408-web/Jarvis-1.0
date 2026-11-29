"""Actual build chat/job pipeline with short spoken answers and controlled model data."""
import json,sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
lamp={'title':'Tischleuchte','parts':[{'name':'Sockel','shape':'cylinder','size':[100,10,100],'position':[0,5,0],'material':'wood'},{'name':'Lichtmodul','shape':'torus','size':[80,80,6],'position':[0,100,0],'material':'light'}],'steps':['Sockel als Muster prüfen.','Lichtmodul unbetrieben über dem Sockel ausrichten.'],'features':['Getrennte Konzeptteile.']}
holder={'title':'Schraubendreherständer','parts':[{'name':'Grundplatte','shape':'box','size':[140,10,60],'position':[0,5,0],'material':'wood'},{'name':'Aufnahme','shape':'cylinder','size':[35,55,35],'position':[0,37,0],'material':'wood'}],'steps':['Grundplatte als Muster anlegen.','Aufnahme und Freiraum für Schraubendreher vergleichen.'],'features':['Platzbedarf als Konzept.']}
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'speech_auto_send':True,'ai_provider':'llamacpp'})
 model=Mock(side_effect=[json.dumps({'questions':['Soll es eine Tischlampe oder Wandlampe werden?']}),json.dumps(lamp),json.dumps({'questions':['Für welches Werkzeug soll der Ständer sein?']}),json.dumps(holder)])
 app.code_room._generate=model;app.llamacpp.chat=Mock(side_effect=AssertionError('Short answer lost into text chat'))
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.add_init_script('window.recStarts=0;window.SpeechRecognition=class{start(){recStarts++;window.currentRec=this;this.onstart?.()}stop(){}abort(){}};')
   page.goto(base+'/index.html');page.wait_for_function('()=>!!window.JarvisBridge&&!!window.JarvisFocus');page.evaluate('()=>JarvisBridge.listen()');page.locator('#allow-mic').click();page.wait_for_function('()=>recStarts===1')
   page.evaluate('''text=>{const r=currentRec,row=[{transcript:text}];row.isFinal=true;r.onresult({results:[row]});r.onend();}''','Mach mir ein 3D-Modell einer Leuchte')
   page.locator('#focus-answer').get_by_text('Soll es eine Tischlampe oder Wandlampe werden?',exact=True).wait_for();page.wait_for_function('()=>recStarts>=2')
   page.evaluate('''()=>{const r=currentRec,row=[{transcript:'Tischlampe'}];row.isFinal=true;r.onresult({results:[row]});r.onend();}''')
   page.locator('.workbench-title').get_by_text('Tischleuchte',exact=True).wait_for();page.wait_for_function('()=>document.querySelector("#focus-workbench canvas")?.dataset.renderedParts==="2"');assert model.call_count==2
   request=model.call_args.args[1][-1]['content'];assert 'Tischlampe' in request and 'Leuchte' in request and 'Wandlampe' in request
   page.evaluate("()=>JarvisBridge.sendMessage('Baue mir einen Werkzeugständer')");page.locator('#focus-answer').get_by_text('Für welches Werkzeug soll der Ständer sein?',exact=True).wait_for()
   page.evaluate("()=>JarvisBridge.sendMessage('Schraubendreher')");page.locator('.workbench-title').get_by_text('Schraubendreherständer',exact=True).wait_for();assert model.call_count==4
   request=model.call_args.args[1][-1]['content'];assert 'Werkzeugständer' in request and 'Schraubendreher' in request and 'Für welches Werkzeug' in request
   assert page.locator('.workbench-guide').is_visible();app.llamacpp.chat.assert_not_called();assert not errors,errors;browser.close()
  print('PASS: actual build pipeline uses short spoken lamp-type reply and non-lamp tool reply; original goal and question/answer retained, real fixture geometry/guide displayed, no repeated local question or text-chat fallback. No real model-quality claim.')
 finally:
  app.workbench.clear();app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
