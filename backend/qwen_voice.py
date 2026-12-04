"""A second local voice for Qwen, reusing Jarvis' verified speech engine.

Karlsson model: official checksum-pinned sherpa-onnx release; original model card linked.
No account, paid API, system voice, or replacement of Jarvis' Thorsten files.
"""
from pathlib import Path
import json,os,platform,shutil,tempfile,threading,uuid
from . import natural_voice as nv
PROFILE='karlsson-low'
MODEL_CARD='https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/karlsson/low/MODEL_CARD'
MODEL={'name':'vits-piper-de_DE-karlsson-low.tar.bz2','url':'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-de_DE-karlsson-low.tar.bz2','sha256':'5ba231af059746ac2052c9b7d7eaf116e07003dc6948066ab4f40951dca260af','maximum':70000000}
class QwenVoice(nv.NaturalVoice):
 def __init__(self,data_dir=None):
  super().__init__(data_dir);self.root=self.root.parent/'qwen-voice'
 def verify(self):
  try:record=super().verify()
  except (OSError,ValueError) as error:
   self.record=None;self.signatures=None
   raise ValueError('Qwens Karlsson-Stimme fehlt oder muss repariert werden. Unter Lokale Einrichtung auf Karlsson einrichten / wechseln tippen (67 MB).')from error
  if record.get('voice_profile')!=PROFILE:
   self.record=None;self.signatures=None
   raise ValueError('Bitte unter Lokale Einrichtung einmal Karlsson für Qwen einrichten (67 MB). Die vorherigen Stimmdateien bleiben erhalten.')
  return record
 def status(self):
  value=super().status();value.update(name='Karlsson · Qwen · lokal',profile=PROFILE,model_card=MODEL_CARD,license='Siehe originale Modellkarte',download_bytes=67100500,message='Karlsson ist eingerichtet: ruhigeres Tempo, sanfte Klangglättung und Aussprachehilfe für Sir.' if value['installed'] else 'Karlsson für Qwen einmal einrichten (67 MB). Jarvis behält Thorsten; vorhandene alte Stimmdateien bleiben erhalten.');return value
 def synthesize(self,text,preset='jarvis',request_id=None,background=False):
  from .voice_mix import soften,speech_text
  if not isinstance(text,str):raise ValueError('Bitte einen Text zum Vorlesen angeben.')
  return soften(super().synthesize(speech_text(text),'system' if preset=='jarvis' else preset,request_id=request_id,background=background))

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
  model_root=nv.extract_archive(archive,stage/'voice');model=model_root/'de_DE-karlsson-low.onnx';tokens=model_root/'tokens.txt';data=model_root/'espeak-ng-data'
  if not model.is_file() or not tokens.is_file() or not data.is_dir():raise ValueError('Das offizielle Qwen-Stimmenpaket ist unvollständig.')
  executable=stage/'engine/bin/sherpa-onnx-offline-tts';executable.parent.mkdir(parents=True);original=source._inside(record['executable']);shutil.copy2(original,executable)
  libs=original.parent.parent/'lib';shutil.copytree(libs,stage/'engine/lib',symlinks=False)
  nv.check_macho(executable,platform.machine());sample=stage/'voice-test.wav';nv.generate(executable,model,tokens,data,'Sör, ich prüfe die Webseite und öffne die Einstellungen.',sample,preset='system');sample.unlink()
  installed=root/('voice-'+uuid.uuid4().hex);stage.rename(installed)
  def moved(path):return installed/path.relative_to(stage)
  executable,model,tokens,data=map(moved,[executable,model,tokens,data]);files={str(p.relative_to(root)):nv.digest(p) for p in installed.rglob('*') if p.is_file()}
  result={'version':1,'voice_profile':PROFILE,'model_card':MODEL_CARD,'architecture':platform.machine(),'executable':str(executable.relative_to(root)),'model':str(model.relative_to(root)),'tokens':str(tokens.relative_to(root)),'data_dir':str(data.relative_to(root)),'files':files}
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
 def __init__(self,app):self.app=app;self.lock=threading.RLock();self.worker=None;self.state={'state':'idle','message':'Karlsson für Qwen benötigt einmalig 67 MB; Jarvis bleibt unverändert.'}
 def status(self):
  with self.lock:return dict(self.state)
 def start(self,body):
  if not isinstance(body,dict) or set(body)!={'approved_private_use'} or body['approved_private_use']is not True:raise ValueError('Download der gewählten Karlsson-Stimme für die private Nutzung bitte bestätigen; die originale Modellkarte ist verlinkt.')
  with self.lock:
   if self.worker and self.worker.is_alive():return dict(self.state)
   self.state={'state':'running','message':'Karlsson wird geprüft und für Qwen eingerichtet (67 MB). Jarvis-Stimme bleibt erhalten.'};self.worker=threading.Thread(target=self._run,daemon=True);self.worker.start();return dict(self.state)
 def _run(self):
  try:
   source=nv.NaturalVoice(self.app.store.data_dir)
   try:record=source.verify();compact=record.get('setup_profile')=='compact-under-100mb'
   except (OSError,ValueError,TypeError,KeyError):compact=True
   if compact:
    from .small_voice_setup import install as compact_install
    def progress(message):
     with self.lock:self.state={'state':'running','message':message}
    voice=compact_install(self.app.store.data_dir,progress)
    self.app.natural_voice.record=None;self.app.natural_voice.signatures=None
   else:voice=install(self.app.store.data_dir)
   voice.lock=self.app.natural_voice.lock;self.app.qwen_voice=voice
   with self.lock:self.state={'state':'done','message':'Fertig. Jarvis, Qwen und Dual können jetzt sprechen.'}
  except Exception as e:
   with self.lock:self.state={'state':'error','message':str(e) if isinstance(e,ValueError) else 'Die Einrichtung wurde unterbrochen. Bitte erneut auf Stimmen fertig einrichten tippen.'}


class ThorstenQwen:
 """Optional natural alternative, reusing installed Thorsten; no download or new speaker claim."""
 def __init__(self,app):self.app=app
 def synthesize(self,text,preset='jarvis',request_id=None,background=False):
  from .voice_mix import soften,speech_text
  if not isinstance(text,str):raise ValueError('Bitte einen Text zum Vorlesen angeben.')
  return soften(self.app.natural_voice.synthesize(speech_text(text),'system' if preset=='jarvis' else preset,request_id=request_id,background=background))
 def cancel(self,request_id):return self.app.natural_voice.cancel(request_id)
 def status(self):
  return {**self.app.natural_voice.status(),'name':'Thorsten · Qwen · ruhiges Profil','profile':'thorsten','message':'Vorhandene Thorsten-Stimme mit ruhigem Qwen-Sprechtempo. Kein neuer Sprecher und kein Download.'}

def speaker(app):
 store=getattr(app,'store',None)
 if store is not None and store.settings().get('qwen_voice_style')=='thorsten':return ThorstenQwen(app)
 return app.qwen_voice
