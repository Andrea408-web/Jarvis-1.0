"""Official metadata/download fixtures; no real weight download or native Mac runtime."""
import hashlib,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from backend import qwen_runtime as runtime
from backend import llamacpp
from backend.providers import ProviderError

class QwenRuntimeTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.data=b'GGUF'+b'fixture'*100;self.sha=hashlib.sha256(self.data).hexdigest()
 def metadata(self,size=None):
  return {'id':runtime.REPOSITORY,'sha':'a'*40,'siblings':[{'rfilename':runtime.FILENAME,'lfs':{'size':size if size is not None else len(self.data),'sha256':self.sha,'oid':'sha256:'+self.sha}}]}
 def install(self,**kwargs):
  def download(url,path,maximum):self.assertIn('/resolve/'+'a'*40+'/',url);self.assertEqual(maximum,len(self.data));Path(path).write_bytes(self.data)
  with patch.object(runtime.platform,'system',return_value='Darwin'),patch.object(runtime,'MIN_MODEL',1):
   return runtime.install(approved=True,root=self.root,metadata_reader=lambda _:self.metadata(),fetcher=kwargs.pop('fetcher',download),**kwargs)
 def test_no_download_on_status_default_resolution_or_missing_approval(self):
  with patch.object(runtime.easy_setup,'metadata')as reader,patch.object(runtime.easy_setup,'fetch')as download:
   self.assertEqual(runtime.status(self.root)['selected_profile'],'small');self.assertEqual(runtime.resolve_selected_model(Path('existing.gguf'),self.root),Path('existing.gguf'))
   with self.assertRaisesRegex(ValueError,'ausdrücklich'):runtime.install(root=self.root)
   reader.assert_not_called();download.assert_not_called();self.assertFalse((self.root/'.jarvis').exists())
 def test_immutable_official_metadata_requires_consistent_lfs_digest(self):
  valid=self.metadata(size=2_000_000_000);spec=runtime.describe(metadata_reader=lambda _:valid)
  self.assertEqual(spec['size'],2_000_000_000);self.assertIn('/resolve/'+'a'*40+'/',spec['download_url'])
  for mutation in [lambda x:x.update(id='another/repository'),lambda x:x.update(sha='main'),lambda x:x['siblings'][0]['lfs'].update(oid='b'*64),lambda x:x['siblings'][0]['lfs'].update(size=3_000_000_000),lambda x:x.update(siblings=None)]:
   bad=self.metadata(size=2_000_000_000);mutation(bad)
   with self.assertRaises(ValueError):runtime.describe(metadata_reader=lambda _:bad)
 def test_verified_install_and_selection_do_not_start_a_second_process(self):
  with patch.object(runtime,'MIN_MODEL',1),patch.object(runtime.easy_setup.subprocess,'Popen')as process:
   result=self.install();self.assertTrue(result['optional_installed']);self.assertTrue(result['restart_required']);process.assert_not_called()
   path=runtime.resolve_selected_model('small.gguf',self.root);self.assertEqual(path.read_bytes(),self.data);self.assertEqual(path.stat().st_mode&0o777,0o600)
   runtime.select_profile('small',self.root);self.assertEqual(runtime.resolve_selected_model('small.gguf',self.root),Path('small.gguf'))
   runtime.select_profile(runtime.PROFILE,self.root);self.assertEqual(runtime.resolve_selected_model('small.gguf',self.root),path)
 def test_mismatch_and_cancel_keep_previous_selection(self):
  with patch.object(runtime,'MIN_MODEL',1):
   with self.assertRaises(ValueError):self.install(fetcher=lambda url,path,maximum:Path(path).write_bytes(b'HTML'+self.data[4:]))
   self.assertEqual(runtime.status(self.root)['selected_profile'],'small')
   cancel=threading.Event();cancel.set()
   with self.assertRaisesRegex(ValueError,'abgebrochen'):self.install(cancel=cancel)
   self.assertEqual(runtime.status(self.root)['selected_profile'],'small')
 def test_tampered_weights_and_redirected_state_refuse_start(self):
  with patch.object(runtime,'MIN_MODEL',1):
   self.install();path=runtime.resolve_selected_model('small.gguf',self.root);path.write_bytes(b'GGUF'+b'x'*(len(self.data)-4))
   with self.assertRaisesRegex(ValueError,'Prüfsumme'):runtime.resolve_selected_model('small.gguf',self.root)
   state=self.root/'.jarvis/qwen-runtime.json';state.unlink();elsewhere=self.root/'elsewhere.json';elsewhere.write_text('{}');state.symlink_to(elsewhere)
   with self.assertRaisesRegex(ValueError,'umgeleitet'):runtime.resolve_selected_model('small.gguf',self.root)
 def test_conservative_loopback_only_launch_settings(self):
  args=runtime.launch_args('llama-server','model.gguf');self.assertEqual(args[args.index('--parallel')+1],'1');self.assertEqual(args[args.index('--ctx-size')+1],'4096');self.assertLessEqual(int(args[args.index('--threads')+1]),4);self.assertEqual(args[args.index('--batch-size')+1],'128');self.assertNotIn('--model-url',args)
  with self.assertRaises(ValueError):runtime.launch_args('server','model',host='0.0.0.0')
 def test_real_transport_is_single_flight_and_health_does_not_wait(self):
  entered=threading.Event();release=threading.Event();result=[]
  def transport(path,payload=None):
   if path=='/health':return {'status':'ok'}
   entered.set();release.wait(2);return {'ok':True}
  with patch.object(llamacpp,'_request_local',side_effect=transport):
   worker=threading.Thread(target=lambda:result.append(llamacpp.request_local('/v1/chat/completions',{})));worker.start();self.assertTrue(entered.wait(1))
   try:
    with self.assertRaises(ProviderError)as error:llamacpp.request_local('/v1/chat/completions',{})
    self.assertEqual(error.exception.status,409);self.assertEqual(llamacpp.request_local('/health'),{'status':'ok'})
   finally:release.set();worker.join(2)
   self.assertEqual(result,[{'ok':True}]);self.assertEqual(llamacpp.request_local('/v1/chat/completions',{}),{'ok':True})

if __name__=='__main__':unittest.main()
