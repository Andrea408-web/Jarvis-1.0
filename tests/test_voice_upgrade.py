import hashlib
from pathlib import Path
import tempfile
import unittest
from tools import voice_upgrade_bootstrap as upgrade

class UpgradeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.files={name:('new '+name).encode() for name in upgrade.ALLOWED}
        self.manifest={}
        for name,data in self.files.items():
            old=None if name in {'backend/natural_voice.py','backend/hub.py','frontend/mini-hub.js','docs/NATUERLICHE-STIMME.md'} else ('old '+name).encode()
            self.manifest[name]={'before':hashlib.sha256(old).hexdigest() if old else None,'after':hashlib.sha256(data).hexdigest()}
            if old:
                path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(old)
        model=self.root/'.jarvis/model.gguf';model.parent.mkdir(exist_ok=True);model.write_bytes(b'unchanged text model')
        (self.root/'.env').write_text('fake-test-secret-not-to-copy')

    def test_only_small_patch_written_text_model_and_settings_not_touched(self):
        called=[]
        backup=upgrade.apply(self.root,self.files,self.manifest,lambda root:called.append(root))
        self.assertEqual(called,[self.root.resolve()])
        self.assertEqual((self.root/'.jarvis/model.gguf').read_bytes(),b'unchanged text model')
        self.assertEqual((self.root/'.env').read_text(),'fake-test-secret-not-to-copy')
        self.assertFalse((backup/'.env').exists())
        for name,data in self.files.items():self.assertEqual((self.root/name).read_bytes(),data)

    def test_failed_install_restores_original_files_and_removes_new_modules(self):
        def fail(root):raise ValueError('test install failed')
        with self.assertRaises(ValueError):upgrade.apply(self.root,self.files,self.manifest,fail)
        for name,metadata in self.manifest.items():
            path=self.root/name
            if metadata['before'] is None:self.assertFalse(path.exists())
            else:self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),metadata['before'])

    def test_custom_files_refused_without_any_download_or_overwrite(self):
        path=self.root/'frontend/app.js';path.write_text('my custom changes')
        self.assertFalse(upgrade.compatible(self.root,self.files,self.manifest))
        with self.assertRaises(ValueError):upgrade.apply(self.root,self.files,self.manifest,lambda root:self.fail('must not install'))
        self.assertEqual(path.read_text(),'my custom changes')

    def test_rollback_keeps_concurrent_user_edits(self):
        def fail(root):
            (root/'frontend/app.js').write_text('concurrent edit')
            raise ValueError('test failure')
        with self.assertRaises(ValueError):upgrade.apply(self.root,self.files,self.manifest,fail)
        self.assertEqual((self.root/'frontend/app.js').read_text(),'concurrent edit')

    def test_new_quest_launcher_is_executable(self):
        name='VR-Quest-verbinden.command';path=self.root/name;path.unlink()
        self.manifest[name]['before']=None
        upgrade.apply(self.root,self.files,self.manifest,lambda root:None)
        self.assertEqual(path.stat().st_mode&0o777,0o755)

    def test_retired_files_are_backed_up_removed_and_can_be_updated_again(self):
        name='frontend/astra.js';self.files[name]=b'';self.manifest[name].update(remove=True,after=hashlib.sha256(b'').hexdigest())
        backup=upgrade.apply(self.root,self.files,self.manifest,lambda root:None)
        self.assertFalse((self.root/name).exists());self.assertEqual((backup/name).read_bytes(),('old '+name).encode());self.assertTrue(upgrade.compatible(self.root,self.files,self.manifest))

    def test_retired_files_return_on_failure(self):
        name='frontend/astra.js';self.files[name]=b'';self.manifest[name].update(remove=True,after=hashlib.sha256(b'').hexdigest())
        def fail(root):raise ValueError('installation failed')
        with self.assertRaises(ValueError):upgrade.apply(self.root,self.files,self.manifest,fail)
        self.assertEqual((self.root/name).read_bytes(),('old '+name).encode())

class GeneratedPackageTests(unittest.TestCase):
    def test_packaged_helper_contains_current_patch_and_no_model_weights(self):
        import ast
        import zipfile
        root=Path(__file__).resolve().parents[1]
        script=(root/'JARVIS-Stimme-nachruesten.command').read_text()
        source=script.split("<<'JARVIS_VOICE_PYTHON'\n",1)[1].split('\nJARVIS_VOICE_PYTHON\n',1)[0]
        values={}
        for node in ast.parse(source).body:
            if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in {'PAYLOAD_B64','PAYLOAD_SHA'}:
                values[node.targets[0].id]=ast.literal_eval(node.value)
        files,manifest=upgrade.payload_files(values['PAYLOAD_B64'],values['PAYLOAD_SHA'])
        for name,data in files.items():
            self.assertEqual(data,b'' if manifest[name].get('remove') else (root/name).read_bytes())
            if name.endswith('.md') and not manifest[name].get('remove'):self.assertTrue(data.startswith(b'#'),name+' must contain the documentation, not program source')
        # Source-only updater budget (2 MB, including public music/source cards and inline 3D studio/viewer): includes offline helpers, licensed renderer, anatomical surface and bounded 3D workshop, TV/USB and Web-Anruf source helpers; no model weights.
        self.assertLess(len(script),2300000)
        with zipfile.ZipFile(root/'updates/JARVIS-Stimme-Nachruestung.zip') as archive:
            self.assertEqual(archive.read('JARVIS-Stimme-nachruesten.command'),script.encode())
            self.assertFalse(any(name.endswith(('.onnx','.gguf')) for name in archive.namelist()))


class AstraPackageTests(unittest.TestCase):
    def test_source_package_disables_downloads_and_accepts_last_shipped_version(self):
        import ast,zipfile,subprocess
        root=Path(__file__).resolve().parents[1];script=(root/'JARVIS-Programm-aktualisieren.command').read_text()
        self.assertIn('JARVIS_SOURCE_ONLY=1 JARVIS_VOICE_HELPER_DIR=',script)
        source=script.split("<<'JARVIS_VOICE_PYTHON'\n",1)[1].split('\nJARVIS_VOICE_PYTHON\n',1)[0];values={}
        for node in ast.parse(source).body:
            if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in {'PAYLOAD_B64','PAYLOAD_SHA'}:values[node.targets[0].id]=ast.literal_eval(node.value)
        files,manifest=upgrade.payload_files(values['PAYLOAD_B64'],values['PAYLOAD_SHA'])
        for ref in ['b656940','67359f7','3410504','d844bd6','4a2686c','5bfc4a2','3491a96','644ce60','d12c6f1','dc8042a','738254d','ce9d9db', 'c250e9d', '319bbf0', 'bd25f17', '5adc781', '033bd2f', '613dc4d', '306ed26', '5820c91', 'a6e40dd', '1a09c7f', 'df14036', 'c00b033', '399910c', '7f2ca10', '90e2ccc', '2c0aaa2', '28717ce', '51bf9fb', 'dcb3763', '5aaaef4', 'ab06d2d', '457a8d3', '7670bf3', 'f9d0c3b','7e29ee2','8ece6ee','31602bf','e4bcef0','b635c4e','c8a755f','683e271','966e26c','64067d2','de0678b','472560d','092f6eb','7d7a34e','7c045d5','d26ac7d','3e4d3e4','34f959f','256f8c1','4510dc2','bd17dfd','9bf0a4e','539bd30','a3f3b3c','694bafc','89c5df1','57a5af3']:
            with self.subTest(ref=ref),tempfile.TemporaryDirectory() as folder:
                target=Path(folder)
                for name in files:
                    old=subprocess.run(['git','show',ref+':'+name],cwd=root,capture_output=True)
                    if old.returncode==0:
                        path=target/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(old.stdout)
                self.assertTrue(upgrade.compatible(target,files,manifest))
                upgrade.apply(target,files,manifest,lambda root:None)
                for name,data in files.items():
                    if manifest[name].get('remove'):self.assertFalse((target/name).exists())
                    else:self.assertEqual((target/name).read_bytes(),data)
        with zipfile.ZipFile(root/'updates/JARVIS-Programm-Update.zip') as archive:
            self.assertEqual(archive.read('JARVIS-Programm-aktualisieren.command'),script.encode());self.assertLess(sum(i.file_size for i in archive.infolist()),2300000)  # Source updater plus bundled docs; no model/runtime payload.

class SimpleSetupPackageTests(unittest.TestCase):
    def test_single_file_package_invokes_bounded_setup_and_fits_total_budget(self):
        import zipfile
        from backend.small_voice_setup import LIMIT
        root=Path(__file__).resolve().parents[1]
        script=(root/'JARVIS-Einfach-einrichten.command').read_bytes()
        self.assertIn(b'from backend.small_voice_setup import install',script)
        self.assertNotIn(b'JARVIS_SOURCE_ONLY=1 JARVIS_VOICE_HELPER_DIR=',script)
        self.assertNotIn(b'from backend.natural_voice import install',script)
        package=root/'updates/JARVIS-Einfach-Update.zip'
        self.assertLess(package.stat().st_size+LIMIT,100000000)
        with zipfile.ZipFile(package)as archive:
            self.assertEqual(archive.read('JARVIS-Einfach-einrichten.command'),script)
            self.assertEqual(sum(name.endswith('.command')for name in archive.namelist()),1)
            self.assertFalse(any(name.endswith(('.onnx','.gguf'))for name in archive.namelist()))
