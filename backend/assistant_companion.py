"""Real role-specific companion requests, reusing reviewed desktop and local jobs."""
import re
from .persona import greeting
from .dual_assistants import opening_goal,command_text

def actor(body):
 if not isinstance(body,dict) or not isinstance(body.get('actor'),str) or body.get('actor') not in {'qwen','dual'}:raise ValueError('Bitte Qwen oder Dual auswählen.')
 return body['actor']

def message(app,body,owner):
 mode=actor(body)
 if set(body)!={'actor','text'} or not isinstance(body['text'],str) or not 1<=len(body['text'].strip())<=2000:raise ValueError('Bitte eine Nachricht bis 2000 Zeichen eingeben.')
 text=body['text'].strip();hello=greeting(text)
 if hello:return {'reply':hello,'proposals':[],'pending':None,'conversation_only':True}
 from .connections import requested
 service=requested(text)
 if service:return {'reply':'Die persönlichen Apple-Verbindungen öffnest du im Verbindungsfenster, Sir.','view':'connections','service':service,'proposals':[]}
 value=command_text(text)
 if re.fullmatch(r'(?:stopp?|stoppe|abbrechen|auftrag stoppen)[.! ]*',value,re.I):
  app.desktop.stop();return {'reply':'Mac-Aktionen gestoppt, Sir.','proposals':[]}
 mouse=bool(re.match(r'^(?:bewege?|klicke?|tippe|drücke)\b',value,re.I) or re.search(r'\bmaus\b',value,re.I))
 if mouse:
  from .input_access import status
  access=status()
  if not access['trusted']:return {'reply':access['message'],'view':'mac-access','input_access':access,'proposals':[]}
 goal=opening_goal(text)
 if goal or mouse:
  data=app.desktop.prepare({'goal':goal or value})
  return {'reply':'Der konkrete Mac-Ablauf ist geprüft und wartet auf deinen Start, Sir.','desktop':data,'view':'desktop','proposals':[]}
 job=app.dual_assistants.submit({'mode':mode,'text':text},owner)
 return {'reply':'Dein Auftrag wird lokal bearbeitet, Sir.','assistant_job':job,'view':'assistant-job','proposals':[]}

def observe(app,body):
 actor(body)
 if set(body)-{'actor','text','image'}:raise ValueError('Unbekannte Bildfelder.')
 from .video_call import answer
 payload={'text':body.get('text'),'source':'screen'}
 if 'image' in body:payload['image']=body['image']
 else:payload['native_screen']=True
 # Existing local Vision OCR/classification, not a fictional general vision model.
 return answer(app,payload,identity='qwen')
