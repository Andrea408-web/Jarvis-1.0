import json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from backend import small_voice_setup as small
from backend.qwen_voice import QwenVoice
from backend.natural_voice import NaturalVoice
from backend.model_setup import ModelSetup

class SmallVoiceTests(unittest.TestCase):
 def test_every_download_plan_stays_under_100mb_for_both_macs(self):
  for arch in ['arm64','x86_64']:
   with patch('platform.machine',return_value=arch):
    for engine in [False,True]:
     for voice in [False,True]:self.assertLessEqual(sum(s['maximum']for s in small.plan(engine,voice)),98000000)
  self.assertEqual(small.plan(True,True),[])
 def test_legacy_large_model_request_is_blocked_even_if_approved(self):
  with patch('backend.qwen_runtime.install')as install:
   with self.assertRaisesRegex(ValueError,'100 MB'):ModelSetup().start({'approved':True})
   install.assert_not_called()
 def fixtures(self,folder):
  engine=folder/'engine';(engine/'bin').mkdir(parents=True);(engine/'lib').mkdir();(engine/'bin/sherpa-onnx-offline-tts').write_bytes(b'engine');(engine/'lib/library').write_bytes(b'library')
  model=folder/'model';model.mkdir();(model/'voice.onnx').write_bytes(b'model');(model/'tokens.txt').write_text('tokens');(model/'espeak-ng-data').mkdir();(model/'espeak-ng-data/data').write_text('data')
  return engine,model
 def test_full_bootstrap_writes_verified_manifests_and_never_uses_large_installer(self):
  with tempfile.TemporaryDirectory()as d:
   folder=Path(d);engine,model=self.fixtures(folder);data=folder/'data';downloaded=[]
   def download(spec,cache):
    downloaded.append(spec);cache.mkdir(exist_ok=True);p=cache/spec['name'];p.write_bytes(b'archive');return p
   def extract(archive,target):
    target.mkdir();source=engine if 'sherpa-onnx-v' in archive.name else model;shutil.copytree(source,target/'root');return target/'root'
   def generate(*args,**kwargs):args[5].write_bytes(b'test audio')
   with patch('platform.system',return_value='Darwin'),patch('backend.natural_voice.verified_download',side_effect=download),patch('backend.natural_voice.extract_archive',side_effect=extract),patch('backend.natural_voice.check_macho'),patch('backend.natural_voice.generate',side_effect=generate),patch('backend.natural_voice.install')as large,patch('backend.small_voice_setup.shutil.disk_usage',return_value=Mock(free=1000000000)):
    voice=small.install(data);self.assertTrue(voice.status()['installed']);self.assertTrue(NaturalVoice(data).status()['installed']);large.assert_not_called()
    self.assertEqual(len(downloaded),3);self.assertLessEqual(sum(s['maximum']for s in downloaded),98000000)
    downloaded.clear();small.install(data);self.assertEqual(downloaded,[])
   self.assertEqual(json.loads((data/'natural-voice/installed.json').read_text())['setup_profile'],'compact-under-100mb')
 def test_failed_activation_preserves_existing_manifest_and_personal_files(self):
  with tempfile.TemporaryDirectory()as d:
   folder=Path(d);engine,model=self.fixtures(folder);voice=QwenVoice(folder/'data');voice.root.mkdir(parents=True);old=voice.root/'installed.json';old.write_bytes(b'previous manifest');personal=voice.root/'personal.txt';personal.write_text('keep')
   with patch('backend.natural_voice.check_macho'),patch('backend.natural_voice.generate',side_effect=lambda *a,**k:a[5].write_bytes(b'audio')),patch.object(voice,'verify',side_effect=ValueError('bad install')):
    with self.assertRaisesRegex(ValueError,'bad install'):small._activate(voice,engine,model,True)
   self.assertEqual(old.read_bytes(),b'previous manifest');self.assertEqual(personal.read_text(),'keep');self.assertFalse(list(voice.root.glob('voice-*')))
