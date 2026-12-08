"""Bounded local assistant tools. Model choices are data, never shell commands."""
from .system_info import snapshot
from .system_check import explain
from .web_assistant import Page,fetch_public
from .web_routines import clean_url

class ToolRegistry:
 max_steps=3
 def __init__(self,app):self.app=app
 def catalogue(self):
  def schema(properties,required):return {'type':'object','properties':properties,'required':required,'additionalProperties':False}
  return [
   {'name':'connections_status','description':'Prüft nur die ausdrücklich aktivierten Mail-/Kalender-/Erinnerungen-Freigaben. Keine Mailtexte lesen oder Aktionen ausführen. Für persönliche Daten den Verbindungen-Dialog öffnen.','parameters':schema({},[])},
   {'name':'web_search','description':'Aktuelle öffentliche Internetquellen lesen. Keine Anmeldung oder Website-Klicks.','parameters':schema({'query':{'type':'string','minLength':1,'maxLength':1000}},['query'])},
   {'name':'system_status','description':'Tatsächlichen Systemzustand des Jarvis-Rechners lesen.','parameters':schema({},[])},
   {'name':'desktop_prepare','description':'Mac-Aktion als geprüften Ablauf vorbereiten. Führt sie nicht aus; eine menschliche Bestätigung ist erforderlich.','parameters':schema({'goal':{'type':'string','minLength':1,'maxLength':600}},['goal'])},
   {'name':'web_read','description':'Eine konkrete öffentliche HTTPS-Webseite tatsächlich lesen, etwa nach einer Suche.','parameters':schema({'url':{'type':'string','maxLength':2200}},['url'])},
   {'name':'browser_inspect','description':'Den vom Nutzer ausdrücklich verbundenen Safari-Tab und sichtbare Bedienelemente lesen. Keine Passwörter oder Feldwerte. Zuerst vor einer Browseraktion verwenden.','parameters':schema({},[])},
   {'name':'browser_prepare','description':'Genau einen Klick oder eine Texteingabe auf dem zuvor gelesenen Safari-Tab vorbereiten. Nur echte ref aus browser_inspect verwenden. Ausführung erst nach menschlicher Bestätigung. Bei click text leer lassen.','parameters':schema({'action':{'type':'string','enum':['click','fill']},'ref':{'type':'string','maxLength':8},'text':{'type':'string','maxLength':2000}},['action','ref','text'])},
   {'name':'routines_status','description':'Tatsächlich gespeicherte Website-Prüfungen samt Ergebnissen und Zeitplan lesen.','parameters':schema({},[])},
   {'name':'app_inspect','description':'Beschriftungen und Bedienelemente einer bereits geöffneten Mac-App lesen. Braucht Bedienungshilfen. Danach desktop_prepare für einen bestätigten Klick auf eine gelesene Beschriftung verwenden.','parameters':schema({'app':{'type':'string','minLength':1,'maxLength':80}},['app'])}
  ]
 def execute(self,name,args,owner='local'):
  if not isinstance(args,dict):raise ValueError('Werkzeugargumente müssen ein Objekt sein.')
  if name=='connections_status':
   if args:raise ValueError('Verbindungsstatus braucht keine Argumente.')
   return {'services':self.app.connections.status()['services'],'view':'connections','reply':'Die vorhandenen Freigaben sind geprüft. Persönliche Einträge werden nur im Verbindungen-Dialog nach deiner Auswahl geladen.'}
  if name=='app_inspect':
   if set(args)!={'app'} or not isinstance(args['app'],str) or not 1<=len(args['app'])<=80:raise ValueError('Bitte eine konkrete App nennen.')
   from .input_access import inspect_app
   return inspect_app(args['app'])
  if name in {'browser_inspect','routines_status'}:
   if args:raise ValueError('Dieses Werkzeug benötigt keine Argumente.')
   if name=='browser_inspect':return self.app.browser_workspace.inspect(owner)
   return self.app.web_routines.list()
  if name=='browser_prepare':return self.app.browser_workspace.prepare(args,owner)
  if name=='web_read':
   if set(args)!={'url'}:raise ValueError('Nur die Webseitenadresse angeben.')
   if not self.app.store.settings().get('web_enabled',True):raise ValueError('Internetrecherche ist ausgeschaltet.')
   url=clean_url(args['url']);html,final=fetch_public(url);clean_url(final);page=Page();page.feed(html)
   text=' '.join(' '.join(page.text).split())[:5000]
   if not text:raise ValueError('Die Seite lieferte keinen lesbaren Text.')
   return {'reply':text,'url':final,'sources':[{'url':final,'title':final}],'read_only':True}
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
