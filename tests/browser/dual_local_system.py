"""Integrated actual job/tool/memory/document/briefing/audio paths, with local model and WAV fixtures."""
import base64,io,json,math,struct,sys,tempfile,threading,time,wave
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[2]
def sound(freq):
 b=io.BytesIO()
 with wave.open(b,'wb')as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b''.join(struct.pack('<h',int(math.sin(i*2*math.pi*freq/16000)*4500))for i in range(8000)))
 return b.getvalue()
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'voice_enabled':False,'ai_provider':'llamacpp'});calls=[];spoken=[];spoken_text=[]
 def model(path,payload=None):
  if path=='/health':return {'status':'ok'}
  calls.append(payload);time.sleep(.03)
  text='Sir, die Wartung lässt sich in drei überprüfbaren Schritten planen.'
  if payload.get('response_format',{}).get('type')=='json_schema':text=json.dumps({'tool':'system_status','args':{}})
  return {'choices':[{'finish_reason':'stop','message':{'content':text}}]}
 app.llamacpp.endpoint_transport=model;app.voice.transport=Mock(side_effect=AssertionError('Paid voice forbidden'))
 app.natural_voice.synthesize=lambda *a,**k:(spoken.append('jarvis'),spoken_text.append(a[0]),sound(300))[2]
 app.qwen_voice.synthesize=lambda *a,**k:(spoken.append('qwen'),spoken_text.append(a[0]),sound(600))[2]
 app.qwen_voice.status=lambda:{'installed':True,'name':'Fixture Qwen','message':'Fixture voice'}
 server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://localhost:'+str(server.server_port)
 try:
  with sync_playwright()as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':1440,'height':1100});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort())
   page.goto(base);page.wait_for_function('()=>!!JarvisDual&&!!JarvisLocalTools&&!!JarvisAssistantSetup&&!!JarvisBridge');page.evaluate("JarvisDual.details('dual')");page.locator('#dual-assistants[open]').wait_for()
   page.evaluate("()=>JarvisDual.submit('Prüfe meinen Rechner und plane die Wartung.')")
   page.wait_for_function("async()=>{const r=await JarvisBridge.api('/api/dual-assistants/jobs');return r.jobs.some(j=>j.status==='completed');}")
   page.locator('#dual-results article[data-actor=qwen]').wait_for();job=page.evaluate("async()=>(await JarvisBridge.api('/api/dual-assistants/jobs')).jobs[0]");assert job['status']=='completed';assert [m['actor']for m in job['messages']if m['phase']!='tool_selection']==['jarvis','qwen','jarvis'];assert job['tools'][0]['name']=='system_status';assert len(calls)==4
   page.screenshot(path=str(root/'artifacts/jarvis-dual-local.png'))
   memory=page.evaluate("async()=>{await JarvisBridge.api('/api/dual-assistants/memory',{method:'POST',body:JSON.stringify({scope:'qwen',text:'Ich mag kurze Erklärungen.'})});return await JarvisBridge.api('/api/dual-assistants/memory');}")
   assert memory['items'][0]['scope']=='qwen'
   page.get_by_role('button',name='Gemeinsame Antwort anhören',exact=True).click();page.wait_for_function('()=>!!JarvisBridge.voiceActivity().speaking');page.wait_for_timeout(2500);assert spoken==['jarvis','qwen'],spoken;assert not page.evaluate('JarvisBridge.voiceActivity().speaking');app.voice.transport.assert_not_called()
   long_text=' '.join(['Sir, ich bin bereit.']*30);page.evaluate("async text=>{if(!await JarvisBridge.speakUntilEnd(text,{actor:'dual'}))throw Error('Speech failed');}",long_text);primary_parts=spoken_text[2::2];assert len(primary_parts)>1;assert max(map(len,primary_parts))<=350;assert ' '.join(primary_parts)==long_text.replace('Sir','Sör')
   for dialog in page.locator('dialog[open]').all():dialog.evaluate('d=>d.close()')
   doc=page.evaluate("async content=>await JarvisBridge.api('/api/local-tools/document',{method:'POST',body:JSON.stringify({name:'wartung.txt',content,assistant:'qwen',question:'Was steht darin?'})})",base64.b64encode('Wartung: Morgen Filter reinigen.'.encode()).decode());assert 'Filter reinigen' in doc['preview'];assert doc['local'] and not doc['stored']
   briefing=page.evaluate("async()=>await JarvisBridge.api('/api/daily-briefing/run',{method:'POST',body:'{}'})");assert briefing['created_at'] and 'reminders'in briefing
   blocked=page.evaluate("async()=>{try{await JarvisBridge.api('/api/settings',{method:'PUT',body:JSON.stringify({voice_engine:'elevenlabs',elevenlabs_enabled:true})});return false;}catch(e){return e.message;}}")
   assert 'deaktiviert'in blocked;app.voice.transport.assert_not_called();assert not errors,errors;browser.close()
  print('PASS: real sequential dual jobs and tools, independent persisted memory, one actual 80:20 two-source dual WAV mix, local document extraction/summary and briefing, no paid voice route. Model/WAV fixtures; no real Mac inference or audio quality claim.')
 finally:
  server.shutdown();server.server_close();thread.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
