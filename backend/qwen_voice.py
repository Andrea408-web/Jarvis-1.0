"""A second local voice for Qwen, reusing Jarvis' verified speech engine.

Miro model: official sherpa-onnx release, CC BY-NC-SA4.0 (private/noncommercial).
No account, paid API, system voice, or replacement of Jarvis' Thorsten files.
"""
from pathlib import Path
import json,os,platform,shutil,tempfile,threading,uuid
from . import natural_voice as nv
MODEL={'name':'vits-piper-de_DE-miro-high.tar.bz2','url':'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-de_DE-miro-high.tar.bz2','sha256':'8226bb45d3684286981a55b3e0937e373f37673036a7eee27fc51def2d8c926d','maximum':70000000}
class QwenVoice(nv.NaturalVoice):
 def __init__(self,data_dir=None):
  super().__init__(data_dir);self.root=self.root.parent/'qwen-voice'
 def verify(self):
  try:return super().verify()
  except ValueError as e:raise ValueError('Qwens lokale Miro-Stimme fehlt oder muss repariert werden. In Jarvis unter Lokale Einrichtung einrichten.')from e
 def status(self):
  value=super().status();value.update(name='Miro · Qwen · lokal',license='CC BY-NC-SA 4.0',noncommercial=True,download_bytes=67160790,message='Separate Qwen-Stimme, lokal und für private Nutzung kostenfrei.' if value['installed'] else 'Qwens separate Stimme ist noch nicht eingerichtet. Jarvis behält seine bisherige Stimme.');return value

def _install(data_dir=None):
 if platform.system()!='Darwin':raise ValueError('Qwens lokale Stimme bitte direkt am Mac einrichten.')
 source=nv.NaturalVoice(data_dir);record=source.verify();voice=QwenVoice(data_dir);root=voice.root
 if root.is_symlink():raise ValueError('Der Sprachordner darf nicht umgeleitet sein.')
 root.mkdir(parents=True,exist_ok=True,mode=0o700)
 if voice.status()['installed']:return voice
 if shutil.disk_usage(root).free<500000000:raise ValueError('Für Qwens separate Stimme werden zur Einrichtung 500 MB freier Speicher benötigt.')
 previous=(root/'installed.json').read_bytes() if (root/'installed.json').is_file() else None;activated=False
 archive=nv.verified_download(MODEL,root/'downloads');stage=root/('build-'+uuid.uuid4().hex);stage.mkdir(mode=0o700);installed=None
 try:
  model_root=nv.extract_archive(archive,stage/'voice');model=model_root/'de_DE-miro-high.onnx';tokens=model_root/'tokens.txt';data=model_root/'espeak-ng-data'
  if not model.is_file() or not tokens.is_file() or not data.is_dir():raise ValueError('Das offizielle Qwen-Stimmenpaket ist unvollständig.')
  executable=stage/'engine/bin/sherpa-onnx-offline-tts';executable.parent.mkdir(parents=True);original=source._inside(record['executable']);shutil.copy2(original,executable)
  libs=original.parent.parent/'lib';shutil.copytree(libs,stage/'engine/lib',symlinks=False)
  nv.check_macho(executable,platform.machine());sample=stage/'voice-test.wav';nv.generate(executable,model,tokens,data,'Sir, hier spricht Qwen. Jarvis und ich sprechen nacheinander.',sample);sample.unlink()
  installed=root/('voice-'+uuid.uuid4().hex);stage.rename(installed)
  def moved(path):return installed/path.relative_to(stage)
  executable,model,tokens,data=map(moved,[executable,model,tokens,data]);files={str(p.relative_to(root)):nv.digest(p) for p in installed.rglob('*') if p.is_file()}
  result={'version':1,'architecture':platform.machine(),'executable':str(executable.relative_to(root)),'model':str(model.relative_to(root)),'tokens':str(tokens.relative_to(root)),'data_dir':str(data.relative_to(root)),'files':files}
  tmp=root/'installed.tmp';tmp.write_text(json.dumps(result));tmp.chmod(0o600);tmp.replace(root/'installed.json');activated=True;voice.verify();archive.unlink(missing_ok=True);return voice
 except BaseException:
  if stage.exists():shutil.rmtree(stage)
  # Keep a previously working manifest/model; incomplete new data is never selected.
  if activated:
   if previous is None:(root/'installed.json').unlink(missing_ok=True)
   else:(root/'installed.json').write_bytes(previous)
  if installed is not None:shutil.rmtree(installed,ignore_errors=True)
  raise
def install(data_dir=None):
 if platform.system()!='Darwin':raise ValueError('Qwens Stimme direkt am Mac einrichten.')
 import fcntl
 root=QwenVoice(data_dir).root
 if root.is_symlink():raise ValueError('Der Sprachordner darf nicht umgeleitet sein.')
 root.mkdir(parents=True,exist_ok=True,mode=0o700)
 fd=os.open(root/'install.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise ValueError('Qwens Stimme wird bereits eingerichtet.')from None
  return _install(data_dir)
 finally:os.close(fd)

class QwenVoiceSetup:
 def __init__(self,app):self.app=app;self.lock=threading.RLock();self.worker=None;self.state={'state':'idle','message':'Qwen benötigt eine separate lokale Stimmdatei (67 MB).'}
 def status(self):
  with self.lock:return dict(self.state)
 def start(self,body):
  if not isinstance(body,dict) or set(body)!={'approved_private_use'} or body['approved_private_use']is not True:raise ValueError('Download und private Nutzung der CC BY-NC-SA-Stimme bitte ausdrücklich bestätigen.')
  with self.lock:
   if self.worker and self.worker.is_alive():return dict(self.state)
   self.state={'state':'running','message':'Qwens separate Stimme wird geprüft und lokal eingerichtet (67 MB). Jarvis-Stimme bleibt erhalten.'};self.worker=threading.Thread(target=self._run,daemon=True);self.worker.start();return dict(self.state)
 def _run(self):
  try:
   voice=install(self.app.store.data_dir);voice.lock=self.app.natural_voice.lock;self.app.qwen_voice=voice
   with self.lock:self.state={'state':'done','message':'Qwens eigene lokale Stimme ist eingerichtet. Du kannst sie jetzt testen.'}
  except Exception as e:
   with self.lock:self.state={'state':'error','message':str(e) if isinstance(e,ValueError) else 'Qwens Stimme konnte nicht eingerichtet werden. Jarvis-Stimme bleibt erhalten.'}
