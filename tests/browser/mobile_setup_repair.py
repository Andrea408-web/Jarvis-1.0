"""Real Android-sized browser, delayed reply, configuration code and local dial UI."""
import sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.server import Application,JarvisServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as folder:
 app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'});server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':390,'height':844},user_agent='Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36',is_mobile=True,has_touch=True);errors=[];payloads=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://**/*',lambda r:r.abort());page.goto(base+'/');page.wait_for_function('()=>window.JarvisDeviceShellReady');assert page.locator('[data-device-app]').count()==1
   for width in [320,390,430]:
    page.set_viewport_size({'width':width,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1');assert page.locator('.view:visible').count()==1;page.locator('.rail [data-view=notes]').click();assert page.locator('.view:visible').count()==1;page.locator('.rail [data-view=chat]').click()
   page.locator('#setup-code-open').click();code=page.locator('#setup-code-dialog');code.wait_for(state='visible');code.locator('input').fill('HEHE');code.get_by_role('button',name='Einrichtung freischalten').click();code.get_by_role('status').filter(has_text='stimmt nicht').wait_for();assert not app.setup_gate.status()['unlocked'];code.locator('input').fill('hehe');code.get_by_role('button',name='Einrichtung freischalten').click();code.wait_for(state='hidden');assert app.setup_gate.status()['unlocked'];assert code.locator('input').input_value()=='';assert page.evaluate("!JSON.stringify(localStorage).includes('hehe')")
   page.locator('#device-voice').uncheck()
   def delayed(route):
    payloads.append(route.request.post_data_json)
    if len(payloads)==1:time.sleep(10.5)
    route.fulfill(json={'reply':'Eine LED leuchtet, wenn Strom in der richtigen Richtung fließt.' if len(payloads)==1 else 'Eine LED ist eine kleine stromsparende Lampe.'})
   page.route('**/api/device-ai/chat',delayed);field=page.locator('#device-chat-input');field.fill('Erkläre mir eine LED');page.locator('#chat-send').click();page.get_by_text('Eine LED leuchtet, wenn Strom in der richtigen Richtung fließt.',exact=True).wait_for(timeout=20000);assert payloads[0]['history']==[]
   field.fill('Erkläre das einfacher');page.locator('#chat-send').click();page.get_by_text('Eine LED ist eine kleine stromsparende Lampe.',exact=True).wait_for();page.wait_for_function("()=>{const e=document.getElementById('device-messages');return e.scrollTop+e.clientHeight>=e.scrollHeight-2;}");assert [x['role'] for x in payloads[1]['history']]==['user','assistant'];assert all(x['content']!='Erkläre das einfacher' for x in payloads[1]['history'])
   request=page.evaluate("JarvisCalls.request('Hey Qwen, ruf bitte +49 170 1234567 an')");assert request['number']=='+491701234567';page.evaluate('options=>JarvisCalls.open(options)',request);page.locator('#phone-prepare').click();link=page.locator('#phone-native');link.wait_for();assert link.get_attribute('href')=='tel:+491701234567';assert page.locator('#phone-calls input[type=tel]').count()==1;assert page.locator('#phone-calls').evaluate('e=>e.scrollWidth<=e.clientWidth+1');page.locator('#phone-close').click();assert page.locator('#phone-number').input_value()==''
   assert page.locator('#device-messages').evaluate("e=>getComputedStyle(e).overflowY==='auto'&&e.getBoundingClientRect().bottom<=document.getElementById('device-speech-bar').getBoundingClientRect().top");page.set_viewport_size({'width':390,'height':844});page.evaluate('scrollTo(0,0)');page.screenshot(path=str(ROOT/'artifacts/jarvis-handy-repariert.png'));assert not errors,errors;browser.close()
  print('PASS: Android root selects phone shell; 320–430px layouts and hidden views are stable; exact setup code checked and cleared; 10.5-second reply survives; follow-up history has no duplicate current request; Qwen voice-number intent opens confirmed local tel handoff. No actual carrier call or physical phone test.')
 finally:server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
