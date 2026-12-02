import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from backend.storage import Store
from backend.qwen_mode import requested,select
from backend.persona import name,correct_identity
class QwenModeTests(unittest.TestCase):
 def test_command_is_explicit_not_a_model_question_or_quoted_text(self):
  for t in ['Wechsle zu Qwen','Jarvis, werde zu Quen','Aktiviere den Qwen-Modus']:self.assertTrue(requested(t),t)
  for t in ['Was ist Qwen?','Schreibe einen Text: wechsle zu Qwen','Bitte nicht zu Qwen wechseln']:self.assertFalse(requested(t),t)
 def test_existing_model_is_required_and_cloud_text_is_disabled(self):
  with tempfile.TemporaryDirectory() as d:
   app=Mock();app.store=Store(d);app.store.update_settings({'ai_provider':'gemini','cloud_enabled':True});app.llamacpp.status.return_value={'ok':True}
   with patch('backend.llamacpp.status',return_value={'ok':True}),patch('backend.small_model.locate',return_value=(Path('llama-server'),Path('qwen2.5-small.gguf'))):result=select(app)
   self.assertEqual(result['view'],'qwen');self.assertEqual(app.store.settings()['ai_provider'],'llamacpp');self.assertFalse(app.store.settings()['cloud_enabled']);self.assertEqual(name(app.store),'QWEN');self.assertEqual(correct_identity('Ich bin Jarvis.',app.store),'Ich bin QWEN.')
 def test_unavailable_runtime_does_not_claim_selected_or_download(self):
  with tempfile.TemporaryDirectory() as d:
   app=Mock();app.store=Store(d);app.llamacpp.status.return_value={'ok':False,'message':'Local engine missing'}
   with patch('backend.llamacpp.status',return_value={'ok':False,'message':'Local engine missing'}),patch('backend.small_model.locate',return_value=(Path('server'),Path('qwen.gguf'))),self.assertRaisesRegex(ValueError,'Local engine missing'):select(app)
   self.assertEqual(app.store.settings()['assistant_identity'],'jarvis')
