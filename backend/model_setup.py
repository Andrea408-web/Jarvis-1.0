"""One explicitly approved optional local-model installation, with observable progress."""
import threading
from . import qwen_runtime

class ModelSetup:
 def __init__(self):self.lock=threading.RLock();self.cancel_event=threading.Event();self.worker=None;self.state={'state':'idle','message':'Kein zusätzlicher Modelldownload läuft.'}
 def status(self):
  with self.lock:return dict(self.state)
 def start(self,body):
  if not isinstance(body,dict) or set(body)!={'approved'} or body['approved']is not True:raise ValueError('Den zusätzlichen Download bitte ausdrücklich bestätigen.')
  with self.lock:
   if self.worker and self.worker.is_alive():raise ValueError('Die Modelleinrichtung läuft bereits.')
   self.cancel_event=threading.Event();self.state={'state':'running','message':'Offizielle Modellmetadaten werden geprüft …'}
   self.worker=threading.Thread(target=self._run,daemon=True,name='jarvis-model-install');self.worker.start();return dict(self.state)
 def _run(self):
  def progress(message):
   with self.lock:self.state={'state':'running','message':message}
  try:
   result=qwen_runtime.install(approved=True,progress=progress,cancel=self.cancel_event)
   with self.lock:self.state={'state':'done','message':result['message'],'restart_required':True}
  except Exception as error:
   # Runtime's public failures contain no credentials or arbitrary command output.
   with self.lock:self.state={'state':'cancelled' if self.cancel_event.is_set() else 'error','message':str(error) if isinstance(error,ValueError) else 'Die optionale Modelleinrichtung ist fehlgeschlagen. Die bisherige Installation bleibt erhalten.'}
 def cancel(self):
  self.cancel_event.set()
  with self.lock:
   if self.worker and self.worker.is_alive():self.state['message']='Abbruch angefordert. Ein bereits laufender begrenzter Download kann noch auslaufen; die Auswahl wird dann nicht aktiviert.'
   return dict(self.state)
 def stop(self):self.cancel_event.set()
