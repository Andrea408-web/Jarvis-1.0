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
    action=bool(re.match(r'^(?:gib|gib mir|ich hätte gern|mach\w*|erstell\w*|entwirf|entwerf\w*|bau\w*|modellier\w*|zeichn\w*|zeig\w*|plane|ich (?:will|möchte|brauche))\b',value,re.I))
    explicit=bool(re.search(r'3\s*[- ]?d\b|bauanleitung|bauplan|bauentwurf|prototyp|konstruktions(?:plan|entwurf)',value,re.I))
    physical=bool(re.match(r'^(?:entwirf|entwerf\w*|bau\w*|modellier\w*)\b',value,re.I))
    collaborative=bool(re.match(r'^(?:lass uns|können wir|wollen wir)\b',value,re.I) and re.search(r'\b(?:bauen|basteln|entwerfen|konstruieren)\b',value,re.I))
    objects=bool(re.search(r'\b(?:led[- ]?)?(?:tischlampe|lampe|leuchte|regal|halter(?:ung)?|gehäuse|brille|roboterarm|werkzeugablage|schreibtisch|stuhl|box|spielzeug)\b',value,re.I))
    making=bool(re.match(r'^(?:mach\w*|erstell\w*|zeichn\w*|plane)\b',value,re.I))
    wish_build=bool(action and re.search(r'\b(?:bauen|basteln|entwerfen|konstruieren)\b',value,re.I))
    instruction=bool(re.search(r'\banleitung\b',value,re.I) and (objects or re.search(r'\b(?:bauen|basteln|konstruieren)\b',value,re.I)))
    guide_request=bool(re.match(r'^(?:anleitung|bauanleitung|bauplan|wie kann ich)\b',value,re.I) and (objects or re.search(r'\b(?:bauen|basteln|konstruieren)\b',value,re.I)))
    if action and (explicit or physical or instruction or making and objects) or collaborative or wish_build or guide_request:return True
    # Interpret changes only when this owner has an actual model. General
    # discussion remains a conversation rather than starting an unsolicited job.
    return bool(has_current and re.match(r'^(?:mach\w*|änder\w*|veränder\w*|überarbeit\w*|gestalt\w*|verwende|benutze|ergänz\w*|entfern\w*|füge|(?:bitte )?(?:kleiner|größer|runder|breiter|höher|tiefer)|mit\s+(?:leds?|beleuchtung|holz|metall|kunststoff))\b',value,re.I))


def _clarification_questions(text):
    """Clarify an unspecified goal locally before spending a generation call."""
    from .request_language import normalize
    value=normalize(text)
    generic_pattern=r'(?:ich (?:will|möchte|brauche)|mach\w*|erstell\w*|entwirf|zeig\w*|gib)\s+(?:(?:mir|bitte|mal|ein|eine|einen|das|einfach|nur|gern|gerne)\s+)*(?:3\s*[- ]?d[- ]?modell|modell|bauanleitung|bauplan)[.!? ]*'
    generic=re.fullmatch(generic_pattern,value,re.I)
    generic_initial=re.fullmatch(generic_pattern,value.split('\nZusätzliche Angaben:',1)[0],re.I)
    if generic:
        return ['Was möchtest du als 3D-Modell bauen, und wofür soll es verwendet werden? Nenne den Gegenstand und ungefähr seine Größe.']
    lamp=bool(re.search(r'\b(?:mini[- ]?)?(?:tischlampe|lampe|leuchte)\b',value,re.I))
    configured=bool(re.search(r'led|usb|akku|batterie|holz|metall|kunststoff|papier|rund|gebogen|bogen|schwenk|\d\s*(?:mm|cm|meter)\b',value,re.I) or not generic_initial and re.search(r'3\s*[- ]?d',value,re.I))
    if lamp and not configured:
        return ['Wie soll die Lampe aussehen und ungefähr wie groß werden? Möchtest du LEDs verwenden, und welches Material hast du dafür?']
    return []


def _detail_reply(text):
    from .request_language import normalize
    value=normalize(text)
    return bool(re.match(r'^(?:mit|aus|etwa|ungefähr|ca\.?|ja|nein|sie|es|die soll|das soll|ich habe|ich hätte|ich möchte sie|ich will sie|(?:mach\w*|erstell\w*|bau\w*) (?:sie|es|die |das ))\b',value,re.I))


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


def _source_brief(text):
    return str(text).split('\nModellierungsanforderung:',1)[0].split('\nBeantwortete Rückfragen:',1)[0]


def _simple_body_requested(text):
    # A deliberately requested primitive is a legitimate result. Mentioning a
    # material plate or a base later in an object request is not that request.
    primitive=re.search(r'\b(?:ein|eine|einen|eines|einer|den|die|das)\s+(?:(?:einfach\w*|schlicht\w*|einzeln\w*|massiv\w*|rechteckig\w*|quadratisch\w*|klein\w*|groß\w*|3d[- ]?)\s+)*(?:quader|würfel|wuerfel|block|klotz|platte|brett|testkörper)\w*\b',text,re.I)
    if primitive:
        prefix=text[:primitive.start()]
        words=re.findall(r'[a-zäöüß]+',prefix.lower())
        allowed=r'(?:(?:erstell|bau|mach|zeichn|zeig|entwerf)\w*|entwirf|mir|bitte|mal|doch|ich|will|möchte|brauche|ein|eine|einen|eines|einer|als|von|für|d|modell|prototyp|ansicht)'
        if all(re.fullmatch(allowed,word) for word in words):return True
    return bool(re.search(r'\b(?:nur )?ein(?:faches)?\s+(?:einfaches\s+)?(?:3d[- ]?)?(?:testmodell|grundmodell|modell)[.!? ]*$',text,re.I))


def _lamp_needed(text):
    from .workshop_feedback import lighting_request
    return bool(re.search(r'lamp\w*|leucht(?:e|objekt)\w*',text,re.I) and lighting_request(text) is not False)


def _adequacy_questions(model,text):
    """Reject clear semantic nonanswers, without pretending to judge all CAD."""
    source=_source_brief(text)+' '+_source_brief(model.get('brief',''))
    parts=model.get('parts',[])
    if not parts:return ['Die Modellantwort enthält keine sichtbaren Bauteile für den gewünschten Gegenstand.']
    questions=[]
    lamp=_lamp_needed(source)
    if len(parts)==1 and parts[0].get('shape')=='box' and (lamp or not _simple_body_requested(source)):
        questions.append('Die Modellantwort besteht nur aus einem Quader und bildet den gewünschten Gegenstand noch nicht ab.')
    if lamp:
        emitters=[p for p in parts if p.get('material')=='light']
        supports=[p for p in parts if p.get('material')!='light' and re.search(r'sockel|fuß|fuss|arm|halter|fassung|stütz|gehäuse|gehaeuse|schirm|bogen|träger|traeger|befestig|aufhäng|wandplatte|grundplatte',str(p.get('name','')),re.I)]
        if not emitters or not supports:
            questions.append('Die Modellantwort enthält noch keine getrennte Lichtquelle und tragenden Teile für die gewünschte Lampe.')
    geometry={(p.get('shape'),tuple(p.get('size',[])),tuple(p.get('position',[])),tuple(p.get('rotation',[0,0,0]))) for p in parts}
    if len(parts)>1 and len(geometry)==1:
        questions.append('Die Modellantwort legt alle Teile als dieselbe Geometrie übereinander statt eine nachvollziehbare Baugruppe zu liefern.')
    return questions[:3]


def _question_key(text):
    return ' '.join(re.findall(r'\w+',str(text).casefold()))


def _generation_brief(text,previous,clarifications=()):
    source=text+' '+_source_brief((previous or {}).get('brief',''))
    answered='\n'.join('Frage: '+('; '.join(turn['questions']))[:300]+'\nAntwort: '+turn['answer'][:300] for turn in clarifications[-3:])
    if answered and len(text)+len(answered)+30<=2400:text+='\nBeantwortete Rückfragen:\n'+answered
    if _simple_body_requested(source) and not _lamp_needed(source):return text
    requirements=('\nModellierungsanforderung: Stelle die zum konkreten Gegenstand gehörenden Bestandteile getrennt, sinnvoll benannt und räumlich nachvollziehbar dar. '
                  'Wähle Geometrie und sichtbare Details passend zur gewünschten Funktion. Ein unbestimmter Platzhalter stellt den Gegenstand noch nicht dar. '
                  'Fehlen nötige Angaben zur Form oder Funktion, liefere konkrete Rückfragen statt erfundener Bauteile.')
    if _lamp_needed(source):
        requirements+=' Für die Lampe Lichtquelle mit material light und Befestigung beziehungsweise tragende Teile separat darstellen. Keine geprüfte Elektrik behaupten.'
    return text+requirements if len(text)+len(requirements)<=2400 else text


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
        self.app=app;self.lock=threading.RLock();self.entries={};self.owners={};self.open_offers={}

    def offer_opening(self,reply,owner):
        """Remember only a bounded UI-opening offer, never a device permission."""
        if not isinstance(reply,str):return reply
        question=re.search(r'(?:soll ich|möchtest du|willst du)[^?\n]{0,140}(?:techniklabor|baulabor|3d[- ]?bauansicht|bauansicht)[^?\n]{0,80}(?:öffnen|aufmachen)[^?\n]*\?',reply,re.I)
        if not question:return reply
        owner=_owner(owner)
        with self.lock:
            now=time.monotonic()
            self.open_offers={key:expires for key,expires in self.open_offers.items() if expires>now}
            if len(self.open_offers)>=24:self.open_offers.pop(next(iter(self.open_offers)))
            self.open_offers[owner]=now+180
        return reply[:question.start()]+'Soll ich die 3D-Bauansicht öffnen?'+reply[question.end():]

    def opening(self,text,owner):
        """Resolve explicit display requests and the owner's latest yes/no offer."""
        owner=_owner(owner)
        value=re.sub(r'\s+',' ',str(text).strip()).strip(' .!?').lower()
        explicit=bool(re.fullmatch(r'(?:bitte )?(?:(?:öffne|öffnen|zeige?|starte|mach|mache) (?:mir |bitte )?(?:das |die |den )?)?(?:techniklabor|baulabor|3d[- ]?bauansicht|bauansicht)(?: bitte| öffnen| auf)?',value))
        yes=bool(re.fullmatch(r'(?:ja(?: bitte| gerne| gern)?|gerne|gern|mach das|öffne es|öffne die bauansicht)',value))
        no=bool(re.fullmatch(r'(?:nein(?: danke)?|nicht öffnen|lass es|lieber nicht)',value))
        with self.lock:
            offered=self.open_offers.pop(owner,0)>time.monotonic()
            if offered and no:return {'reply':'Die Bauansicht bleibt geschlossen, Sir.','proposals':[],'pending':None}
            if not explicit and not(offered and yes):return None
            current=self.current(owner)
            if current and current['state'] not in {'cancelled'}:snapshot=current
            else:snapshot=self.submit({'text':'Ich will ein 3D-Modell'},owner)
        return {'reply':'Die 3D-Bauansicht ist geöffnet, Sir. '+str(snapshot.get('message','')),'proposals':[],'pending':None,'view':'workbench','workbench':snapshot}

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
            if not isinstance(text,str) or not text.strip():return False
            from .request_language import normalize
            value=normalize(text)
            if re.search(r'\b(?:website|webseite|homepage|roblox|video|film|musik|radio|schach|notiz)\b',value,re.I):return False
            return not re.match(r'^(?:wie|warum|wieso|wer|wann|wo|was|öffne|starte|schreib\w*|suche|wechsel\w*|erzähle?|spiel\w*|andere frage|neues thema|ich (?:heiße|heisse|mag|liebe)|mein name|meine hobbys)\b',value,re.I)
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
            clarifications=[];answered_model_question=False
            if previous and previous['state']=='needs_details' and (not requested(text) or _detail_reply(text)):
                prior=self.entries[previous['id']]
                clarifications=copy.deepcopy(prior.get('clarifications',[]))
                questions=[str(question) for question in previous.get('questions',[]) if str(question).strip()]
                if questions:clarifications.append({'questions':questions,'answer':text})
                clarifications=clarifications[-6:]
                answered_model_question='local' not in prior
                text=prior['text']+'\nZusätzliche Angaben: '+text
                if len(text)>2400:raise ValueError('Bauwunsch und zusätzliche Angaben sind zu lang. Bitte kürzer zusammenfassen.')
            stored=self.owners.get(owner,{}).get('model')
            answered_keys={_question_key(question) for turn in clarifications for question in turn['questions']}
            questions=[] if answered_model_question else [question for question in _clarification_questions(text) if _question_key(question) not in answered_keys]
            if questions:
                self.entries[key]={'owner':owner,'text':text,'updated':time.monotonic(),'clarifications':clarifications,'local':{'id':key,'state':'needs_details','stage':'clarifying','message':'Bevor ich den Entwurf starte, Sir: '+questions[0],'questions':questions}}
                self.owners[owner]={'id':key,'model':copy.deepcopy(stored)}
                return self.status(key,owner)
            references_current=bool(re.search(r'\b(?:es|bisher\w*|bestehend\w*|nochmal|erneut|alternativ\w*|weiter|daraus|daran)\b|\b(?:den|das|diesen|dieses|meinen|mein)\s+(?:entwurf|modell)|neue(?:n|r)? (?:entwurf|variante)',text,re.I))
            new_goal=requested(text) and not references_current
            previous_model=None if new_goal else stored
            from .workshop import DEFAULT
            spec=copy.deepcopy(previous_model['spec'] if previous_model else {**DEFAULT,'template':'custom','material':'plastic','thickness':3,'variant':'classic','finish':'unspecified'})
            request={'spec':spec,'request':_generation_brief(text,previous_model,clarifications),'automatic':True,'free_design':True}
            if previous_model:request['previous']=copy.deepcopy(previous_model)
            job=self.app.workshop.submit({'id':key,'request':request},owner)
            now=time.monotonic();self.entries[key]={'owner':owner,'text':text,'updated':now,'clarifications':clarifications}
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
            if 'local' in entry:
                entry['updated']=time.monotonic();return copy.deepcopy(entry['local'])
            return self._snapshot(self.app.workshop.status(key,owner),entry)

    def cancel(self,key,owner):
        owner=_owner(owner)
        if not isinstance(key,str) or not re.fullmatch(r'[a-f0-9]{32}',key):raise ValueError('Ungültige 3D-Auftragskennung.')
        with self.lock:
            entry=self.entries.get(key)
            if not entry or entry['owner']!=owner:raise ValueError('Dieser 3D-Auftrag ist für diese Sitzung nicht verfügbar.')
            if 'local' in entry:
                entry['local']={'id':key,'state':'cancelled','stage':'cancelled','message':'Der offene Bauwunsch wurde abgebrochen.'};return copy.deepcopy(entry['local'])
            return self._snapshot(self.app.workshop.cancel(key,owner),entry)

    def _snapshot(self,job,entry):
        state={'done':'ready'}.get(job['state'],job['state'])
        out={key:copy.deepcopy(job[key]) for key in ['id','stage','message']}
        out['state']=state;entry['updated']=time.monotonic()
        if 'elapsed' in job:out['elapsed']=job['elapsed']
        if state=='ready':
            model=job.get('result')
            if not isinstance(model,dict):return {**out,'state':'error','message':'Der 3D-Auftrag lieferte keinen verwendbaren Entwurf.'}
            if model.get('needs_details'):
                answered={_question_key(question) for turn in entry.get('clarifications',[]) for question in turn['questions']}
                questions=[question for question in model.get('questions',[]) if _question_key(question) not in answered]
                if questions:return {**out,'state':'needs_details','questions':copy.deepcopy(questions),'message':questions[0]}
                retained=self.owners.get(entry['owner'],{}).get('model')
                return {**out,'state':'error','message':'Die lokale KI hat eine bereits beantwortete Frage wiederholt. Deine bisherigen Angaben sind übernommen; es liegt noch kein passender neuer Entwurf vor.','reason':'repeated_question','previous_retained':bool(retained),**({'previous_model':copy.deepcopy(retained),'previous_guide':guide(retained,str(retained.get('brief') or entry['text']))}if retained else{})}

            model=copy.deepcopy(model)
            if isinstance(model.get('brief'),str):model['brief']=_source_brief(model['brief'])
            try:_validate_subject(model,entry['text'])
            except ValueError as error:
                retained=self.owners.get(entry['owner'],{}).get('model')
                return {**out,'state':'error','message':str(error),'previous_retained':bool(retained),**({'previous_model':copy.deepcopy(retained),'previous_guide':guide(retained,str(retained.get('brief') or entry['text']))}if retained else{})}
            questions=_adequacy_questions(model,entry['text'])
            if questions:
                retained=self.owners.get(entry['owner'],{}).get('model')
                return {**out,'state':'error','reason':'inadequate_model','message':'Die lokale KI hat deinen Bauwunsch noch nicht ausreichend modelliert. '+ ' '.join(questions),
                        'diagnostics':questions,'previous_retained':bool(retained),
                        **({'previous_model':copy.deepcopy(retained),'previous_guide':guide(retained,str(retained.get('brief') or entry['text']))} if retained else{})}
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
            self.open_offers.clear()
            for key,entry in list(self.entries.items()):
                if 'local' in entry:continue
                try:self.app.workshop.cancel(key,entry['owner'])
                except ValueError:pass
            self.entries.clear();self.owners.clear()

    def stop(self):
        self.clear()
