import tempfile,unittest
from datetime import datetime
from unittest.mock import Mock,patch
from backend.storage import Store
from backend.daily_briefing import DailyBriefings
from backend.assistant_tools import ToolRegistry
from backend.model_setup import ModelSetup
from backend.qwen_voice import QwenVoice,MODEL
class AssistantServicesTests(unittest.TestCase):
 def test_real_briefings_persist_and_only_run_once_per_day(self):
  with tempfile.TemporaryDirectory()as d:
   app=Mock();app.store=Store(d);app.web_routines.list.return_value={'routines':[]};now=[datetime(2026,12,2,7,59)];b=DailyBriefings(app,lambda:now[0]);b.configure({'enabled':True,'time':'08:00'},'one');b.tick();self.assertIsNone(b.status('one')['last_day']);now[0]=datetime(2026,12,2,8,1);b.tick();first=b.status('one')['result'];b.tick();self.assertEqual(b.status('one')['result'],first);self.assertEqual(DailyBriefings(app).status('one')['last_day'],'2026-12-02');self.assertIsNone(b.status('two')['last_day'])
 def test_tools_prepare_but_never_start_a_desktop_action(self):
  app=Mock();app.desktop.prepare.return_value={'plan':{'id':'actual','steps':[{'type':'open','app':'Finder'}]}};r=ToolRegistry(app).execute('desktop_prepare',{'goal':'Öffne Finder'});self.assertTrue(r['requires_confirmation']);app.desktop.start.assert_not_called();app.desktop.prepare.assert_called_once_with({'goal':'Öffne Finder'})
  with self.assertRaises(ValueError):ToolRegistry(app).execute('shell',{'command':'arbitrary'})
 def test_large_model_download_needs_explicit_confirmation(self):
  setup=ModelSetup()
  with patch('backend.qwen_runtime.install')as install:
   with self.assertRaises(ValueError):setup.start({'approved':False})
   install.assert_not_called()
 def test_qwen_voice_has_separate_folder_and_real_pinned_model(self):
  with tempfile.TemporaryDirectory()as d:
   voice=QwenVoice(d);self.assertEqual(voice.root.name,'qwen-voice');self.assertFalse(voice.status()['installed']);self.assertFalse(voice.root.exists());self.assertEqual(MODEL['sha256'],'8226bb45d3684286981a55b3e0937e373f37673036a7eee27fc51def2d8c926d')
