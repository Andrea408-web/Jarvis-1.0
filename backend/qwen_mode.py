"""Explicit local Qwen identity. No model download, arbitrary tool rights or cloud fallback."""
import re

def requested(text):
 return bool(isinstance(text,str) and re.fullmatch(r'(?:(?:hey|hallo)[, ]+)?(?:(?:jarvis|astra|aeris)[, :]+)?(?:(?:bitte )?(?:wechsle|wechsel(?:e)?|werde|schalte|aktiviere|öffne)(?: bitte)?(?: die verbindung)?(?: zu| auf| den| in den)?\s+)(?:qwen|quen|quwen|gwen|kwen)(?:[- ](?:modus|mode|ansicht))?[.! ]*',text.strip(),re.I))

def select(app,identity='qwen'):
 if not isinstance(identity,str) or identity not in {'qwen','jarvis'}:raise ValueError('Bitte Jarvis oder Qwen wählen.')
 # A view switch must not depend on model files, a running engine or voice setup.
 app.store.update_settings({'assistant_identity':identity,'ai_provider':'llamacpp','cloud_enabled':False})
 dialogue=getattr(app,'dialogue',None)
 if dialogue is not None:dialogue.clear()
 return {'reply':identity.upper()+' ist geöffnet, Sir. Der Wechsel lädt nichts herunter. Antworten und Stimme verwenden deine vorhandene lokale Einrichtung.','view':identity,'proposals':[],'pending':None,'download_started':False}
