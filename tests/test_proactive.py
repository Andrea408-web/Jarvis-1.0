import copy,json,tempfile,unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import Mock
from backend.server import Application
from backend.proactive import Proactive,DEFAULT
from tests.test_connections import MAIL

CLIENT={'client':'a'*32,'kind':'browser'}

class NoticeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.app=Application(self.tmp.name);self.time=datetime(2026,12,11,12,tzinfo=timezone.utc);self.mono=0;self.calls=[];self.mails=[dict(MAIL)];self.events=[]
  self.app.store.update_settings({'connections_enabled':{'mail':True,'calendar':True,'reminders':False}})
  self.monitor=Proactive(self.app,clock=lambda:self.time,monotonic=lambda:self.mono);self.app.proactive=self.monitor;self.app.connections.transport=self.native
  self.app.llamacpp.endpoint_transport=Mock(side_effect=AssertionError('No mail data to a model'))
 def tearDown(self):
  self.monitor.close();self.app.connections.close();self.app.desktop.stop();self.app.office.stop();self.app.workshop.stop();self.app.studio_bridge.stop();self.tmp.cleanup()
 def native(self,p):
  self.calls.append(p)
  if p['op']=='mail_list':return {'ok':True,'items':self.mails,'total':len(self.mails)}
  if p['op']=='calendar_list':return {'ok':True,'items':self.events}
  raise AssertionError(p)
 def enable(self,**changes):
  c={**copy.deepcopy(DEFAULT),'enabled':True,'quiet':False,**changes};self.monitor.configure(c);return c
 def advance(self,seconds):self.time+=timedelta(seconds=seconds);self.mono+=seconds
 def event(self,minutes=8,title='Zahnarzt privat'):
  start=self.time+timedelta(minutes=minutes);return {'title':title,'start':start.isoformat(),'end':(start+timedelta(hours=1)).isoformat(),'calendar':'Privat','location':'Praxis'}
 def test_disabled_never_reads_apps_and_permissions_are_required(self):
  self.monitor.tick(force=True);self.assertEqual(self.calls,[])
  self.app.store.update_settings({'connections_enabled':{'mail':False,'calendar':False,'reminders':False}})
  with self.assertRaises(ValueError):self.enable()
 def test_mail_baseline_only_new_matching_metadata_and_no_history(self):
  self.enable(calendar=False,mail=True,details=False);self.monitor.tick(force=True);self.assertIsNone(self.monitor.take(CLIENT)['notice'])
  self.mails=[{**MAIL,'native_id':'77','message_id':'new-important','subject':'Dringend: privater Termin'},{**MAIL,'native_id':'78','message_id':'new-ad','subject':'Sommerangebote'},*self.mails]
  self.monitor.tick(force=True);notice=self.monitor.take(CLIENT)['notice'];self.assertIn('Eine neue Mail',notice['text']);self.assertNotIn('privater Termin',notice['text']);self.assertEqual({p['op'] for p in self.calls},{'mail_list'});self.app.llamacpp.endpoint_transport.assert_not_called();self.assertEqual(self.app.store.history(),[])
  persisted=self.monitor.path.read_text();self.assertNotIn('new-important',persisted);self.assertNotIn('privater Termin',persisted);self.monitor.acknowledge({'id':notice['id'],'client':CLIENT['client'],'result':'spoken'});self.advance(301);self.monitor.tick(force=True);self.assertIsNone(self.monitor.take(CLIENT)['notice'])
 def test_calendar_current_countdown_expiry_and_exclusive_delivery(self):
  self.enable(details=True);self.events=[self.event()];self.monitor.tick(force=True);self.advance(120);n=self.monitor.take(CLIENT)['notice'];self.assertIn('6 Minuten',n['text']);self.assertIn('Zahnarzt privat',n['text']);self.assertIsNone(self.monitor.take({'client':'b'*32,'kind':'browser'})['notice']);self.monitor.acknowledge({'id':n['id'],'client':CLIENT['client'],'result':'spoken'});self.advance(301);self.monitor.tick(force=True);self.assertIsNone(self.monitor.take(CLIENT)['notice'])
 def test_quiet_hours_and_delivery_target(self):
  self.enable(quiet=True,quiet_start='11:00',quiet_end='13:00',background=True);self.events=[self.event()];self.monitor.tick(force=True);self.assertIsNone(self.monitor.take({'client':'n'*32,'kind':'native'})['notice']);self.enable(background=True);self.monitor.tick(force=True);self.assertIsNone(self.monitor.take(CLIENT)['notice']);self.assertIsNotNone(self.monitor.take({'client':'n'*32,'kind':'native'})['notice'])
 def test_blocked_audio_not_marked_spoken_and_can_be_dismissed(self):
  self.enable();self.events=[self.event()];self.monitor.tick(force=True);n=self.monitor.take(CLIENT)['notice'];self.monitor.acknowledge({'id':n['id'],'client':CLIENT['client'],'result':'blocked'});self.assertIsNone(self.monitor.last_spoken);self.assertIsNone(self.monitor.take(CLIENT)['notice']);self.assertTrue(self.monitor.acknowledge({'id':n['id'],'client':CLIENT['client'],'result':'dismissed'})['accepted']);self.assertFalse(self.monitor.queue)
 def test_source_withdrawal_disable_and_native_failure_do_not_announce(self):
  self.enable();self.events=[self.event()];self.monitor.tick(force=True);self.app.store.update_settings({'connections_enabled':{'calendar':False,'mail':True,'reminders':False}});self.assertIsNone(self.monitor.take(CLIENT)['notice']);self.monitor.disable();self.assertFalse(self.monitor.status()['settings']['enabled']);self.assertFalse(self.monitor.queue)
 def test_past_calendar_is_never_delivered_and_errors_are_honest(self):
  self.enable();self.events=[self.event(minutes=1)];self.monitor.tick(force=True);self.advance(61);self.assertIsNone(self.monitor.take(CLIENT)['notice']);self.app.connections.transport=Mock(side_effect=ValueError('private native error'));result=self.monitor.tick(force=True);self.assertIn('calendar',result['errors']);self.assertNotIn('private native error',json.dumps(result));self.assertIsNone(self.monitor.take(CLIENT)['notice'])
 def test_invalid_preferences_and_no_content_on_restart(self):
  for changes in [{'lead_minutes':True},{'quiet_start':'25:00'},{'keywords':['x']},{'enabled':'yes'}]:
   with self.assertRaises(ValueError):self.monitor.configure({**copy.deepcopy(DEFAULT),**changes})
  for body in [{'client':'x'*32,'kind':{}},{'client':[], 'kind':'browser'}]:
   with self.assertRaises(ValueError):self.monitor.take(body)
  with self.assertRaises(ValueError):self.monitor.acknowledge({'id':'x','client':'x','result':[]})
  self.enable();self.events=[self.event()];self.monitor.tick(force=True);new=Proactive(self.app);self.assertTrue(new.status()['settings']['enabled']);self.assertEqual(new.status()['queued'],0)

if __name__=='__main__':unittest.main()
