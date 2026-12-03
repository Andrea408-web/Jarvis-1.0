"""Local persisted website monitoring/reminders. No credentials, account clicks or browser control."""
import hashlib
import json
import re
import secrets
import threading
import time
from urllib.parse import urlsplit, urlunsplit, parse_qsl
from .web_assistant import Page, fetch_public, public_url

KINDS={'availability','change','reminder','contains'}


def clean_url(value):
    if not isinstance(value,str):raise ValueError('Bitte eine öffentliche HTTPS-Webseite eingeben.')
    value=value.strip()
    if value and '://' not in value:value='https://'+value
    if not public_url(value):raise ValueError('Nur öffentliche HTTPS-Webseiten, keine lokalen Geräte oder Zugangsdaten.')
    p=urlsplit(value)
    if any(re.search(r'(?:^|_)(?:token|secret|password|api_key|session|auth)(?:$|_)',key,re.I) for key,_ in parse_qsl(p.query)):
        raise ValueError('Bitte einen öffentlichen Link ohne Schlüssel oder Sitzungsdaten verwenden.')
    return urlunsplit((p.scheme,p.netloc,p.path or '/',p.query,''))


class WebRoutines:
    def __init__(self,store,reader=None,clock=None):
        self.store=store;self.reader=reader or fetch_public;self.clock=clock or time.time
        self.lock=threading.RLock();self.active=set();self.halt=threading.Event();self.worker=None
        with store._connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS web_routines(
                id TEXT PRIMARY KEY,title TEXT NOT NULL,url TEXT NOT NULL,kind TEXT NOT NULL,
                interval_minutes INTEGER NOT NULL,enabled INTEGER NOT NULL,next_run REAL NOT NULL,
                last_run REAL,state TEXT NOT NULL,message TEXT NOT NULL,digest TEXT NOT NULL,
                history TEXT NOT NULL,revision INTEGER NOT NULL)''')
            if 'contains_text' not in {r['name'] for r in db.execute('PRAGMA table_info(web_routines)')}:
                db.execute("ALTER TABLE web_routines ADD COLUMN contains_text TEXT NOT NULL DEFAULT ''")
            # A previous process may have stopped mid-check. Do not invent a successful result.
            db.execute("UPDATE web_routines SET state='interrupted',message='Vorherige Prüfung wurde unterbrochen; noch kein Ergebnis.' WHERE state='running'")

    def start(self):
        with self.lock:
            if self.worker and self.worker.is_alive():return
            self.halt.clear();self.worker=threading.Thread(target=self._loop,name='jarvis-web-routines',daemon=True);self.worker.start()

    def stop(self):
        self.halt.set()
        if self.worker and self.worker is not threading.current_thread():self.worker.join(timeout=1)

    def _loop(self):
        while not self.halt.wait(1):
            try:self.tick()
            except Exception:pass  # A single failed check must not stop other schedules.

    @staticmethod
    def _item(row):
        result=dict(row);result['enabled']=bool(result['enabled']);result['history']=json.loads(result['history']);result.pop('digest',None);result.pop('revision',None);return result

    def list(self):
        with self.store._connect() as db:items=[self._item(row) for row in db.execute('SELECT * FROM web_routines ORDER BY title,id')]
        return {'routines':items,'running':bool(self.worker and self.worker.is_alive()),'message':'Prüfungen laufen nur, solange der Jarvis-Server läuft. Öffentliche Seiten werden ohne Anmeldung gelesen; Erinnerungen klicken nichts an.'}

    def create(self,body):
        if not isinstance(body,dict) or set(body)-{'title','url','kind','interval_minutes','approved','contains_text'}:raise ValueError('Unbekannte Routinenfelder.')
        if body.get('approved') is not True:raise ValueError('Bitte die wiederkehrende Routine ausdrücklich bestätigen.')
        title=body.get('title','Webseite prüfen');kind=body.get('kind','availability');interval=body.get('interval_minutes',60)
        if not isinstance(title,str) or not title.strip() or len(title)>100:raise ValueError('Bitte einen Titel mit höchstens 100 Zeichen angeben.')
        if kind not in KINDS:raise ValueError('Nur Erreichbarkeit, Änderungen, Textsuche oder Erinnerung wählen.')
        needle=body.get('contains_text','')
        if not isinstance(needle,str) or len(needle)>200 or kind=='contains' and not needle.strip():raise ValueError('Bitte für die Textprüfung 1 bis 200 Zeichen angeben.')
        needle=needle.strip() if kind=='contains' else ''
        if isinstance(interval,bool) or not isinstance(interval,int) or not 5<=interval<=43200:raise ValueError('Intervall: mindestens 5 Minuten, höchstens 30 Tage.')
        url=clean_url(body.get('url'));now=self.clock();ident=secrets.token_hex(8)
        with self.lock,self.store._connect() as db:
            if db.execute('SELECT count(*) FROM web_routines').fetchone()[0]>=30:raise ValueError('Höchstens 30 Routinen. Bitte zuerst eine löschen.')
            db.execute('INSERT INTO web_routines(id,title,url,kind,interval_minutes,enabled,next_run,last_run,state,message,digest,history,revision,contains_text) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ident,title.strip(),url,kind,interval,1,now+interval*60,None,'scheduled','Gespeichert; noch nicht ausgeführt.','', '[]',0,needle))
        return self.get(ident)

    def get(self,ident):
        with self.store._connect() as db:row=db.execute('SELECT * FROM web_routines WHERE id=?',(ident,)).fetchone()
        if row is None:raise ValueError('Diese Routine gibt es nicht mehr.')
        return self._item(row)

    def update(self,ident,body):
        if not isinstance(body,dict) or set(body)!={'enabled'} or not isinstance(body['enabled'],bool):raise ValueError('Nur Aktivieren oder Pausieren angeben.')
        with self.lock,self.store._connect() as db:
            cursor=db.execute('UPDATE web_routines SET enabled=?,next_run=?,revision=revision+1,state=?,message=? WHERE id=?',(int(body['enabled']),self.clock()+self.get(ident)['interval_minutes']*60,'scheduled' if body['enabled'] else 'paused','Aktiviert; nächste Prüfung geplant.' if body['enabled'] else 'Pausiert. Eine bereits laufende Netzwerkanfrage kann noch auslaufen.',ident))
            if not cursor.rowcount:raise ValueError('Diese Routine gibt es nicht mehr.')
        return self.get(ident)

    def delete(self,ident):
        with self.lock,self.store._connect() as db:db.execute('DELETE FROM web_routines WHERE id=?',(ident,))
        return {'ok':True}

    def tick(self):
        if self.halt.is_set():return
        with self.store._connect() as db:rows=db.execute("SELECT id FROM web_routines WHERE enabled=1 AND next_run<=? AND state!='running' ORDER BY next_run LIMIT 5",(self.clock(),)).fetchall()
        for row in rows:
            if self.halt.is_set():break
            self.run_now(row['id'],scheduled=True)

    def run_now(self,ident,scheduled=False):
        with self.lock:
            if ident in self.active:return self.get(ident)
            self.active.add(ident)
        try:return self._run(ident,scheduled)
        finally:
            with self.lock:self.active.discard(ident)

    def _run(self,ident,scheduled=False):
        with self.lock,self.store._connect() as db:
            row=db.execute('SELECT * FROM web_routines WHERE id=?',(ident,)).fetchone()
            if row is None:raise ValueError('Diese Routine gibt es nicht mehr.')
            if row['state']=='running' or scheduled and (not row['enabled'] or row['next_run']>self.clock()):return self._item(row)
            row=dict(row);revision=row['revision'];now=self.clock()
            db.execute("UPDATE web_routines SET state='running',message='Prüfung läuft …',last_run=?,next_run=? WHERE id=?",(now,now+row['interval_minutes']*60,ident))
        state='ok';digest=row['digest']
        try:
            if row['kind']=='reminder':message='Jetzt auf der Website nachsehen. Die Erinnerung hat weder geöffnet noch geklickt.';state='reminder'
            elif not self.store.settings().get('web_enabled',True):message='Webzugriff ist in Jarvis ausgeschaltet. Es wurde keine Seite abgerufen.';state='blocked'
            else:
                html,final_url=self.reader(row['url'])
                if not public_url(final_url):raise ValueError('Private Weiterleitung.')
                page=Page();page.feed(html);text=' '.join(' '.join(page.text).split())
                if not text:raise ValueError('Keine lesbare Seite.')
                new_digest=hashlib.sha256(text.encode()).hexdigest()
                if row['kind']=='contains':
                    state='matched' if ' '.join(row['contains_text'].casefold().split()) in text.casefold() else 'missing'
                    message=('Gesuchter Text gefunden: ' if state=='matched' else 'Gesuchter Text nicht gefunden: ')+row['contains_text']+'. Das prüft den lesbaren Text, keine Produktverfügbarkeit oder Anmeldung.'
                elif row['kind']=='change':
                    state='changed' if digest and digest!=new_digest else 'unchanged' if digest else 'baseline'
                    message={'changed':'Der öffentlich lesbare Seitentext hat sich geändert.','unchanged':'Keine Änderung im öffentlich lesbaren Seitentext.','baseline':'Erste lesbare Version gemerkt; noch kein Vergleich.'}[state]
                else:message='Die öffentliche Webseite ist erreichbar. Ein angemeldeter Bot- oder Serverstatus wurde nicht geprüft.'
                digest=new_digest
        except Exception:
            state='error';message='Die öffentliche Seite konnte nicht gelesen werden. Anmeldung, Zugriffsschutz oder ein Verbindungsfehler sind möglich. Es wurden keine Klicks ausgeführt.'
        with self.lock,self.store._connect() as db:
            current=db.execute('SELECT revision,history FROM web_routines WHERE id=?',(ident,)).fetchone()
            if current is None:return {'id':ident,'deleted':True}
            if current['revision']!=revision:return self.get(ident)
            history=(json.loads(current['history'])+[{'at':now,'state':state,'message':message}])[-20:]
            db.execute('UPDATE web_routines SET state=?,message=?,digest=?,history=? WHERE id=?',(state,message,digest,json.dumps(history),ident))
        return self.get(ident)


def draft(text):
    """Return an editable proposal; never create a schedule from model text alone."""
    if not isinstance(text,str) or not re.search(r'\b(?:prüf\w*|überprüf\w*|kontrollier\w*|beobacht\w*|schau\w*|guck\w*|sieh|erinner\w*|verlänger\w*|erneuer\w*)\b',text,re.I):return None
    if not re.search(r'\b(?:webseite|website|seite|bot[- ]?hosting|https?)\b|\.[a-z]{2,}/?',text,re.I):return None
    match=re.search(r'https://[^\s<>"\']+|\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>"\']*)?',text,re.I)
    url=match.group(0).rstrip('.,!?)') if match else ''
    if re.search(r'bot[- ]?hosting',text,re.I) and not url:url='https://bot-hosting.net/'
    try:url=clean_url(url) if url else ''
    except ValueError:return {'error':'Bitte einen öffentlichen HTTPS-Link ohne Zugangsdaten angeben.'}
    interval=60;proposed=True
    words={'ein':1,'eine':1,'einer':1,'zwei':2,'drei':3,'vier':4,'fünf':5,'zehn':10,'fünfzehn':15,'dreißig':30}
    m=re.search(r'\b(?:alle|jede[nrms]?)\s+(\d+|ein(?:e[rnms]?)?|zwei|drei|vier|fünf|zehn|fünfzehn|dreißig)\s*(minuten?|stunden?|tagen?)\b',text,re.I)
    if m:
        amount=int(m[1]) if m[1].isdigit() else words.get(m[1].lower(),1);interval=amount*(1440 if m[2].lower().startswith('tag') else 60 if m[2].lower().startswith('stund') else 1);proposed=False
    elif re.search(r'\btäglich\b|jeden tag',text,re.I):interval=1440;proposed=False
    elif re.search(r'\bstündlich\b|jede stunde',text,re.I):interval=60;proposed=False
    kind='reminder' if re.search(r'erinner|verlänger|erneuer|klick|weiter',text,re.I) else 'change' if re.search(r'änder|neuigkeit',text,re.I) else 'availability'
    needle=''
    if re.search(r'\bob\b|text.*(?:enthält|finden|steht)',text,re.I):
        kind='contains';quoted=re.search(r'[„"\']([^"\'“”]{1,200})["\'“”]',text)
        needle=quoted[1].strip() if quoted else ''
    host=urlsplit(url).hostname or 'Webseite'
    return {'title':host+' · '+{'reminder':'Erinnerung','change':'Änderungen','availability':'Erreichbarkeit','contains':'Textprüfung'}[kind],'url':url,'kind':kind,'contains_text':needle,'interval_minutes':min(43200,max(5,interval)),'interval_proposed':proposed,'needs_confirmation':True,'message':'Prüfe Link, Intervall und Aktion und bestätige im Routinenfenster. Anmeldung, Guthaben-Verlängerungen und Website-Klicks werden damit nicht automatisiert.'}
