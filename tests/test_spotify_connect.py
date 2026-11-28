"""Official PKCE and playback protocol using synthetic tokens, no real account."""
import base64
import hashlib
import json
import threading
import unittest
from urllib.parse import urlsplit,parse_qs
from backend.spotify_connect import SpotifyConnect,TOKEN,API
from backend.providers import ProviderError

CLIENT='a'*32
TRACK='b'*22
DEVICE='device123456789'

class SpotifyTests(unittest.TestCase):
 def setUp(self):
  self.now=100.;self.calls=[]
  def transport(method,url,headers,body=None):
   self.calls.append((method,url,headers,body))
   if url==TOKEN:return {'access_token':'synthetic-access','refresh_token':'synthetic-refresh','expires_in':3600}
   if url==API+'/me':return {'id':'synthetic-user','display_name':'Max Beispiel','product':'premium','email':'private@example.test','images':[{'url':'https://i.scdn.co/image/fake'}]}
   if '/search?' in url:return {'tracks':{'items':[{'id':TRACK,'name':'Example Song','artists':[{'name':'Example Artist'}]}]}}
   return {}
  self.client=SpotifyConnect(transport,lambda:self.now)
 def authorize(self,owner='owner-a'):
  result=self.client.authorize({'client_id':CLIENT},owner,'http://127.0.0.1:8765/api/spotify/callback')
  return result,parse_qs(urlsplit(result['authorization_url']).query)
 def connect(self,owner='owner-a'):
  result,params=self.authorize(owner)
  self.client.callback({'state':params['state'][0],'code':'synthetic-code'})
  return result,params
 def test_pkce_owner_profile_and_no_secret_in_public_status(self):
  result,p=self.authorize();self.assertEqual(p['code_challenge_method'],['S256'])
  pending=self.client.pending[p['state'][0]]
  challenge=base64.urlsafe_b64encode(hashlib.sha256(pending['verifier'].encode()).digest()).decode().rstrip('=')
  self.assertEqual(p['code_challenge'],[challenge]);self.assertNotIn('client_secret',result['authorization_url'])
  self.client.callback({'state':p['state'][0],'code':'synthetic-code'})
  status=self.client.status('owner-a');self.assertTrue(status['connected']);self.assertEqual(status['profile']['name'],'Max Beispiel')
  encoded=json.dumps(status);self.assertNotIn('synthetic-access',encoded);self.assertNotIn('synthetic-refresh',encoded);self.assertNotIn('private@example.test',encoded)
  self.assertFalse(self.client.status('owner-b')['connected'])
  with self.assertRaises(ProviderError):self.client.token('owner-b')
  token_call=self.calls[0];self.assertEqual(token_call[0],'POST');self.assertEqual(token_call[3]['code_verifier'],pending['verifier']);self.assertNotIn('client_secret',token_call[3])
 def test_unknown_expired_and_replayed_state_rejected_before_exchange(self):
  with self.assertRaises(ValueError):self.client.callback({'state':'unknown','code':'fake'})
  result,p=self.authorize();self.now+=601
  with self.assertRaises(ValueError):self.client.callback({'state':p['state'][0],'code':'fake'})
  self.assertEqual(self.calls,[])
  result,p=self.connect()
  with self.assertRaises(ValueError):self.client.callback({'state':p['state'][0],'code':'fake'})
 def test_search_and_exact_player_request_do_not_claim_playing(self):
  self.connect();result=self.client.search({'query':'Example Song von Example Artist'},'owner-a');self.assertEqual(result['items'][0]['uri'],'spotify:track:'+TRACK);self.assertEqual(parse_qs(urlsplit(self.calls[-1][1]).query)['q'],['track:"Example Song" artist:"Example Artist"'])
  result=self.client.play({'track_id':TRACK,'device_id':DEVICE},'owner-a');self.assertTrue(result['requested']);self.assertFalse(result['playing'])
  call=self.calls[-1];self.assertEqual(call[0],'PUT');self.assertEqual(call[3],{'uris':['spotify:track:'+TRACK]});self.assertIn('device_id='+DEVICE,call[1])
  with self.assertRaises(ValueError):self.client.play({'track_id':'https://example.test','device_id':DEVICE},'owner-a')
 def test_free_profile_cannot_use_full_playback(self):
  self.connect();self.client.sessions['owner-a']['profile']['product']='free'
  before=len(self.calls)
  with self.assertRaises(ProviderError):self.client.play({'track_id':TRACK,'device_id':DEVICE},'owner-a')
  self.assertEqual(len(self.calls),before)
 def test_refresh_keeps_refresh_token_server_side_and_disconnect_invalidates(self):
  self.connect();self.now+=3590;self.client.token('owner-a')
  self.assertEqual(self.calls[-1][3]['grant_type'],'refresh_token')
  self.client.disconnect('owner-a');self.assertFalse(self.client.status('owner-a')['connected'])
  with self.assertRaises(ProviderError):self.client.token('owner-a')
 def test_disconnect_during_callback_prevents_late_reconnection(self):
  result,p=self.authorize();transport=self.client.transport
  def disconnecting(method,url,headers,body=None):
   if url==API+'/me':self.client.disconnect('owner-a')
   return transport(method,url,headers,body)
  self.client.transport=disconnecting
  with self.assertRaises(ValueError):self.client.callback({'state':p['state'][0],'code':'fake'})
  self.assertFalse(self.client.status('owner-a')['connected'])
 def test_login_failure_and_invalid_config_never_call_provider(self):
  result,p=self.authorize()
  with self.assertRaises(ValueError):self.client.callback({'state':p['state'][0],'error':'access_denied'})
  self.assertFalse(self.client.status('owner-a')['connected']);self.assertEqual(self.calls,[])
  for uri in ['https://evil.test/callback','http://localhost:8765/api/spotify/callback','http://127.0.0.1:8765/other']:
   with self.assertRaises(ValueError):self.client.authorize({'client_id':CLIENT},'owner-a',uri)
  with self.assertRaises(ValueError):self.client.authorize({'client_id':'not-a-client-id'},'owner-a','http://127.0.0.1:8765/api/spotify/callback')
