"""Owner-scoped bridge from conversation to genuine validated workshop jobs.

Models and guides remain in memory. Geometry comes only from WorkshopJobs; this
module never substitutes a stock object or claims a physically tested product.
"""
import copy
import re
import secrets
import threading
import time


def requested(text, has_current=False):
    if not isinstance(text, str):return False
    from .request_language import normalize, negated_request
    value=normalize(text)
    value=re.sub(r'^(?:javascript|javis|travis)[,: ]+(?=(?:bau|mach|entwirf|erstelle|bitte|kannst))','',value,flags=re.I)
    if negated_request(value):return False
    # App automation, films and software are handled by their existing tools.
    if re.search(r'\b(?:roblox|website|webseite|homepage|video|film)\b',value,re.I):return False
    if re.search(r'\bblender\b',value,re.I):
        appearance=bool(re.search(r'wie (?:in )?blender|blender[- ]?(?:optik|stil|ansicht)',value,re.I))
        app_command=bool(re.search(r'(?:öffne|starte|bediene|in)\s+(?:bitte\s+)?blender',value,re.I)) and not re.search(r'wie in blender',value,re.I)
        if not appearance or app_command:return False
    action=bool(re.match(r'^(?:mach\w*|erstell\w*|entwirf|entwerf\w*|bau\w*|modellier\w*|zeichn\w*|zeig\w*|plane|ich (?:will|möchte|brauche))\b',value,re.I))
    explicit=bool(re.search(r'3\s*[- ]?d\b|bauanleitung|bauplan|bauentwurf|prototyp|konstruktions(?:plan|entwurf)',value,re.I))
    physical=bool(re.match(r'^(?:entwirf|entwerf\w*|bau\w*|modellier\w*)\b',value,re.I))
    collaborative=bool(re.match(r'^(?:lass uns|können wir|wollen wir)\b',value,re.I) and re.search(r'\b(?:bauen|basteln|entwerfen|konstruieren)\b',value,re.I))
    objects=bool(re.search(r'\b(?:led[- ]?)?(?:tischlampe|lampe|leuchte|regal|halter(?:ung)?|gehäuse|brille|roboterarm|werkzeugablage|schreibtisch|stuhl|box|spielzeug)\b',value,re.I))
    making=bool(re.match(r'^(?:mach\w*|erstell\w*|zeichn\w*|plane)\b',value,re.I))
    wish_build=bool(action and objects and re.search(r'\b(?:bauen|basteln|entwerfen|konstruieren)\b',value,re.I))
    if action and (explicit or physical or making and objects) or collaborative or wish_build:return True
    # Interpret changes only when this owner has an actual model. General
    # discussion remains a conversation rather than starting an unsolicited job.
    return bool(has_current and re.match(r'^(?:mach\w*|änder\w*|veränder\w*|überarbeit\w*|gestalt\w*|verwende|benutze|ergänz\w*|entfern\w*|füge|(?:bitte )?(?:kleiner|größer|runder|breiter|höher|tiefer)|mit\s+(?:leds?|beleuchtung|holz|metall|kunststoff))\b',value,re.I))


def cancel_requested(text):
    if not isinstance(text,str):return False
    from .request_language import normalize
    value=re.sub(r'\s+',' ',normalize(text).lower()).strip(' .!?')
    return bool(re.fullmatch(r'(?:bitte )?(?:(?:(?:3d[- ]?)?(?:entwurf|auftrag|modell)|bauauftrag) (?:bitte )?(?:stoppen|abbrechen|beenden)|(?:stoppe|stop|beende) (?:bitte )?(?:den |das )?(?:3d[- ]?)?(?:entwurf|auftrag|modell)|brich (?:bitte )?(?:den )?(?:3d[- ]?)?(?:entwurf|auftrag) ab)',value))


def _owner(owner):
    if not isinstance(owner,str) or not 1<=len(owner)<=8192:raise ValueError('Ungültige Werkstatt-Sitzung.')
    return owner


def _vr_request(text):
    return bool(re.search(r'\bvr[- ]?(?:brille|headset)|virtual reality|virtual-reality',text,re.I))


def _validate_subject(model,text):
    if not _vr_request(text+' '+str(model.get('brief',''))):return
    labels=' '.join(str(part.get('name','')) for part in model.get('parts',[]))
    if not re.search(r'linse|optik|brillenglas|gläser',labels,re.I) or not re.search(r'display|bildschirm|anzeige',labels,re.I):
        raise ValueError('Der 3D-Entwurf enthält noch keine erkennbaren Optik- und Display-Baugruppen für deine VR-Brille. Es wird kein beliebiges Ersatzmodell als passende Brille ausgegeben. Beschreibe die gewünschten Module genauer oder starte einen neuen Versuch.')


def guide(model,text):
    """Readable guide from measured model data, not invented certification."""
    supplies=copy.deepcopy(model.get('supplies',[]))
    features=[str(row) for row in model.get('features',[]) if isinstance(row,str)]
    limits=[str(model.get('limits') or 'Ungeprüfter KI-Vorentwurf; keine bestätigten technischen Eigenschaften.')]
    questions=['Welche konkreten Verbindungsmittel passen zu Material und Abmessungen?',
               'Welche Funktionen müssen mit realen Bauteilen geprüft werden?']
    feasibility='Ungeprüftes Form- und Funktionskonzept. Geometrie und Montagefolge sind keine technische Freigabe oder Simulation.'
    prep='Lege zuerst ein unbetriebenes Papier-/Pappmodell an. Vergleiche die Teilemaße mit den tatsächlich vorhandenen Komponenten, bevor du Material zuschneiden lässt.'
    if _vr_request(text+' '+str(model.get('brief',''))):
        feasibility=('VR mit dünnen Gläsern ist ein Optik-Entwicklungsprojekt. Normale dünne Brillengläser erzeugen allein kein VR-Bild. '
                     'Display, passende Vergrößerungs-/gefaltete Optik, Augenabstand, Sichtfeld, Fokus und Bildentzerrung müssen zusammen ausgelegt werden. '
                     'Die 3D-Ansicht zeigt nur ein unbetriebenes Konzept mit Platzhaltern; keine funktionsfähige oder augensicher geprüfte VR-Brille.')
        prep=('Baue zunächst ausschließlich ein unbeleuchtetes Gehäuse-/Platzmodell. Lege keine unbekannte aktive Display-/Linsenkombination vor deine Augen. '
              'Wähle für einen späteren Funktionstest ein zusammenpassendes fertiges Display-/Optikmodul mit Herstellerdaten; die gezeichneten Linsen sind keine Fertigungsdaten.')
        questions=['Welches vorhandene, zusammenpassende Display-/Optikmodul soll verwendet werden?',
                   'Welche Baugröße und welches Budget gelten für den unbetriebenen Prototyp?',
                   'Wer prüft Fokus, Augenabstand, Helligkeit und Bildentzerrung der echten Optik?']
        limits.append('Keine selbst entwickelte Optik, bestätigte Linsendicke, VR-Software, Bewegungserfassung oder überprüfte Bildqualität aus dem 3D-Modell ableiten.')
    steps=[{'title':'Ziel und Machbarkeit abgleichen','body':str(model.get('explanation') or model.get('title') or text)+' '+feasibility,
            'checks':['Die gewünschte Funktion ist von der bloßen Form getrennt.','Offene technische Fragen sind notiert.'],'verified':False},
           {'title':'Maße und vorhandene Bauteile prüfen','body':prep,
            'checks':['Alle Maße der Teileliste sind Millimetermaße des Entwurfs.','Verbindungen, Freiräume und vorhandene Komponenten wurden real abgeglichen.'],'verified':False}]
    for index,body in enumerate(model.get('steps',[]),1):
        if isinstance(body,str):steps.append({'title':'Montagevorschlag '+str(index),'body':body,
            'checks':['Diesen unbestätigten Vorschlag am eigenen Material prüfen.','Bei Widerspruch nicht weiterbauen; Konstruktion überarbeiten.'],'verified':False})
    steps.append({'title':'Ergebnis prüfen und Entwurf überarbeiten','body':'Vergleiche den unbetriebenen Prototyp mit deinem Ziel. Notiere Kollisionen, fehlende Teile und Funktionen. Sag Jarvis konkret, was geändert werden soll. Eine sichtbare 3D-Ansicht bestätigt keine Funktion oder Belastbarkeit.',
        'checks':['Abweichungen und offene Fragen sind dokumentiert.','Kein Funktions- oder Sicherheitstest wird nur aus der Vorschau abgeleitet.'],'verified':False})
    return {'overview':str(model.get('explanation') or model.get('title') or text),
            'materials':supplies,'tools':copy.deepcopy(model.get('tools',[])), 'steps':steps,'features':features,
            'limits':limits,'feasibility':{'status':'concept_only','summary':feasibility,'questions':questions}}


class Workbench:
    def __init__(self,app):
        self.app=app;self.lock=threading.RLock();self.entries={};self.owners={}

    def _prune(self):
        now=time.monotonic()
        for key,row in list(self.entries.items()):
            if now-row['updated']>900:self.entries.pop(key,None)
        for owner,row in list(self.owners.items()):
            if row['id'] not in self.entries:self.owners.pop(owner,None)
        while len(self.entries)>=24:
            key=next(iter(self.entries));self.entries.pop(key)
            for owner,row in list(self.owners.items()):
                if row['id']==key:self.owners.pop(owner,None)

    def handles(self,text,owner):
        if requested(text):return True
        if cancel_requested(text):return self.current(owner) is not None
        current=self.current(owner)
        if not current:return False
        if requested(text,has_current=bool(self.owners.get(owner,{}).get('model'))):return True
        if current['state']=='needs_details':
            return isinstance(text,str) and bool(text.strip()) and not re.match(r'^(?:wie|warum|wieso|wer|wann|wo|was|öffne|starte|schreib|suche|wechsel|wechsle)\b',text.strip(),re.I)
        return False

    def submit(self,body,owner):
        owner=_owner(owner)
        if not isinstance(body,dict) or set(body)-{'text','id'} or not isinstance(body.get('text'),str) or not 1<=len(body['text'].strip())<=2400:
            raise ValueError('Beschreibe deinen 3D-Bauwunsch mit 1 bis 2400 Zeichen.')
        text=body['text'].strip()
        if cancel_requested(text):
            current=self.current(owner)
            if not current:raise ValueError('Hier läuft kein 3D-Auftrag zum Stoppen.')
            return self.cancel(current['id'],owner)
        key=body.get('id') or secrets.token_hex(16)
        if not isinstance(key,str) or not re.fullmatch(r'[a-f0-9]{32}',key):raise ValueError('Ungültige 3D-Auftragskennung.')
        with self.lock:
            self._prune()
            if key in self.entries:return self.status(key,owner)
            previous=self.current(owner)
            if previous and previous['state']=='running':raise ValueError('Dein 3D-Auftrag läuft noch. Warte auf das Ergebnis oder stoppe ihn zuerst.')
            if previous and previous['state']=='needs_details' and not requested(text):
                text=self.entries[previous['id']]['text']+'\nZusätzliche Angaben: '+text
                if len(text)>2400:raise ValueError('Bauwunsch und zusätzliche Angaben sind zu lang. Bitte kürzer zusammenfassen.')
            stored=self.owners.get(owner,{}).get('model')
            references_current=bool(re.search(r'\b(?:es|bisher\w*|bestehend\w*|nochmal|erneut|alternativ\w*|weiter|daraus|daran)\b|\b(?:den|das|diesen|dieses|meinen|mein)\s+(?:entwurf|modell)|neue(?:n|r)? (?:entwurf|variante)',text,re.I))
            new_goal=requested(text) and not references_current
            previous_model=None if new_goal else stored
            from .workshop import DEFAULT
            spec=copy.deepcopy(previous_model['spec'] if previous_model else {**DEFAULT,'template':'custom','material':'plastic','thickness':3,'variant':'classic','finish':'unspecified'})
            request={'spec':spec,'request':text,'automatic':True,'free_design':True}
            if previous_model:request['previous']=copy.deepcopy(previous_model)
            job=self.app.workshop.submit({'id':key,'request':request},owner)
            now=time.monotonic();self.entries[key]={'owner':owner,'text':text,'updated':now}
            self.owners[owner]={'id':key,'model':copy.deepcopy(stored)}
            return self._snapshot(job,self.entries[key])

    def current(self,owner):
        owner=_owner(owner)
        with self.lock:
            row=self.owners.get(owner)
            if not row:return None
            try:return self.status(row['id'],owner)
            except ValueError:
                self.entries.pop(row['id'],None);self.owners.pop(owner,None)
                return None

    def status(self,key,owner):
        owner=_owner(owner)
        if not isinstance(key,str) or not re.fullmatch(r'[a-f0-9]{32}',key):raise ValueError('Ungültige 3D-Auftragskennung.')
        with self.lock:
            entry=self.entries.get(key)
            if not entry or entry['owner']!=owner:raise ValueError('Dieser 3D-Auftrag ist für diese Sitzung nicht verfügbar.')
            return self._snapshot(self.app.workshop.status(key,owner),entry)

    def cancel(self,key,owner):
        owner=_owner(owner)
        if not isinstance(key,str) or not re.fullmatch(r'[a-f0-9]{32}',key):raise ValueError('Ungültige 3D-Auftragskennung.')
        with self.lock:
            entry=self.entries.get(key)
            if not entry or entry['owner']!=owner:raise ValueError('Dieser 3D-Auftrag ist für diese Sitzung nicht verfügbar.')
            return self._snapshot(self.app.workshop.cancel(key,owner),entry)

    def _snapshot(self,job,entry):
        state={'done':'ready'}.get(job['state'],job['state'])
        out={key:copy.deepcopy(job[key]) for key in ['id','stage','message']}
        out['state']=state;entry['updated']=time.monotonic()
        if 'elapsed' in job:out['elapsed']=job['elapsed']
        if state=='ready':
            model=job.get('result')
            if not isinstance(model,dict):return {**out,'state':'error','message':'Der 3D-Auftrag lieferte keinen verwendbaren Entwurf.'}
            if model.get('needs_details'):return {**out,'state':'needs_details','questions':copy.deepcopy(model.get('questions',[])),'message':'Für den Entwurf fehlen noch Angaben.'}
            try:_validate_subject(model,entry['text'])
            except ValueError as error:
                retained=self.owners.get(entry['owner'],{}).get('model')
                return {**out,'state':'error','message':str(error),'previous_retained':bool(retained),**({'previous_model':copy.deepcopy(retained),'previous_guide':guide(retained,str(retained.get('brief') or entry['text']))}if retained else{})}
            owner=self.owners.get(entry['owner'])
            if owner and owner['id']==job['id']:owner['model']=copy.deepcopy(model)
            out.update(title=model['title'],parts=copy.deepcopy(model['parts']),guide=guide(model,entry['text']),model=copy.deepcopy(model))
        elif state=='error':out['previous_retained']=bool(self.owners.get(entry['owner'],{}).get('model'))
        if out.get('previous_retained'):
            out['previous_model']=copy.deepcopy(self.owners[entry['owner']]['model'])
            out['previous_guide']=guide(out['previous_model'],str(out['previous_model'].get('brief') or entry['text']))
        return out

    def clear(self):
        with self.lock:
            for key,entry in list(self.entries.items()):
                try:self.app.workshop.cancel(key,entry['owner'])
                except ValueError:pass
            self.entries.clear();self.owners.clear()

    def stop(self):
        self.clear()
