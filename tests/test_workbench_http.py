"""Real HTTP chat/job ownership and deletion around a controlled local design."""
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import Mock
from backend.server import Application, JarvisServer

class WorkbenchHTTPTests(unittest.TestCase):
 def test_chat_owner_matches_status_and_clear_invalidates_model(self):
  raw={'title':'Leuchtring mit Sockel','parts':[
   {'name':'Sockel','shape':'cylinder','size':[120,8,120],'position':[0,4,0],'material':'plastic'},
   {'name':'LED-Ring','shape':'torus','size':[100,100,8],'position':[0,65,0],'material':'light'}],
   'steps':['Sockel als Pappmuster prüfen.','Ring nur als Platzhalter über dem Sockel anordnen.'],
   'features':['Getrennte Teile zeigen den Platzbedarf.'],'explanation':'Ein ungeprüfter Lampenentwurf.'}
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'})
   app.code_room._generate=Mock(return_value=json.dumps(raw))
   server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   def post(path,body,cookie='session-a',token=True):
    headers={'Content-Type':'application/json','Cookie':cookie}
    if token:headers['X-Jarvis-Token']=app.token
    request=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+path,data=json.dumps(body).encode(),headers=headers)
    try:
     with urllib.request.urlopen(request,timeout=8) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:
     with e:return e.code,json.load(e)
   try:
    code,data=post('/api/chat',{'text':'Mach mir eine 3D-Anleitung für eine Tischlampe'})
    self.assertEqual(code,200,data);self.assertEqual(data['view'],'workbench');key=data['workbench']['id']
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
     code,model=post('/api/workbench/jobs/status',{'id':key})
     self.assertEqual(code,200,model)
     if model['state']!='running':break
     time.sleep(.01)
    self.assertEqual(model['state'],'ready',model)
    self.assertEqual(len(model['parts']),2);self.assertTrue(model['guide']['steps'])
    self.assertEqual(post('/api/workbench/jobs/status',{'id':key},cookie='session-b')[0],400)
    self.assertEqual(post('/api/workbench/jobs/status',{'id':key},token=False)[0],401)
    self.assertEqual(post('/api/chat',{'text':'Chat löschen'})[0],200)
    self.assertEqual(post('/api/workbench/jobs/status',{'id':key})[0],400)
    app.code_room._generate.assert_called_once()
   finally:
    app.workbench.clear();app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
