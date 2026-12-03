"""Opt-in Safari connection; fixed DOM operations, expiring single-use approvals.

No model-written JavaScript, credential extraction or browser extension is used.
Only the currently connected public HTTPS tab can be read or changed.
"""
import copy
import json
import platform
import secrets
import subprocess
import threading
import time
from .web_routines import clean_url

DOM = r'''(() => {
 const visible=e=>!!(e.getClientRects().length)&&getComputedStyle(e).visibility!=='hidden';
 const nodes=Array.from(document.querySelectorAll('a[href],button,input,textarea,select,[role="button"]'));
 const safe=e=>!e.closest('[contenteditable=true]')&&!['password','hidden','file'].includes(e.type)&&!/password|passwort|credit|karte|token|secret|otp|verification|pin|cvc/i.test([e.name,e.id,e.autocomplete].join(' '));
 const name=e=>(e.getAttribute('aria-label')||e.innerText||e.getAttribute('placeholder')||e.name||e.id||e.type||e.tagName).trim().replace(/\s+/g,' ').slice(0,120);
 const item=(e,i)=>({ref:String(i),tag:e.tagName.toLowerCase(),label:name(e),type:e.type||'',href:e.tagName==='A'?e.href:''});
 const controls=nodes.map((e,i)=>({e,i})).filter(x=>visible(x.e)&&safe(x.e)&&!x.e.disabled).slice(0,60).map(x=>item(x.e,x.i));
 if(ARG.action){
   if(location.href!==ARG.url)throw Error('Die verbundene Seite hat gewechselt. Bitte neu lesen.');
   const e=nodes[Number(ARG.target.ref)];
   if(!e||!visible(e)||!safe(e)||e.disabled||JSON.stringify(item(e,Number(ARG.target.ref)))!==JSON.stringify(ARG.target))throw Error('Das Ziel hat sich geändert. Bitte neu vorbereiten.');
   e.scrollIntoView({block:'center'});e.focus({preventScroll:true});
   if(ARG.action==='fill'){
     if(!['INPUT','TEXTAREA'].includes(e.tagName)||['submit','button','checkbox','radio','reset','image'].includes(e.type)||e.readOnly)throw Error('Dieses Feld kann nicht beschrieben werden.');
     const proto=e.tagName==='INPUT'?HTMLInputElement.prototype:HTMLTextAreaElement.prototype;
     Object.getOwnPropertyDescriptor(proto,'value').set.call(e,ARG.text);e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));
   }else if(ARG.action==='click'){e.scrollIntoView({block:'center'});e.style.outline='2px solid #c7a6fa';setTimeout(()=>e.style.removeProperty('outline'),900);e.click();}else throw Error('Unbekannte Aktion.');
   return JSON.stringify({ok:true,message:ARG.action==='fill'?'Text ins bestätigte Feld eingetragen.':'Bestätigter Klick ausgeführt. Die fachliche Wirkung muss anschließend geprüft werden.'});
 }
 const words=[];let size=0,visited=0;
 if(document.body){const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let node;
 while((node=walker.nextNode())&&visited++<3000&&size<5000){const e=node.parentElement;if(!e||!visible(e)||e.closest('script,style,noscript,input,textarea,[contenteditable=true]'))continue;const text=node.textContent.trim();if(text){words.push(text);size+=text.length;}}}
 return JSON.stringify({url:location.href,title:document.title.slice(0,160),controls,text:words.join(' ').replace(/\s+/g,' ').slice(0,5000)});
})()'''
JXA = r'''function run(argv) {
 const arg=JSON.parse(argv[0]),s=Application('Safari');
 if(!s.running()||!s.windows().length)throw Error('Öffne zuerst die gewünschte Seite in Safari.');
 if(arg.operation==='tabs'){
  const found=[];s.windows().slice(0,20).forEach(w=>w.tabs().slice(0,60).forEach((tab,i)=>{try{found.push({window_id:w.id(),tab_index:i,url:tab.url(),title:tab.name()});}catch(e){}}));return JSON.stringify({tabs:found.slice(0,100)});
 }
 const w=arg.window_id?s.windows().find(w=>w.id()===arg.window_id):s.windows()[0];
 if(!w)throw Error('Das Safari-Fenster hat gewechselt. Bitte neu verbinden.');
 const index=Number.isInteger(arg.tab_index)?arg.tab_index:w.currentTab().index()-1,tab=w.tabs()[index];
 if(!tab)throw Error('Der Safari-Tab ist nicht mehr verfügbar. Bitte neu verbinden.');
 if(arg.url&&tab.url()!==arg.url)throw Error('Die verbundene Seite hat gewechselt. Bitte neu lesen.');
 if(arg.action){w.currentTab=tab;w.index=1;s.activate();}
 const source='(function(ARG){return '+argv[1]+';})('+JSON.stringify(arg)+')';
 const result=JSON.parse(s.doJavaScript(source,{in:tab}));result.window_id=w.id();result.tab_index=index;return JSON.stringify(result);
}'''


def native_transport(payload):
    if platform.system() != 'Darwin':
        raise ValueError('Die Safari-Verbindung benötigt Jarvis auf deinem Mac. Öffentliche Internetrecherche funktioniert unabhängig davon.')
    try:
        result = subprocess.run(['/usr/bin/osascript', '-l', 'JavaScript', '-e', JXA, '--', json.dumps(payload,ensure_ascii=False), DOM],capture_output=True,text=True,timeout=18)
    except (OSError,subprocess.SubprocessError):
        raise ValueError('Safari hat nicht geantwortet. Es wurde kein Erfolg bestätigt.') from None
    if result.returncode:
        for message in ['Öffne zuerst die gewünschte Seite in Safari.','Das Safari-Fenster hat gewechselt. Bitte neu verbinden.','Die verbundene Seite hat gewechselt. Bitte neu lesen.','Das Ziel hat sich geändert. Bitte neu vorbereiten.','Dieses Feld kann nicht beschrieben werden.','Der Safari-Tab ist nicht mehr verfügbar. Bitte neu verbinden.']:
            if message in result.stderr:raise ValueError(message)
        raise ValueError('Safari-Zugriff fehlgeschlagen. Öffne eine HTTPS-Seite. Erlaube im Safari-Menü Entwickeln → JavaScript von Apple Events erlauben und in macOS Datenschutz → Automation den Safari-Zugriff für Terminal/Python. Verbinde danach erneut.')
    try:
        value=json.loads(result.stdout)
        if not isinstance(value,dict):raise ValueError()
        return value
    except (ValueError,TypeError):raise ValueError('Safari lieferte kein lesbares Ergebnis.') from None


class BrowserWorkspace:
    def __init__(self,transport=None,clock=None):
        self.transport=transport or native_transport;self.clock=clock or time.time
        self.lock=threading.RLock();self.connections={};self.plans={}

    def status(self,owner='local'):
        with self.lock:
            connection=self.connections.get(owner)
            return {'connected':bool(connection),'url':connection['url'] if connection else '',
                    'supported':platform.system()=='Darwin','message':'Nur der ausdrücklich verbundene Safari-Tab wird gelesen. Keine Cookies, Passwörter oder Feldwerte werden ausgelesen. Die Verbindung endet bei Serverneustart.'}

    @staticmethod
    def _checked(page):
        if not isinstance(page,dict):raise ValueError('Ungültige Browserantwort.')
        page=copy.deepcopy(page);url=page.get('url','')
        clean_url(url)
        if not url.startswith('https://'):raise ValueError('Nur öffentliche HTTPS-Seiten verbinden.')
        page['url']=url
        if type(page.get('window_id')) is not int:raise ValueError('Kein eindeutiges Safari-Fenster.')
        page.setdefault('tab_index',0)
        if type(page['tab_index']) is not int or not 0<=page['tab_index']<200:raise ValueError('Ungültiger Safari-Tab.')
        if not isinstance(page.get('controls'),list) or len(page['controls'])>60:raise ValueError('Ungültige Seitenelemente.')
        for item in page['controls']:
            if not isinstance(item,dict) or set(item)!={'ref','tag','label','type','href'} or any(not isinstance(v,str) or len(v)>2200 for v in item.values()) or not item['ref'].isdigit():raise ValueError('Ungültiges Seitenelement.')
        page['text']=str(page.get('text',''))[:5000];page['title']=str(page.get('title',''))[:160]
        return {key:page[key] for key in ('url','title','window_id','tab_index','controls','text')}

    def tabs(self):
        result=self.transport({'operation':'tabs'});tabs=[]
        for item in result.get('tabs',[])[:100]:
            try:
                clean_url(item['url'])
                if type(item['window_id']) is not int or type(item['tab_index']) is not int or not 0<=item['tab_index']<200:continue
                tabs.append({k:item[k] for k in ('window_id','tab_index','url','title')})
            except (ValueError,TypeError,KeyError):continue
        return {'tabs':tabs}

    def connect(self,body,owner='local'):
        if not isinstance(body,dict) or set(body)-{'approved','window_id','tab_index','url'} or body.get('approved') is not True:raise ValueError('Die Safari-Verbindung muss ausdrücklich bestätigt werden.')
        target={k:v for k,v in body.items() if k!='approved'}
        if target:
            if set(target)!={'window_id','tab_index','url'} or type(target['window_id']) is not int or type(target['tab_index']) is not int or not 0<=target['tab_index']<200:raise ValueError('Bitte einen Safari-Tab auswählen.')
            clean_url(target['url'])
        with self.lock:
            if owner not in self.connections and len(self.connections)>=20:raise ValueError('Zu viele Browserverbindungen.')
            page=self._checked(self.transport(target))
            if target and any(page[k]!=target[k] for k in target):raise ValueError('Der ausgewählte Tab hat sich geändert. Bitte neu auswählen.')
            self.plans={k:v for k,v in self.plans.items() if v['owner']!=owner}
            self.connections[owner]={k:page[k] for k in ('url','window_id','tab_index')}
            return {'connected':True,'page':page}

    def disconnect(self,owner='local'):
        with self.lock:
            self.connections.pop(owner,None)
            self.plans={k:v for k,v in self.plans.items() if v['owner']!=owner}
        return {'connected':False}

    def inspect(self,owner='local'):
        with self.lock:
            connection=self.connections.get(owner)
            if not connection:raise ValueError('Safari ist nicht verbunden. Klicke zuerst auf „Browser verbinden“ und gib den geöffneten Tab frei.')
            page=self._checked(self.transport(connection))
            if any(page[k]!=connection[k] for k in ('url','window_id','tab_index')):raise ValueError('Die Safari-Seite hat gewechselt. Verbinde den neuen Tab ausdrücklich erneut.')
            return page

    def prepare(self,args,owner='local'):
        if not isinstance(args,dict) or set(args)!={'action','ref','text'} or args['action'] not in {'click','fill'} or not isinstance(args['ref'],str) or not args['ref'].isdigit() or not isinstance(args['text'],str) or len(args['text'])>2000:raise ValueError('Ungültige Browseraktion.')
        if args['action']=='click' and args['text']:raise ValueError('Ein Klick benötigt keinen Text.')
        with self.lock:
            page=self.inspect(owner)
            target=next((x for x in page['controls'] if x['ref']==args['ref']),None)
            if not target:raise ValueError('Das Ziel ist auf der gelesenen Seite nicht verfügbar.')
            if args['action']=='fill' and (target['tag'] not in {'input','textarea'} or target['type'] in {'password','hidden','file','submit','button','checkbox','radio'}):raise ValueError('Dieses Feld ist für Texteingaben nicht freigegeben.')
            now=self.clock();self.plans={k:v for k,v in self.plans.items() if v['expires']>now}
            if len(self.plans)>=30:raise ValueError('Zu viele offene Browseraktionen.')
            ident=secrets.token_hex(16)
            plan={'id':ident,'owner':owner,'url':page['url'],'window_id':page['window_id'],'tab_index':page['tab_index'],'target':target,'action':args['action'],'text':args['text'],'expires':now+120}
            self.plans[ident]=plan
            return {'requires_confirmation':True,'reply':'Browseraktion vorbereitet, nicht ausgeführt. Prüfe Ziel und Inhalt vor dem Bestätigen.','browser':{k:v for k,v in plan.items() if k!='owner'}}

    def execute(self,ident,approved,owner='local'):
        if approved is not True:raise ValueError('Diese Browseraktion wurde nicht bestätigt.')
        with self.lock:
            plan=self.plans.get(ident)
            if not plan or plan['owner']!=owner or plan['expires']<self.clock():raise ValueError('Browseraktion fehlt oder ist abgelaufen. Bitte neu vorbereiten.')
            connection=self.connections.get(owner)
            if not connection or any(connection[k]!=plan[k] for k in ('url','window_id','tab_index')):raise ValueError('Browserverbindung wurde geändert. Bitte neu vorbereiten.')
            # Consume before transport: an uncertain result must never cause a duplicate click.
            self.plans.pop(ident)
            result=self.transport({k:plan[k] for k in ('url','window_id','tab_index','target','action','text')})
            if result.get('ok') is not True:raise ValueError('Safari hat die Ausführung nicht bestätigt. Bitte die Seite prüfen, bevor du es erneut versuchst.')
            return {'ok':True,'message':str(result.get('message','Browseraktion ausgeführt.'))[:500]}
