import tempfile,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from backend.server import Application
from backend.assistant_companion import message,observe
from backend.persona import greeting
from backend.storage import Store

class CompanionRequests(unittest.TestCase):
 def test_greetings_do_not_call_models_prepare_jobs_or_clear_pending_details(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder)
   try:
    with patch.object(app.dual_assistants,'submit',side_effect=AssertionError('no job')),patch.object(app.desktop,'prepare',side_effect=AssertionError('no desktop')),patch.object(app,'selected_client',side_effect=AssertionError('no model')):
     for text in ['Hallo','Hallo Jarvis','Hey Qwen','Gwen, hallo!','Guten Morgen']:
      self.assertIsNotNone(greeting(text));self.assertTrue(app.chat(text)['conversation_only'])
      for actor in ['qwen','dual']:self.assertTrue(message(app,{'actor':actor,'text':text},'local')['conversation_only'])
     for text in ['Hallo, öffne YouTube','Sage Hallo zu meinem Chef','"Hallo"','Hallo, plane meine Reise']:self.assertIsNone(greeting(text))
   finally:
    app.dual_assistants.stop();app.desktop.stop();app.office.stop();app.workshop.stop();app.studio_bridge.stop()
 def test_opening_is_prepared_but_never_secretly_executed(self):
  app=SimpleNamespace(desktop=Mock(),dual_assistants=Mock());app.desktop.prepare.return_value={'plan':{'id':'one','state':'review'}}
  for actor in ['qwen','dual']:
   data=message(app,{'actor':actor,'text':'Gwen, öffne YouTube'},'local');self.assertEqual(data['view'],'desktop');self.assertEqual(data['desktop']['plan']['state'],'review')
  app.desktop.prepare.assert_called_with({'goal':'Öffne YouTube'});app.desktop.start.assert_not_called();app.dual_assistants.submit.assert_not_called()
 def test_missing_mouse_access_returns_instructions_without_any_action(self):
  app=SimpleNamespace(desktop=Mock(),dual_assistants=Mock())
  with patch('backend.input_access.status',return_value={'trusted':False,'supported':True,'message':'Bedienungshilfen öffnen'}):
   data=message(app,{'actor':'qwen','text':'Bewege meine Maus'},'local')
  self.assertEqual(data['view'],'mac-access');app.desktop.prepare.assert_not_called();app.dual_assistants.submit.assert_not_called()
 def test_invalid_actor_never_opens_or_observes(self):
  for value in ['astra','jarvis',None,[],{}]:
   with self.assertRaises((ValueError,TypeError)):message(Mock(),{'actor':value,'text':'Hallo'},'local')
 def test_retired_identity_migrates_but_cannot_be_enabled(self):
  with tempfile.TemporaryDirectory() as folder:
   store=Store(folder)
   with store._connect() as db:db.execute("INSERT OR REPLACE INTO settings(name,value) VALUES('assistant_identity','\"astra\"')")
   self.assertEqual(store.settings()['assistant_identity'],'jarvis')
   with self.assertRaises(ValueError):store.update_settings({'assistant_identity':'astra'})
