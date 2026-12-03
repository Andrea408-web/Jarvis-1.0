import array,io,math,threading,unittest,wave
from types import SimpleNamespace
from unittest.mock import Mock,patch
from backend.dual_voice import DualVoice
from backend.voice_mix import mix,speech_text,soften,_fft
from backend.qwen_voice import QwenVoice

def speech(freq=.07):
 out=io.BytesIO()
 with wave.open(out,'wb')as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(array.array('h',(int(math.sin(i*freq)*12000)for i in range(6000))).tobytes())
 return out.getvalue()

class DualVoiceTests(unittest.TestCase):
 def test_fft_round_trip_reconstructs_real_signal(self):
  values=[math.sin(i*.27)for i in range(512)];result=_fft(_fft(values),True)
  self.assertLess(max(abs(v-r.real)for v,r in zip(values,result)),1e-10)
 def test_common_voice_contains_both_real_sources_in_one_track(self):
  a,b=speech(),speech(.11);out=mix(a,b)
  with wave.open(io.BytesIO(out),'rb')as w:
   self.assertEqual(w.getnchannels(),1);self.assertEqual(w.getnframes(),6000);self.assertEqual(w.getframerate(),16000)
  self.assertNotEqual(out,a);self.assertNotEqual(out,b);self.assertNotEqual(out,mix(a,speech(.2)))
 def test_wrapper_calls_both_engines_and_cancels_both(self):
  app=SimpleNamespace(natural_voice=Mock(),qwen_voice=Mock());app.natural_voice.synthesize.return_value=speech();app.qwen_voice.synthesize.return_value=speech(.11);voice=DualVoice(app)
  data=voice.synthesize('Sir',request_id='one');self.assertEqual(data,mix(speech(),speech(.11)))
  app.natural_voice.synthesize.assert_called_once_with('Sör','jarvis',request_id='one',background=False);app.qwen_voice.synthesize.assert_called_once_with('Sir','jarvis',request_id='one',background=False)
  voice.cancel('one');app.natural_voice.cancel.assert_called_once_with('one');app.qwen_voice.cancel.assert_called_once_with('one')
 def test_cancel_between_sources_never_generates_the_second_track(self):
  app=SimpleNamespace(natural_voice=Mock(),qwen_voice=Mock());voice=DualVoice(app)
  def cancel(*a,**k):voice.cancel('one');return speech()
  app.natural_voice.synthesize.side_effect=cancel
  with self.assertRaisesRegex(ValueError,'gestoppt'):voice.synthesize('Sir',request_id='one')
  app.qwen_voice.synthesize.assert_not_called();self.assertEqual(voice.events,{})
 def test_cancelled_mix_stops_without_an_audio_result(self):
  event=threading.Event();event.set()
  with self.assertRaisesRegex(ValueError,'gestoppt'):mix(speech(),speech(.11),event)
 def test_pronunciation_changes_only_whole_address_word(self):
  self.assertEqual(speech_text('Sir, SIR! Sirup und Sirene.'),'Sör, Sör! Sirup und Sirene.')
 def test_qwen_uses_calmer_preset_and_keeps_chat_input_untouched(self):
  import tempfile
  with tempfile.TemporaryDirectory()as d,patch('backend.natural_voice.NaturalVoice.synthesize',return_value=speech())as base:
   text='Sir, bereit.';result=QwenVoice(d).synthesize(text,request_id='one');base.assert_called_once_with('Sör, bereit.','system',request_id='one',background=False);self.assertEqual(text,'Sir, bereit.');self.assertEqual(result,soften(speech()))
 def test_old_profile_is_not_silently_reported_or_spoken_as_karlsson(self):
  import tempfile
  with tempfile.TemporaryDirectory()as d,patch('backend.natural_voice.NaturalVoice.verify',return_value={'voice_profile':'miro-high'}):
   voice=QwenVoice(d);voice.record={'old':True}
   with self.assertRaisesRegex(ValueError,'Karlsson'):voice.verify()
   self.assertIsNone(voice.record)
 def test_invalid_audio_is_not_replaced_by_a_fake_voice(self):
  with self.assertRaises((ValueError,wave.Error,EOFError)):mix(b'not speech',speech())
