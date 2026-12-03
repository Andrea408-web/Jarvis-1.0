"""Explicit local Qwen identity. No model download, arbitrary tool rights or cloud fallback."""
import re
from pathlib import Path

def requested(text):
 return bool(isinstance(text,str) and re.fullmatch(r'(?:(?:hey|hallo)[, ]+)?(?:(?:jarvis|astra|aeris)[, :]+)?(?:(?:bitte )?(?:wechsle|wechsel(?:e)?|werde|schalte|aktiviere|öffne)(?: bitte)?(?: die verbindung)?(?: zu| auf| den| in den)?\s+)(?:qwen|quen|quwen)(?:[- ]modus)?[.! ]*',text.strip(),re.I))

def select(app):
 from .small_model import locate
 _,model=locate()
 from .qwen_runtime import resolve_selected_model
 model=resolve_selected_model(model)
 if 'qwen' not in Path(model).name.lower():raise ValueError('Das eingerichtete Modell ist nicht als Qwen erkennbar. Kein anderer Anbieter wurde gestartet.')
 from .llamacpp import status
 state=status()
 if not state.get('ok'):raise ValueError(state.get('message') or 'Die lokale Qwen-Engine läuft noch nicht. Bitte Jarvis mit der lokalen KI starten.')
 app.store.update_settings({'assistant_identity':'qwen','ai_provider':'llamacpp','cloud_enabled':False})
 return {'reply':'Qwen ist ausgewählt, Sir. Textantworten werden von deiner vorhandenen lokalen KI berechnet. Du kannst mit mir recherchieren, den verbundenen Safari-Tab lesen und bestätigte Browser- oder Mac-Aktionen vorbereiten. Meine Stimme bleibt lokal.','view':'qwen','proposals':[],'pending':None,'local_model':Path(model).name}
