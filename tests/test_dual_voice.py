import array,io,math,unittest,wave
from types import SimpleNamespace
from unittest.mock import Mock
from backend.dual_voice import colour,DualVoice

def speech():
 out=io.BytesIO()
 with wave.open(out,'wb')as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes(array.array('h',(int(math.sin(i*.07)*12000)for i in range(22050))).tobytes())
 return out.getvalue()

class DualVoiceTests(unittest.TestCase):
 def test_common_voice_is_one_track_not_overlapping_speakers(self):
  original=speech();modified=colour(original)
  with wave.open(io.BytesIO(modified),'rb')as w:
   self.assertEqual(w.getnchannels(),1);self.assertEqual(w.getnframes(),22050);self.assertEqual(w.getframerate(),20727);self.assertEqual(w.getsampwidth(),2)
  self.assertNotEqual(original,modified)
 def test_wrapper_reuses_existing_qwen_and_preserves_cancellation(self):
  app=SimpleNamespace(qwen_voice=Mock());app.qwen_voice.synthesize.return_value=speech();voice=DualVoice(app)
  self.assertEqual(voice.synthesize('Sir',request_id='one'),colour(speech()));app.qwen_voice.synthesize.assert_called_once_with('Sir',request_id='one');voice.cancel('one');app.qwen_voice.cancel.assert_called_once_with('one')
 def test_invalid_audio_is_not_replaced_by_a_fake_voice(self):
  with self.assertRaises((ValueError,wave.Error,EOFError)):colour(b'not speech')
