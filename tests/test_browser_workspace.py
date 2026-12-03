import copy,tempfile,unittest
from unittest.mock import Mock,patch
from backend.browser_workspace import BrowserWorkspace,native_transport,JXA
from backend.assistant_tools import ToolRegistry
from backend.storage import Store

PAGE={'url':'https://example.com/form#edit','title':'Example','window_id':42,'text':'Kontaktformular','controls':[{'ref':'1','tag':'input','type':'text','label':'Betreff','href':''}]}

class BrowserTests(unittest.TestCase):
 def setUp(self):
  self.native=Mock(return_value=copy.deepcopy(PAGE));self.clock=[100];self.browser=BrowserWorkspace(self.native,lambda:self.clock[0])
 def connect(self):self.browser.connect({'approved':True},'one')
 def plan(self):return self.browser.prepare({'action':'fill','ref':'1','text':'Hallo'},'one')['browser']
 def test_connection_needs_explicit_consent_and_is_not_shared(self):
  with self.assertRaises(ValueError):self.browser.connect({'approved':False},'one')
  self.native.assert_not_called();self.connect()
  with self.assertRaises(ValueError):self.browser.inspect('two')
  self.assertTrue(self.browser.status('one')['connected'])
 def test_prepare_is_read_only_approval_is_single_use_and_bound_to_owner(self):
  self.connect();p=self.plan();self.assertTrue(all(not call.args[0].get('action') for call in self.native.call_args_list))
  with self.assertRaises(ValueError):self.browser.execute(p['id'],False,'one')
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'two')
  self.native.return_value={'ok':True,'message':'Eingetragen.'};self.assertTrue(self.browser.execute(p['id'],True,'one')['ok'])
  self.assertEqual(self.native.call_args.args[0]['target']['label'],'Betreff')
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
 def test_disconnect_expiry_and_navigation_revoke_authority(self):
  self.connect();p=self.plan();self.clock[0]=221
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
  self.clock[0]=100;p=self.plan();self.browser.disconnect('one')
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
  self.connect();self.native.return_value={**PAGE,'url':'https://different.example/'}
  with self.assertRaises(ValueError):self.browser.inspect('one')
 def test_uncertain_transport_is_consumed_and_cannot_repeat_click(self):
  self.connect();p=self.plan();self.native.side_effect=ValueError('Keine Antwort.')
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
  self.native.reset_mock()
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
  self.native.assert_not_called()
 def test_private_secret_urls_and_nonexistent_controls_are_rejected(self):
  for url in ['https://localhost/','https://127.0.0.1/','https://example.com/?token=secret']:
   self.native.return_value={**PAGE,'url':url}
   with self.assertRaises(ValueError):self.connect()
  self.native.return_value=copy.deepcopy(PAGE);self.connect()
  with self.assertRaises(ValueError):self.browser.prepare({'action':'fill','ref':'999','text':'Hi'},'one')
 def test_web_reader_checks_setting_and_uses_actual_public_fetch(self):
  with tempfile.TemporaryDirectory() as d:
   app=Mock();app.store=Store(d)
   with patch('backend.assistant_tools.fetch_public',return_value=('<body>Reale Quelle</body>','https://example.com/')) as fetch:
    result=ToolRegistry(app).execute('web_read',{'url':'https://example.com/'})
    self.assertIn('Reale Quelle',result['reply']);fetch.assert_called_once()
   app.store.update_settings({'web_enabled':False})
   with patch('backend.assistant_tools.fetch_public') as fetch:
    with self.assertRaises(ValueError):ToolRegistry(app).execute('web_read',{'url':'https://example.com/'})
    fetch.assert_not_called()
 def test_native_transport_uses_fixed_script_and_preserves_known_errors(self):
  with patch('backend.browser_workspace.platform.system',return_value='Darwin'),patch('backend.browser_workspace.subprocess.run') as run:
   run.return_value=Mock(returncode=0,stdout='{"ok":true}',stderr='')
   self.assertTrue(native_transport({'text':'quotes " and arbitrary script text'})['ok'])
   args=run.call_args.args[0];self.assertEqual(args[4],JXA);self.assertEqual(run.call_args.kwargs['timeout'],18)
   run.return_value=Mock(returncode=1,stderr='execution error: Das Ziel hat sich geändert. Bitte neu vorbereiten.')
   with self.assertRaisesRegex(ValueError,'Ziel hat sich geändert'):native_transport({})
 def test_reconnecting_revokes_previous_plan_even_on_same_page(self):
  self.connect();p=self.plan();self.connect()
  with self.assertRaises(ValueError):self.browser.execute(p['id'],True,'one')
 def test_selected_tab_is_bound_to_reads_and_writes(self):
  page={**copy.deepcopy(PAGE),'tab_index':3};self.native.return_value=page
  target={k:page[k] for k in ('window_id','tab_index','url')}
  self.browser.connect({'approved':True,**target},'one');self.native.assert_called_once_with(target)
  self.plan();self.assertEqual(self.native.call_args.args[0]['tab_index'],3)
  self.native.return_value={**page,'tab_index':2}
  with self.assertRaises(ValueError):self.browser.connect({'approved':True,**target},'one')
 def test_tab_list_omits_private_urls_and_secret_query_links(self):
  self.native.return_value={'tabs':[{'window_id':42,'tab_index':i,'title':'Tab','url':url}for i,url in enumerate(['https://example.com/','https://127.0.0.1/','https://example.com/?token=secret'])]}
  self.assertEqual(len(self.browser.tabs()['tabs']),1)
