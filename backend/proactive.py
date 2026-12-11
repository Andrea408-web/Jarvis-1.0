"""Opt-in local notices. Only preferences persist; private notices stay in RAM.

Mail importance is an editable keyword rule, never an invented model assessment.
No mailbox contents, desktop screenshots or notification databases are accessed.
"""
import copy,hashlib,json,re,secrets,threading,time
from datetime import datetime,timedelta
from pathlib import Path

DEFAULT={'enabled':False,'calendar':True,'mail':False,'details':False,'background':False,'followup':True,'lead_minutes':10,'quiet':True,'quiet_start':'22:00','quiet_end':'08:00','keywords':['dringend','Frist','Terminänderung','Sicherheit','Mahnung']}


class Proactive:
 def __init__(self,app,clock=lambda:datetime.now().astimezone(),monotonic=time.monotonic):
  self.app=app;self.clock=clock;self.monotonic=monotonic;self.path=Path(app.store.data_dir)/'proactive-preferences.json';self.lock=threading.RLock();self.scan_lock=threading.Lock();self.halt=threading.Event();self.worker=None
  self.config=copy.deepcopy(DEFAULT)
  try:self.config=self._validate(json.loads(self.path.read_text()))
  except (OSError,ValueError,TypeError):pass
  self.revision=0;self.queue=[];self.seen=set();self.mail_seen=None;self.last_check=None;self.next_scan=0;self.last_spoken=None;self.delivery_after=0;self.errors={}

 def _validate(self,body):
  if not isinstance(body,dict) or set(body)!=set(DEFAULT):raise ValueError('Bitte die vollständigen Hinweis-Einstellungen angeben.')
  for k in ['enabled','calendar','mail','details','background','followup','quiet']:
   if type(body[k])is not bool:raise ValueError('Bitte die Hinweise ausdrücklich ein- oder ausschalten.')
  if type(body['lead_minutes'])is not int or body['lead_minutes'] not in {5,10,15,30}:raise ValueError('Terminvorlauf: 5, 10, 15 oder 30 Minuten.')
  for k in ['quiet_start','quiet_end']:
   if not isinstance(body[k],str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',body[k]):raise ValueError('Ruhezeit als HH:MM angeben.')
  words=body['keywords']
  if not isinstance(words,list) or len(words)>20 or any(not isinstance(w,str) or not 2<=len(w.strip())<=60 or any(ord(c)<32 for c in w) for w in words):raise ValueError('Bis zu 20 Wichtigkeitswörter mit je 2–60 Zeichen angeben.')
  value=copy.deepcopy(body);value['keywords']=list(dict.fromkeys(w.strip() for w in words))
  if value['enabled'] and not (value['calendar'] or value['mail']):raise ValueError('Wähle mindestens Termine oder neue Mails aus.')
  if value['enabled'] and value['mail'] and not value['keywords']:raise ValueError('Lege mindestens ein Wichtigkeitswort für neue Mails fest.')
  return value

 def configure(self,body):
  value=self._validate(body);flags=self.app.store.settings()['connections_enabled']
  if value['enabled']:
   for service in ['calendar','mail']:
    if value[service] and not flags.get(service):raise ValueError('Verbinde zuerst '+('Apple Mail' if service=='mail' else 'Kalender')+' unter Werkzeuge → Verbindungen. Ohne Freigabe wird dort nichts gelesen.')
  with self.lock:
   self.path.parent.mkdir(parents=True,exist_ok=True);temp=self.path.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False));temp.chmod(0o600);temp.replace(self.path)
   if value!=self.config:self.queue.clear();self.seen.clear();self.mail_seen=None
   self.config=value;self.revision+=1;self.next_scan=0;self.errors={}
  return self.status()

 def disable(self):
  value=self.status()['settings'];value['enabled']=False;return self.configure(value)

 def quiet(self,now=None):
  c=self.config
  if not c['quiet']:return False
  t=(now or self.clock()).strftime('%H:%M');a,b=c['quiet_start'],c['quiet_end']
  return a==b or (a<=t<b if a<b else t>=a or t<b)

 def status(self):
  with self.lock:
   return {'settings':copy.deepcopy(self.config),'quiet_now':self.quiet(),'checking':self.scan_lock.locked(),'last_check':self.last_check,'queued':len(self.queue),'errors':dict(self.errors),'scope':'Nur freigegebene Apple-Mail-Betreffzeilen und Kalenderdaten; keine allgemeinen Mac-Mitteilungen. Uhrzeit des Jarvis-Servers. Erkennung wichtiger Mails anhand deiner Wörter, keine KI-Garantie.'}

 @staticmethod
 def key(*parts):return hashlib.sha256(json.dumps(parts,ensure_ascii=False).encode()).hexdigest()

 def _add(self,key,source,text,expires,revision):
  with self.lock:
   if revision!=self.revision or not self.config['enabled'] or key in self.seen:return
   self.seen.add(key)
   if len(self.seen)>2000:self.seen={x['key'] for x in self.queue}|{key}
   self.queue.append({'id':secrets.token_urlsafe(24),'key':key,'source':source,'text':text[:650],'expires':expires,'lease':None,'after':0})
   self.queue=self.queue[-20:]

 def tick(self,force=False):
  with self.lock:
   if not self.config['enabled'] or not force and self.monotonic()<self.next_scan:return self.status()
   revision=self.revision;c=copy.deepcopy(self.config);self.next_scan=self.monotonic()+120
  if not self.scan_lock.acquire(blocking=False):return self.status()
  errors={};now=self.clock()
  try:
   flags=self.app.store.settings()['connections_enabled']
   if c['calendar']:
    try:
     if not flags.get('calendar'):raise ValueError('Kalenderfreigabe fehlt. Bitte unter Verbindungen prüfen.')
     data=self.app.connections.list('calendar','proactive-read-only')
     for row in data['items']:
      try:start=datetime.fromisoformat(row['start'].replace('Z','+00:00'))
      except (ValueError,TypeError):continue
      if start.tzinfo is None:continue
      seconds=(start-now).total_seconds()
      if 0<seconds<=c['lead_minutes']*60:
       minutes=max(1,int((seconds+59)//60));subject=(' „'+row['title'][:140]+'“') if c['details'] else ''
       text='Sir, entschuldige die Unterbrechung. Dein Termin'+subject+' beginnt in '+str(minutes)+' Minute'+('n' if minutes!=1 else '')+'. Möchtest du den Kalender ansehen?'
       self._add(self.key('calendar',row['calendar'],row['title'],row['start']),'calendar',text,start,revision)
    except Exception:errors['calendar']='Kalender konnte nicht geprüft werden. Prüfe App und Automation-Freigabe; es wurde kein Termin erfunden.'
   if c['mail']:
    try:
     if not flags.get('mail'):raise ValueError('Mailfreigabe fehlt.')
     # The existing adapter returns metadata only. No mail body or AI prompt.
     data=self.app.connections.list('mail','proactive-read-only');records=[]
     with self.app.connections.lock:
      for row in data['items']:
       ref=self.app.connections.refs.get(row['id'])
       if ref:records.append(dict(ref['item']))
     found={self.key('mail',r['account_id'],r['message_id'] or r['native_id']) for r in records}
     with self.lock:
      baseline=self.mail_seen
      if revision==self.revision:self.mail_seen=found if baseline is None else (baseline|found)
      if self.mail_seen and len(self.mail_seen)>4000:self.mail_seen=found
     if baseline is not None:
      important=[r for r in records if self.key('mail',r['account_id'],r['message_id'] or r['native_id']) not in baseline and any(w.casefold() in r['subject'].casefold() for w in c['keywords'])]
      if important:
       subjects=' '+('; '.join('„'+r['subject'][:100]+'“' for r in important[:2])+'.') if c['details'] else ''
       text='Sir, entschuldige die Unterbrechung. '+('Eine neue Mail könnte wichtig sein.' if len(important)==1 else str(len(important))+' neue Mails könnten wichtig sein.')+subjects+(' Ihr Betreff passt zu deinen Wichtigkeitswörtern.' if len(important)==1 else ' Ihre Betreffzeilen passen zu deinen Wichtigkeitswörtern.')+' Soll ich deine Mails zeigen?'
       self._add(self.key('batch',*sorted(self.key(r['account_id'],r['message_id'] or r['native_id']) for r in important)),'mail',text,now+timedelta(hours=24),revision)
    except Exception:errors['mail']='Mail konnte nicht geprüft werden. Prüfe App und Automation-Freigabe; es wurde keine wichtige Nachricht behauptet.'
   with self.lock:
    if revision==self.revision:self.last_check=now.isoformat();self.errors=errors
  finally:self.scan_lock.release()
  return self.status()

 def take(self,body):
  if not isinstance(body,dict) or set(body)!={'client','kind'} or not isinstance(body['kind'],str) or body['kind'] not in {'browser','native'} or not isinstance(body['client'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,80}',body['client']):raise ValueError('Ungültiger Hinweis-Empfänger.')
  with self.lock:
   now=self.clock();mono=self.monotonic();flags=self.app.store.settings()['connections_enabled']
   # An expired delivery is discarded instead of risking a second spoken copy.
   self.queue=[e for e in self.queue if e['expires']>now and flags.get(e['source']) and (not e['lease'] or e['lease']['until']>mono)]
   if not self.config['enabled'] or mono<self.delivery_after or self.quiet(now) or self.config['background']!=(body['kind']=='native') or self.last_spoken is not None and mono-self.last_spoken<300:return {'notice':None}
   if any(e['lease'] for e in self.queue):return {'notice':None}
   for e in self.queue:
    if e['after']>mono:continue
    if e['source']=='calendar':
     minutes=max(1,int(((e['expires']-now).total_seconds()+59)//60));e['text']=re.sub(r' beginnt in \d+ Minuten?\. Möchtest du den Kalender ansehen\?$', ' beginnt in '+str(minutes)+' Minute'+('n' if minutes!=1 else '')+'. Möchtest du den Kalender ansehen?',e['text'])
    e['lease']={'client':body['client'],'until':mono+300};e['delivered_to']=body['client']
    return {'notice':{**{k:e[k] for k in ['id','source','text']},'expires_at':e['expires'].isoformat()}}
   return {'notice':None}

 def acknowledge(self,body):
  if not isinstance(body,dict) or set(body)!={'id','client','result'} or not isinstance(body['result'],str) or body['result'] not in {'spoken','dismissed','blocked'} or not isinstance(body['id'],str) or not isinstance(body['client'],str):raise ValueError('Ungültige Hinweis-Bestätigung.')
  with self.lock:
   event=next((e for e in self.queue if e['id']==body['id'] and (e['lease'] and e['lease']['client']==body['client'] or body['result'] in {'spoken','dismissed'} and e.get('delivered_to')==body['client'])),None)
   if not event:return {'accepted':False}
   if body['result']=='blocked':event['lease']=None;event['after']=self.monotonic()+300;self.delivery_after=self.monotonic()+300
   else:
    self.queue.remove(event)
    if body['result']=='spoken':self.last_spoken=self.monotonic()
   return {'accepted':True}

 def start(self):
  if self.worker and self.worker.is_alive():return
  self.halt.clear();self.worker=threading.Thread(target=self._loop,daemon=True,name='jarvis-local-notices');self.worker.start()
 def _loop(self):
  while not self.halt.wait(15):
   try:self.tick()
   except Exception:pass
 def close(self):
  self.halt.set()
  if self.worker and self.worker is not threading.current_thread():self.worker.join(timeout=1)
  with self.lock:self.revision+=1;self.queue.clear();self.mail_seen=None;self.seen.clear()
