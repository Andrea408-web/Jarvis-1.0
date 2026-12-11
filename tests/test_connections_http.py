import json,tempfile,threading,unittest,urllib.request,urllib.error
from types import SimpleNamespace
from unittest.mock import Mock
from backend.server import Application,JarvisServer

class ConnectionsHTTP(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=Application(self.tmp.name);self.app.setup_gate.unlock('hehe');self.app.connections.transport=Mock(return_value={'ok':True,'entries':[{'name':'iCloud'}]});self.server=JarvisServer(('127.0.0.1',0),self.app);self.worker=threading.Thread(target=self.server.serve_forever,daemon=True);self.worker.start();self.base='http://127.0.0.1:'+str(self.server.server_port)
 def tearDown(self):
  self.server.shutdown();self.server.server_close();self.worker.join(2);self.app.dual_assistants.stop();self.app.office.stop();self.app.workshop.stop();self.app.studio_bridge.stop();self.tmp.cleanup()
 def call(self,path,body=None,method=None,token=True):
  req=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers={'Content-Type':'application/json',**({'X-Jarvis-Token':self.app.token} if token else {})})
  try:
   with urllib.request.urlopen(req,timeout=10) as response:return response.status,json.load(response)
  except urllib.error.HTTPError as error:return error.code,json.load(error)
 def test_no_setup_app_access_via_get_or_unauthorized_mutation(self):
  self.assertEqual(self.call('/api/connections/status')[0],200);self.app.connections.transport.assert_not_called()
  self.assertEqual(self.call('/api/connections/connect',{'service':'mail'},token=False)[0],401);self.app.connections.transport.assert_not_called()
  self.assertEqual(self.call('/api/connections/connect',{'service':'mail','password':'secret'})[0],400);self.app.connections.transport.assert_not_called()
 def test_settings_cannot_bypass_connection_confirmation(self):
  status,_=self.call('/api/settings',{'connections_enabled':{'mail':True,'calendar':True,'reminders':True}},method='PUT');self.assertEqual(status,400);self.assertFalse(self.app.store.settings()['connections_enabled']['mail'])
 def test_read_requires_enabled_service_and_connect_is_explicit(self):
  self.assertEqual(self.call('/api/connections/list',{'service':'mail'})[0],400);self.app.connections.transport.assert_not_called()
  status,data=self.call('/api/connections/connect',{'service':'mail'});self.assertEqual(status,200);self.assertTrue(self.app.store.settings()['connections_enabled']['mail']);self.app.connections.transport.assert_called_once_with({'service':'mail','op':'connect'})
 def test_model_tool_can_only_see_flags_not_personal_mail(self):
  value=self.app.assistant_tools.execute('connections_status',{},'local');self.assertEqual(value['view'],'connections');self.assertFalse(any(x['enabled'] for x in value['services']));self.app.connections.transport.assert_not_called()
 def test_paired_device_cannot_grant_new_personal_access(self):
  # The same guard as the paired HTTPS listener; request authentication is
  # tested above on the normal listener. No Apple operation may pass this gate.
  self.server.device_auth=SimpleNamespace(valid=lambda cookie:True)
  status,_=self.call('/api/connections/connect',{'service':'mail'});self.assertIn(status,(401,403));self.app.connections.transport.assert_not_called()
