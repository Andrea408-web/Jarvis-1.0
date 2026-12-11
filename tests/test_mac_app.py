"""Mac app packaging/lifecycle contracts; no native macOS execution claim."""
import json,plistlib,tempfile,unittest,shutil,subprocess,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
from backend import mac_app

class MacAppTests(unittest.TestCase):
 @unittest.skipUnless(shutil.which('node'),'Node is needed for the simulated WebKit boundary')
 def test_host_recovery_and_renderer_failures(self):
  result=subprocess.run(['node','tests/mac_app_host_test.js'],cwd=mac_app.ROOT,capture_output=True,text=True,timeout=10)
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)

 def test_wake_requires_owned_current_app_and_only_requests_foreground(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'status',return_value={'installed':True,'update_required':False,'path':'/Applications/Jarvis.app'}),patch.object(mac_app.subprocess,'run') as open_app:
   data=mac_app.request_wake(folder);self.assertTrue(data['ok']);state=json.loads(mac_app.paths(folder)['state'].read_text());self.assertTrue(state['wake']);self.assertEqual(state['mode'],'main');open_app.assert_called_once_with(['/usr/bin/open','/Applications/Jarvis.app'],check=True,timeout=5)
  with patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'status',return_value={'installed':False}):
   with self.assertRaises(ValueError):mac_app.request_wake()

 def test_native_voice_opt_in_creates_app_but_off_never_launches(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'status',side_effect=[{'installed':False},{'installed':True,'update_required':False,'path':'/Applications/Jarvis.app'}]),patch.object(mac_app,'install') as build,patch.object(mac_app.subprocess,'run') as launch:
   result=mac_app.set_native_voice(True,folder);self.assertEqual(result['state'],'requested');build.assert_called_once_with(data_dir=folder);launch.assert_called_once_with(['/usr/bin/open','/Applications/Jarvis.app'],check=True,timeout=5);self.assertTrue(json.loads(mac_app.paths(folder)['voice_prefs'].read_text())['enabled'])
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'status',return_value={'installed':False}),patch.object(mac_app,'install') as build,patch.object(mac_app.subprocess,'run') as launch:
   mac_app.set_native_voice(False,folder);build.assert_not_called();launch.assert_not_called();self.assertFalse(json.loads(mac_app.paths(folder)['voice_prefs'].read_text())['enabled'])
   with self.assertRaises(ValueError):mac_app.set_native_voice('yes',folder)

 def test_non_mac_status_is_read_only_and_install_refuses(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Linux'),patch.object(mac_app,'running_server') as probe:
   data=Path(folder)/'not-created';status=mac_app.status(data);self.assertFalse(status['supported']);self.assertFalse(data.exists());probe.assert_not_called()
   with self.assertRaisesRegex(ValueError,'direkt auf deinem Mac'):mac_app.install(data_dir=data)

 def test_stale_compiled_app_is_detected_after_source_update(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Linux'),patch.object(Path,'home',return_value=Path(folder)):
   root=Path(folder)/'repo';(root/'backend').mkdir(parents=True);host=root/'backend/mac_app_host.js';host.write_text('host version 1');(root/'backend/mac_voice.js').write_bytes(b'voice')
   app=Path(folder)/'Applications/Jarvis.app/Contents/Resources';app.mkdir(parents=True);marker=app/'jarvis-installation.json'
   marker.write_text(json.dumps({'marker':mac_app.MARKER,'root':str(root)}))
   self.assertTrue(mac_app.status(root=root)['installed']);self.assertTrue(mac_app.status(root=root)['update_required'])
   marker.write_text(json.dumps({'marker':mac_app.MARKER,'root':str(root),'host_sha256':hashlib.sha256(host.read_bytes()+b'voice').hexdigest()}))
   self.assertFalse(mac_app.status(root=root)['update_required'])
   host.write_text('host version 2');self.assertTrue(mac_app.status(root=root)['update_required'])

 def test_state_only_changes_ui_and_contains_no_credentials(self):
  with tempfile.TemporaryDirectory() as folder:
   result=mac_app.request_mode('core',folder);self.assertEqual(result['mode'],'core');path=Path(folder)/'mac-app/window-state.json';value=json.loads(path.read_text());self.assertEqual(set(value),{'mode','sequence'});self.assertEqual(path.stat().st_mode&0o777,0o600)
   for mode in ('main','full'):
    self.assertEqual(mac_app.request_mode(mode,folder)['mode'],mode)
   self.assertEqual(mac_app.request_mode(data_dir=folder)['mode'],'main')
   before=path.read_bytes()
   with self.assertRaises(ValueError):mac_app.request_mode('execute',folder)
   self.assertEqual(path.read_bytes(),before)

 def test_unrelated_service_is_not_mistaken_for_jarvis(self):
  with patch.object(mac_app,'_json',side_effect=[{'token':'synthetic-local-token'},{'settings':{},'capabilities':{}}]):self.assertFalse(mac_app.running_server())
  with patch.object(mac_app,'_json',side_effect=[{'token':'synthetic-local-token'},{'chat_revision':'dialog-3','settings':{},'capabilities':{}}]):self.assertTrue(mac_app.running_server())

 def test_existing_engine_is_reused_without_model_or_server_spawn(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'running_server',return_value=True),patch.object(mac_app.subprocess,'Popen') as spawn:
   ready=Path(folder)/'ready.json';mac_app.serve(ready);value=json.loads(ready.read_text());self.assertTrue(value['reused']);self.assertEqual(set(value),{'ready','reused','url'});self.assertEqual(value['url'],'http://127.0.0.1:8765/index.html?native_app=1');spawn.assert_not_called()

 def test_occupied_foreign_port_never_kills_a_process(self):
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'running_server',return_value=False),patch.object(mac_app,'_occupied',return_value=True),patch.object(mac_app.subprocess,'Popen') as spawn:
   with self.assertRaisesRegex(ValueError,'anderen Dienst'):mac_app.serve(Path(folder)/'ready.json')
   spawn.assert_not_called()

 def test_owned_runtime_is_cleaned_if_backend_start_fails(self):
  process=Mock();process.poll.return_value=None
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(mac_app,'running_server',return_value=False),patch.object(mac_app,'_occupied',return_value=False),patch('backend.storage.Store') as store,patch('backend.easy_setup.preflight',return_value='arm64'),patch('backend.easy_setup.read_installation',return_value=(Path('/installed/llama-server'),Path('/installed/model.gguf'))),patch.object(mac_app.subprocess,'Popen',return_value=process) as spawn,patch.object(mac_app.threading,'Thread'),patch('backend.server.main',side_effect=ValueError('start failed')):
   store.return_value.settings.return_value={'ai_provider':'llamacpp'}
   with self.assertRaisesRegex(ValueError,'start failed'):mac_app.serve(Path(folder)/'ready.json',data_dir=folder)
   process.terminate.assert_called_once();args=spawn.call_args.args[0];self.assertIn('/installed/model.gguf',args);self.assertNotIn('--open-browser',args)

 def test_package_is_local_and_foreign_apps_are_preserved(self):
  real_is_file=Path.is_file
  def is_file(path):return True if str(path) in {'/usr/bin/osacompile','/usr/bin/codesign'} else real_is_file(path)
  with tempfile.TemporaryDirectory() as folder,patch.object(mac_app.platform,'system',return_value='Darwin'),patch.object(Path,'is_file',autospec=True,side_effect=is_file):
   folder=Path(folder);root=folder/'repo';(root/'backend').mkdir(parents=True);(root/'backend/mac_app_host.js').write_bytes((mac_app.ROOT/'backend/mac_app_host.js').read_bytes());(root/'backend/mac_voice.js').write_bytes((mac_app.ROOT/'backend/mac_voice.js').read_bytes())
   target=folder/'Applications/Jarvis.app';(target/'Contents').mkdir(parents=True);private=target/'keep.txt';private.write_text('other app')
   with patch.object(mac_app.subprocess,'run') as compile:
    with self.assertRaisesRegex(ValueError,'andere App'):mac_app.install(target,root=root,data_dir=folder/'data')
    compile.assert_not_called();self.assertEqual(private.read_text(),'other app')
   private.unlink();(target/'Contents').rmdir();target.rmdir()
   def compiler(args,**kwargs):
    if args[0]=='/usr/bin/codesign':
     self.assertEqual(args[1:4],['--force','--sign','-']);return Mock(returncode=0)
    self.assertEqual(args[:4],['/usr/bin/osacompile','-s','-l','JavaScript']);self.assertFalse(kwargs.get('shell',False));built=Path(args[5]);(built/'Contents/MacOS').mkdir(parents=True);(built/'Contents/MacOS/applet').write_text('test fixture')
    with (built/'Contents/Info.plist').open('wb') as f:plistlib.dump({},f)
    code=Path(args[6]).read_text();self.assertNotIn('__JARVIS_CONFIG__',code);self.assertNotIn('/*__JARVIS_NATIVE_VOICE__*/',code);self.assertIn('requiresOnDeviceRecognition=true',code);self.assertIn(str(root),code)
    return Mock(returncode=0)
   with patch.object(mac_app.subprocess,'run',side_effect=compiler):
    result=mac_app.install(target,root=root,data_dir=folder/'data');self.assertEqual(result['path'],str(target));mac_app.install(target,root=root,data_dir=folder/'data')
   with (target/'Contents/Info.plist').open('rb') as f:metadata=plistlib.load(f)
   self.assertEqual(metadata['CFBundleIdentifier'],'local.jarvis.personal');self.assertIn('NSMicrophoneUsageDescription',metadata);self.assertEqual(len(list(target.parent.glob('Jarvis.app.previous-*'))),1)
   self.assertEqual(metadata['NSAppTransportSecurity'],{'NSAllowsLocalNetworking':True,'NSExceptionDomains':{'localhost':{'NSExceptionAllowsInsecureHTTPLoads':True,'NSIncludesSubdomains':False}}})
   marker=json.loads((target/'Contents/Resources/jarvis-installation.json').read_text());self.assertEqual(marker,{'marker':mac_app.MARKER,'root':str(root),'host_sha256':hashlib.sha256((root/'backend/mac_app_host.js').read_bytes()+(root/'backend/mac_voice.js').read_bytes()).hexdigest()})

if __name__=='__main__':unittest.main()
