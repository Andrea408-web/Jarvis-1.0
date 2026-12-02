"""Real local daily summaries; scheduling requires a running server, never a fake notification."""
import json,re,threading
from datetime import datetime

class DailyBriefings:
 def __init__(self,app,clock=datetime.now):
  self.app=app;self.store=app.store;self.clock=clock;self.lock=threading.RLock();self.halt=threading.Event();self.worker=None
  with self.store._connect() as db:
   db.execute('CREATE TABLE IF NOT EXISTS daily_briefings(owner TEXT PRIMARY KEY,enabled INTEGER NOT NULL,hour TEXT NOT NULL,last_day TEXT NOT NULL,result TEXT NOT NULL)')
 def configure(self,body,owner):
  if not isinstance(body,dict) or set(body)!={'enabled','time'} or type(body['enabled'])is not bool or not isinstance(body['time'],str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',body['time']):raise ValueError('Bitte aktiv/inaktiv und eine Uhrzeit HH:MM angeben.')
  with self.lock,self.store._connect() as db:
   db.execute("INSERT INTO daily_briefings VALUES(?,?,?,'','{}') ON CONFLICT(owner) DO UPDATE SET enabled=excluded.enabled,hour=excluded.hour",(owner,int(body['enabled']),body['time']))
  return self.status(owner)
 def status(self,owner):
  with self.store._connect() as db:row=db.execute('SELECT * FROM daily_briefings WHERE owner=?',(owner,)).fetchone()
  return {'enabled':bool(row['enabled']) if row else False,'time':row['hour'] if row else '08:00','last_day':(row['last_day'] or None) if row else None,'result':json.loads(row['result']) if row else None,'message':'Zeit nach der Uhr des Jarvis-Servers. Automatische Briefings entstehen nur, solange dieser läuft; keine Push-Mitteilung versprochen.'}
 def create(self,owner):
  now=self.clock();today=now.date().isoformat();reminders=[]
  for item in self.store.reminders():
   if item.get('status')=='pending':reminders.append({'text':str(item.get('text',''))[:300],'due_at':item.get('due_at')})
  routines=self.app.web_routines.list()['routines'];checks=[{'title':r['title'],'state':r['state'],'message':r['message'],'last_run':r['last_run']} for r in routines[:10]]
  result={'day':today,'created_at':now.isoformat(timespec='seconds'),'reminders':reminders[:20],'website_checks':checks,'reply':'Guten Tag, Sir. '+str(len(reminders))+' offene Erinnerungen und '+str(len(routines))+' gespeicherte Website-Routinen. '+('Die letzten Prüfergebnisse stehen unten.' if checks else 'Es wurden keine aktuellen Nachrichten oder Wetterdaten abgerufen.')}
  with self.lock,self.store._connect() as db:
   db.execute("INSERT INTO daily_briefings VALUES(?,0,'08:00',?,?) ON CONFLICT(owner) DO UPDATE SET last_day=excluded.last_day,result=excluded.result",(owner,today,json.dumps(result)))
  return result
 def tick(self):
  now=self.clock()
  with self.store._connect() as db:rows=list(db.execute('SELECT owner,hour,last_day FROM daily_briefings WHERE enabled=1'))
  for row in rows:
   if row['last_day']!=now.date().isoformat() and now.strftime('%H:%M')>=row['hour']:self.create(row['owner'])
 def start(self):
  if self.worker and self.worker.is_alive():return
  self.halt.clear();self.worker=threading.Thread(target=self._loop,daemon=True,name='jarvis-daily-briefing');self.worker.start()
 def _loop(self):
  while not self.halt.wait(30):
   try:self.tick()
   except Exception:pass
 def stop(self):
  self.halt.set()
  if self.worker and self.worker is not threading.current_thread():self.worker.join(timeout=1)
