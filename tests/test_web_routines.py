import tempfile,threading,unittest
from unittest.mock import Mock
from backend.storage import Store
from backend.web_routines import WebRoutines,clean_url,draft

class RoutineTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.store=Store(self.temp.name);self.now=1000
  self.reader=Mock(return_value=('<h1>Ready</h1>','https://example.com/'))
  self.tasks=WebRoutines(self.store,self.reader,lambda:self.now)
 def create(self,**changes):return self.tasks.create({'title':'Test','url':'https://example.com/','kind':'availability','interval_minutes':5,'approved':True,**changes})
 def test_no_background_work_before_confirmed_creation_or_due_time(self):
  with self.assertRaises(ValueError):self.create(approved=False)
  self.assertEqual(self.tasks.list()['routines'],[]);self.reader.assert_not_called()
  task=self.create();self.tasks.tick();self.reader.assert_not_called();self.now+=300;self.tasks.tick();self.reader.assert_called_once_with('https://example.com/')
  state=self.tasks.get(task['id']);self.assertEqual(state['state'],'ok');self.assertEqual(state['next_run'],1600);self.assertEqual(len(state['history']),1)
 def test_persistence_pause_resume_and_delete(self):
  task=self.create();self.tasks.update(task['id'],{'enabled':False});self.now+=600;self.tasks.tick();self.reader.assert_not_called()
  restored=WebRoutines(Store(self.temp.name),self.reader,lambda:self.now);self.assertFalse(restored.get(task['id'])['enabled'])
  restored.update(task['id'],{'enabled':True});self.now+=300;restored.tick();self.reader.assert_called_once();restored.delete(task['id']);self.assertEqual(restored.list()['routines'],[])
 def test_readable_text_change_and_bounded_history_without_content_storage(self):
  task=self.create(kind='change');self.tasks.run_now(task['id']);self.assertEqual(self.tasks.get(task['id'])['state'],'baseline')
  self.reader.return_value=('<h1>Ready</h1><script>changing secret token</script>','https://example.com/');self.tasks.run_now(task['id']);self.assertEqual(self.tasks.get(task['id'])['state'],'unchanged')
  self.reader.return_value=('<h1>New page</h1>','https://example.com/');result=self.tasks.run_now(task['id']);self.assertEqual(result['state'],'changed');self.assertNotIn('New page',str(result));self.assertNotIn('digest',result)
  for _ in range(25):self.tasks.run_now(task['id'])
  self.assertEqual(len(self.tasks.get(task['id'])['history']),20)
 def test_reminders_never_read_or_click_and_web_opt_out_blocks_checks(self):
  task=self.create(kind='reminder',url='https://bot-hosting.net/');result=self.tasks.run_now(task['id']);self.assertEqual(result['state'],'reminder');self.reader.assert_not_called()
  check=self.create();self.store.update_settings({'web_enabled':False});result=self.tasks.run_now(check['id']);self.assertEqual(result['state'],'blocked');self.reader.assert_not_called()
 def test_contains_checks_actual_text_and_persists_criterion(self):
  task=self.create(kind='contains',contains_text='WIEDER verfügbar')
  self.reader.return_value=('<h1>Wieder verfügbar</h1>','https://example.com/')
  self.assertEqual(self.tasks.run_now(task['id'])['state'],'matched')
  self.reader.return_value=('<h1>Ausverkauft</h1>','https://example.com/')
  self.assertEqual(self.tasks.run_now(task['id'])['state'],'missing')
  self.assertEqual(WebRoutines(Store(self.temp.name),self.reader).get(task['id'])['contains_text'],'WIEDER verfügbar')
  with self.assertRaises(ValueError):self.create(kind='contains',contains_text='')
 def test_contains_draft_keeps_quoted_condition_for_human_review(self):
  value=draft('Prüfe https://example.com alle 10 Minuten ob „wieder verfügbar“ da steht')
  self.assertEqual(value['kind'],'contains');self.assertEqual(value['contains_text'],'wieder verfügbar');self.assertEqual(value['interval_minutes'],10);self.assertEqual(self.tasks.list()['routines'],[])
 def test_access_failure_is_a_recorded_error_not_server_success(self):
  task=self.create();self.reader.side_effect=ValueError('hidden provider details');result=self.tasks.run_now(task['id']);self.assertEqual(result['state'],'error');self.assertNotIn('hidden provider details',str(result));self.assertEqual(len(result['history']),1)
 def test_local_and_credential_urls_and_intervals_rejected_before_network(self):
  for url in ['http://example.com/','https://localhost/','https://127.0.0.1/','https://169.254.169.254/','https://user:pass@example.com/','https://example.com/?token=hidden']:
   with self.subTest(url=url),self.assertRaises(ValueError):self.create(url=url)
  for interval in [True,1,0,50000,'5',5.5]:
   with self.subTest(interval=interval),self.assertRaises(ValueError):self.create(interval_minutes=interval)
  self.reader.assert_not_called();self.assertEqual(clean_url('example.com/#view'),'https://example.com/')
 def test_pause_during_inflight_check_does_not_restore_enabled_or_run_twice(self):
  task=self.create();entered=threading.Event();release=threading.Event()
  def read(url):entered.set();release.wait(2);return '<h1>Ready</h1>',url
  self.reader.side_effect=read
  worker=threading.Thread(target=lambda:self.tasks.run_now(task['id']));worker.start();self.assertTrue(entered.wait(1));self.tasks.update(task['id'],{'enabled':False});self.tasks.run_now(task['id']);self.reader.assert_called_once();release.set();worker.join(2)
  self.assertFalse(worker.is_alive());state=self.tasks.get(task['id']);self.assertEqual(state['state'],'paused');self.assertFalse(state['enabled']);self.assertEqual(state['history'],[])
 def test_restart_recovers_interrupted_work_without_claiming_completion(self):
  task=self.create()
  with self.store._connect() as db:db.execute("UPDATE web_routines SET state='running' WHERE id=?",(task['id'],))
  restored=WebRoutines(self.store,self.reader,lambda:self.now);self.assertEqual(restored.get(task['id'])['state'],'interrupted');self.reader.assert_not_called()
 def test_natural_language_only_proposes_and_labels_renewal_as_reminder(self):
  value=draft('Jarvis überprüfe bot-hosting.net alle 10 Minuten');self.assertEqual(value['interval_minutes'],10);self.assertEqual(value['url'],'https://bot-hosting.net/');self.assertEqual(value['kind'],'availability');self.assertTrue(value['needs_confirmation'])
  value=draft('Verlängere bot-hosting.net jeden Tag');self.assertEqual(value['kind'],'reminder');self.assertEqual(value['interval_minutes'],1440)
  value=draft('Beobachte https://example.com/ auf Änderungen alle zwei Stunden');self.assertEqual(value['kind'],'change');self.assertEqual(value['interval_minutes'],120)
  self.assertIsNone(draft('Baue mir eine Website'));self.assertEqual(self.tasks.list()['routines'],[])

if __name__=='__main__':unittest.main()
