"""New photo endpoint retains session protection and private-LAN pairing."""
import base64,json,tempfile,threading,unittest,urllib.request,urllib.error
from unittest.mock import patch
from backend.server import Application,JarvisServer
from backend.mobile import DeviceAuth
class PhoneDisplayHTTPTests(unittest.TestCase):
 def test_photo_scan_requires_session_and_device_cookie_and_redacts_raw_ocr(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);server=JarvisServer(('127.0.0.1',0),app);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start();base='http://127.0.0.1:'+str(server.server_port)
   def request(path='/api/phone-display/scan',token=True,cookie='',post=True):
    headers={'Content-Type':'application/json'}
    if token:headers['X-Jarvis-Token']=app.token
    if cookie:headers['Cookie']=cookie
    body=json.dumps({'image':base64.b64encode(b'\xff\xd8\xfftest').decode(),'mime':'image/jpeg'}).encode() if post else None
    try:
     with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=headers),timeout=4) as r:return r.status,r.read()
    except urllib.error.HTTPError as e:
     with e:return e.code,e.read()
   try:
    with patch('backend.phone_display.native_vision.analyze',return_value={'available':True,'text':'iPhone 6 A1549 iOS 12.5.7 IMEI 012345678901234 PRIVATE-SERIAL'}) as vision:
     self.assertEqual(request(token=False)[0],401);vision.assert_not_called()
     code,raw=request();self.assertEqual(code,200);result=json.loads(raw);self.assertEqual(result['candidates'][0]['name'],'iPhone 6');self.assertTrue(result['needs_confirmation']);self.assertNotIn(b'PRIVATE-SERIAL',raw);self.assertNotIn(b'012345678901234',raw)
     auth=DeviceAuth();server.device_auth=auth;self.assertEqual(request()[0],401)
     code,page=request('/display',post=False);self.assertEqual(code,200);self.assertIn(b'pair-form',page);self.assertNotIn(b'data-jarvis-display',page)
     cookie='jarvis_device='+auth.pair(auth.issue());self.assertEqual(request(cookie=cookie)[0],200)
     code,page=request('/display',post=False,cookie=cookie);self.assertEqual(code,200);self.assertIn(b'data-jarvis-display',page)
     self.assertEqual(app.store.history(),[])
   finally:
    app.office.stop();app.workshop.stop();app.desktop.stop();server.shutdown();server.server_close();worker.join(2)
