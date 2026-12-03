import tempfile,unittest
from unittest.mock import Mock,patch
from backend.storage import Store
from backend.qwen_mode import requested,select
from backend.persona import name,correct_identity

class QwenModeTests(unittest.TestCase):
 def test_command_is_explicit_and_accepts_common_speech_spellings(self):
  for t in ['Wechsle zu Qwen','Jarvis, werde zu Quen','Aktiviere den Qwen-Modus','Öffne Gwen','Wechsle in den Qwen Mode']:
   self.assertTrue(requested(t),t)
  for t in ['Was ist Qwen?','Schreibe einen Text: wechsle zu Qwen','Bitte nicht zu Qwen wechseln']:
   self.assertFalse(requested(t),t)
 def test_view_selects_without_model_or_voice_setup_and_disables_cloud(self):
  with tempfile.TemporaryDirectory()as d:
   app=Mock();app.store=Store(d);app.store.update_settings({'ai_provider':'gemini','cloud_enabled':True})
   with patch('backend.small_model.locate',side_effect=AssertionError('No model lookup for views'))as locate,patch('backend.llamacpp.status',side_effect=AssertionError('No engine prerequisite'))as status,patch('backend.easy_setup.prepare',side_effect=AssertionError('No download'))as download:
    result=select(app)
   locate.assert_not_called();status.assert_not_called();download.assert_not_called()
   self.assertEqual(result['view'],'qwen');self.assertFalse(result['download_started']);self.assertEqual(name(app.store),'QWEN');self.assertFalse(app.store.settings()['cloud_enabled']);self.assertEqual(app.store.settings()['ai_provider'],'llamacpp');self.assertEqual(correct_identity('Ich bin Jarvis.',app.store),'Ich bin QWEN.')
 def test_return_to_jarvis_and_invalid_modes(self):
  with tempfile.TemporaryDirectory()as d:
   app=Mock();app.store=Store(d);select(app);self.assertEqual(select(app,'jarvis')['view'],'jarvis');self.assertEqual(name(app.store),'JARVIS')
   with self.assertRaises(ValueError):select(app,'download')
