import json,tempfile,threading,unittest,urllib.request,urllib.error
from backend.setup_gate import SetupGate,protects
from backend.server import Application,JarvisServer

class SetupTests(unittest.TestCase):
 def test_exact_code_rate_limit_and_persistence_without_code(self):
  with tempfile.TemporaryDirectory() as folder:
   self.assertFalse(protects('POST','/api/mac-app/native-voice/stop'));now=[0];gate=SetupGate(folder,clock=lambda:now[0]);self.assertFalse(gate.status()['unlocked'])
   for value in ['HEHE','Hehe',' hehe','hehe ',None]:
    with self.assertRaises(ValueError):gate.unlock(value)
   with self.assertRaisesRegex(ValueError,'Minute'):gate.unlock('hehe')
   now[0]=61;self.assertTrue(gate.unlock('hehe')['unlocked']);self.assertTrue(SetupGate(folder).status()['unlocked']);self.assertNotIn('hehe',gate.path.read_text());self.assertEqual(gate.path.stat().st_mode&0o777,0o600)

 def test_http_gate_blocks_settings_even_when_ui_is_bypassed(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
   def call(path,body=None,method=None):
    req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers={'X-Jarvis-Token':app.token,'Content-Type':'application/json'})
    try:
     with urllib.request.urlopen(req) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
   try:
    self.assertFalse(call('/api/setup/status')[1]['unlocked']);self.assertEqual(call('/api/settings',{'voice_enabled':False},'PUT')[0],423)
    self.assertEqual(call('/api/setup/unlock',{'code':'HEHE'})[0],400);self.assertEqual(call('/api/mac-app/native-voice',{'enabled':True})[0],423)
    self.assertTrue(call('/api/setup/unlock',{'code':'hehe'})[1]['unlocked']);self.assertEqual(call('/api/settings',{'voice_enabled':False},'PUT')[0],200)
   finally:server.shutdown();server.server_close();worker.join(2);app.desktop.stop();app.workshop.stop();app.office.stop();app.studio_bridge.stop()
