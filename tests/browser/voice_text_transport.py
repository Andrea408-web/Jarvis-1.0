"""A recognized sentence reaches the real local chat endpoint unchanged.

Uses controlled browser recognition events and model responses, not a physical
microphone, real speech recognition, or a claim of local-model answer quality.
"""
import sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as folder:
    app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp','voice_enabled':False,'speech_auto_send':True})
    model=Mock(return_value={'choices':[{'finish_reason':'stop','message':{'content':'Dann leg los, Sir. Welches Thema nehmen wir?'}}]})
    app.llamacpp.endpoint_transport=model
    server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
            page=browser.new_page(viewport={'width':1440,'height':960});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.route('https://**/*',lambda r:r.abort())
            page.add_init_script('''window.recStarts=0;window.SpeechRecognition=class{start(){recStarts++;window.currentRec=this;this.onstart?.()}stop(){}abort(){}};''')
            page.goto('http://127.0.0.1:'+str(server.server_port))
            page.wait_for_function('()=>!!window.JarvisBridge&&!!window.JarvisFocus')
            page.locator('#chat-build').get_by_text('· GESPRÄCH 3',exact=True).wait_for()
            page.locator('#focus-window-launch').click();page.locator('#focus-mode').wait_for()
            page.evaluate('()=>JarvisBridge.listen()');page.locator('#mic-dialog').wait_for();page.locator('#allow-mic').click()
            page.wait_for_function('()=>recStarts===1')
            text='Ich will deinen Humor herausfordern'
            page.evaluate('''text=>{const r=window.currentRec;const final=[{transcript:text}];final.isFinal=true;r.onresult({results:[final]});r.onend();}''',text)
            page.locator('#focus-answer').get_by_text('Dann leg los, Sir. Welches Thema nehmen wir?',exact=True).wait_for()
            page.wait_for_function('()=>recStarts>=2',timeout=7000)
            assert model.call_count==1
            assert model.call_args.args[1]['messages'][-1]=={'role':'user','content':text}
            assert page.locator('#focus-mode').is_visible()
            assert not errors,errors
            page.evaluate('()=>JarvisBridge.stopListening()');page.locator('#focus-exit').click();browser.close()
            print('PASS: recognized humor challenge reaches actual /api/chat and local model payload unchanged, correct fixture reply shown, next listening turn starts in open work mode. No physical speech/model quality claim.')
    finally:
        app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
