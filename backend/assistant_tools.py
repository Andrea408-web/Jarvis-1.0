"""Bounded local assistant tools. Model choices are data, never shell commands."""
from .system_info import snapshot
from .system_check import explain

class ToolRegistry:
 def __init__(self,app):self.app=app
 def catalogue(self):
  def schema(properties,required):return {'type':'object','properties':properties,'required':required,'additionalProperties':False}
  return [
   {'name':'web_search','description':'Aktuelle öffentliche Internetquellen lesen. Keine Anmeldung oder Website-Klicks.','parameters':schema({'query':{'type':'string','minLength':1,'maxLength':1000}},['query'])},
   {'name':'system_status','description':'Tatsächlichen Systemzustand des Jarvis-Rechners lesen.','parameters':schema({},[])},
   {'name':'desktop_prepare','description':'Mac-Aktion als geprüften Ablauf vorbereiten. Führt sie nicht aus; eine menschliche Bestätigung ist erforderlich.','parameters':schema({'goal':{'type':'string','minLength':1,'maxLength':600}},['goal'])}
  ]
 def execute(self,name,args,owner='local'):
  if not isinstance(args,dict):raise ValueError('Werkzeugargumente müssen ein Objekt sein.')
  if name=='system_status':
   if args:raise ValueError('Systemstatus benötigt keine Argumente.')
   return explain(snapshot(self.app.store.data_dir))
  if name not in {'web_search','desktop_prepare'}:raise ValueError('Dieses Werkzeug ist nicht freigegeben.')
  key,limit=('query',1000) if name=='web_search' else ('goal',600)
  if set(args)!={key} or not isinstance(args[key],str) or not 1<=len(args[key].strip())<=limit:raise ValueError('Ungültige Werkzeugargumente.')
  if name=='web_search':
   if not self.app.store.settings().get('web_enabled',True):raise ValueError('Internetrecherche ist ausgeschaltet.')
   result=self.app.web.answer({'kind':'web','query':args[key].strip()})
   return {'reply':str(result.get('reply',''))[:5000],'sources':result.get('sources',[])[:4]}
  result=self.app.desktop.prepare({'goal':args[key].strip()})
  return {'reply':'Der Desktop-Ablauf ist vorbereitet. Keine Aktion wurde ausgeführt. Bitte Schritte prüfen und ausdrücklich bestätigen.','requires_confirmation':True,'desktop':result}
