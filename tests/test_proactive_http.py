import json,tempfile,threading,unittest,urllib.request,urllib.error
from types import SimpleNamespace
from backend.server import Application,JarvisServer

class ProactiveHTTP(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=Application(self.tmp.name);self.server=JarvisServer(('127.0.0.1',0),self.app);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
 def tearDown(self):
  self.server.shutdown();self.server.server_close();self.thread.join(2);self.app.office.stop();self.app.workshop.stop();self.app.studio_bridge.stop();self.tmp.cleanup()
 def call(self,path,body=None,method=None,token=True):
  req=urllib.request.Request('http://127.0.0.1:'+str(self.server.server_port)+path,method=method,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json',**({'X-Jarvis-Token':self.app.token} if token else {})})
  try:
   with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:return e.code,json.load(e)
 def test_configuration_needs_code_and_existing_connection_but_stop_does_not(self):
  c=self.app.proactive.status()['settings'];c['enabled']=True
  self.assertEqual(self.call('/api/proactive')[0],200);self.assertEqual(self.call('/api/proactive',c,'PUT',token=False)[0],401);self.assertEqual(self.call('/api/proactive',c,'PUT')[0],423)
  self.app.setup_gate.unlock('hehe');self.assertEqual(self.call('/api/proactive',c,'PUT')[0],400)
  self.app.store.update_settings({'connections_enabled':{'calendar':True,'mail':False,'reminders':False}});self.assertEqual(self.call('/api/proactive',c,'PUT')[0],200);self.app.setup_gate.path.unlink();self.assertEqual(self.call('/api/proactive/stop',{})[0],200);self.assertFalse(self.app.proactive.config['enabled'])
 def test_paired_devices_cannot_enable_or_consume_background_notices(self):
  self.app.setup_gate.unlock('hehe');self.server.device_auth=SimpleNamespace(valid=lambda cookie:True)
  self.assertFalse(self.call('/api/proactive')[1]['can_configure'])
  for path,body,method in [('/api/proactive',self.app.proactive.status()['settings'],'PUT'),('/api/proactive/next',{'client':'x'*32,'kind':'native'},'POST'),('/api/proactive/ack',{'client':'x'*32,'id':'x','result':'spoken'},'POST')]:
   self.assertEqual(self.call(path,body,method)[0],403)

if __name__=='__main__':unittest.main()
