import tempfile,unittest
from types import SimpleNamespace
from unittest.mock import Mock
from backend.storage import Store
from backend.qwen_voice import speaker
from backend.voice_mix import encode,decode

class QwenSpeakerTests(unittest.TestCase):
 def test_explicit_natural_alternative_reuses_thorsten_without_changing_jarvis(self):
  with tempfile.TemporaryDirectory() as folder:
   store=Store(folder);natural=Mock();karlsson=Mock();app=SimpleNamespace(store=store,natural_voice=natural,qwen_voice=karlsson)
   self.assertIs(speaker(app),karlsson)
   before=store.settings()['voice_preset'];store.update_settings({'qwen_voice_style':'thorsten'})
   natural.synthesize.return_value=encode([.05,-.05]*100,16000)
   selected=speaker(app);data=selected.synthesize('Hallo Sir',request_id='one')
   self.assertEqual(len(decode(data)[0]),200);natural.synthesize.assert_called_once_with('Hallo Sör','system',request_id='one',background=False)
   selected.cancel('one');natural.cancel.assert_called_once_with('one');karlsson.synthesize.assert_not_called();self.assertEqual(store.settings()['voice_preset'],before)
   for invalid in ('unknown',[],None):
    with self.assertRaises(ValueError):store.update_settings({'qwen_voice_style':invalid})
