"""OAuth callback CSRF exception is narrow; tokens remain owner-scoped."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from urllib.parse import urlsplit,parse_qs,urlencode
from backend.server import Application,JarvisServer
from backend.spotify_connect import TOKEN,API

class SpotifyHTTPTests(unittest.TestCase):
 def test_real_callback_session_isolation_and_guard(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder)
   def transport(method,url,headers,body=None):
    if url==TOKEN:return {'access_token':'synthetic-access','refresh_token':'synthetic-refresh','expires_in':3600}
    if url==API+'/me':return {'id':'synthetic-user','display_name':'Testprofil','product':'premium'}
    return {}
   app.spotify.transport=transport
   server=JarvisServer(('127.0.0.1',0),app);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(server.server_port)
   def request(path,body=None,cookie='owner-a',token=True,cross=False):
    headers={'Cookie':cookie}
    if token:headers['X-Jarvis-Token']=app.token
    if body is not None:headers['Content-Type']='application/json'
    if cross:headers.update({'Origin':'https://accounts.spotify.com','Sec-Fetch-Site':'cross-site'})
    req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
    try:
     with urllib.request.urlopen(req,timeout=5) as response:return response.status,response.read(),response.headers
    except urllib.error.HTTPError as error:
     with error:return error.code,error.read(),error.headers
   try:
    code,raw,headers=request('/api/spotify/authorize',{'client_id':'a'*32});self.assertEqual(code,200,raw)
    auth=json.loads(raw);state=parse_qs(urlsplit(auth['authorization_url']).query)['state'][0]
    callback='/api/spotify/callback?'+urlencode({'state':state,'code':'synthetic-code'})
    code,raw,headers=request(callback,token=False,cross=True);self.assertEqual(code,200,raw)
    self.assertNotIn(b'synthetic-access',raw);self.assertNotIn(b'synthetic-code',raw)
    self.assertIn('https://sdk.scdn.co',headers['Content-Security-Policy']);self.assertIn("media-src 'self' blob: https:",headers['Content-Security-Policy'])
    code,raw,_=request('/api/spotify/status');self.assertTrue(json.loads(raw)['connected']);self.assertNotIn(b'synthetic-access',raw)
    code,raw,_=request('/api/spotify/token',{});self.assertEqual(json.loads(raw)['access_token'],'synthetic-access')
    self.assertEqual(request('/api/spotify/token',{},cookie='owner-b')[0],401)
    self.assertEqual(request('/api/spotify/token',{},token=False)[0],401)
    self.assertEqual(request('/api/spotify/token',{},cross=True)[0],403)
    self.assertEqual(request(callback,token=False,cross=True)[0],400)
    self.assertEqual(request('/api/spotify/disconnect',{})[0],200)
    code,raw,_=request('/api/spotify/status');self.assertFalse(json.loads(raw)['connected'])
   finally:
    app.workbench.clear();app.workshop.stop();app.office.stop();app.desktop.stop();server.shutdown();server.server_close();thread.join(2)
