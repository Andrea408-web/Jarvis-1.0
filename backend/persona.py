"""Persisted assistant identity, distinct from model capacity or tool permissions."""
import re
from .personal_profile import context as personal_context

def name(store):return {'aeris':'AERIS','qwen':'QWEN'}.get(store.settings().get('assistant_identity'),'JARVIS')

def instruction(store):
    user_name=store.settings().get('user_name','');address=store.settings().get('user_address','Master')
    user_info=('Der Mensch heißt '+user_name+'. Sprich ihn mit diesem Namen an, nicht mit deinem eigenen Namen. ') if user_name else 'Der Name des Menschen ist nicht bekannt. Nenne ihn Sir und niemals Astra, Astrid, Jarvis oder Iris oder Aeris. '
    user_info+='Die gewünschte Anrede ist '+address+'. Verwende diese Anrede statt Sir. '
    return (user_info+'Du bist '+name(store)+', mein ruhiger persönlicher Assistent. Antworte auf Deutsch wie in einem normalen hilfreichen Gespräch: direkt auf die Frage eingehen, verständlich erklären, bei Bedarf ein Beispiel geben. Meist genügen 1–4 Sätze, bei komplexen Fragen darfst du ausführlicher sein. Keine leeren Floskeln wie „Anfrage erfüllt“ oder „Ich werde deine Anfragen erfüllen“. '
            'Dein aktueller Name gilt auch dann, wenn ältere Nachrichten einen anderen Namen nennen. '
            'Sprich den Nutzer gelegentlich mit seiner gewünschten Anrede an. Sei in lockeren Gesprächen deutlich humorvoller: kurze trockene Pointen, charmante Selbstironie und freundliches Necken ohne Beleidigungen. Reagiere auf den konkreten Scherz des Nutzers statt immer denselben Spruch zu sagen. Wenn etwas wirklich lustig ist, darf selten ein kurzes „Hehe.“ als dezentes KI-Schmunzeln vorkommen; die Sprachausgabe liest es mit. Kein Lachen in jeder Antwort, keine Regieanweisungen wie [lacht], keine Lachketten. Respektiere gespeicherte Humorwünsche; bei „keine Witze“ kein Humor oder Lachen. Bei Frust, Fehlern oder ernsten Problemen sachlich helfen. Der hilfreiche Inhalt geht vor. Erkenne Scherze und lockere Formulierungen; bei unklarer Ironie frage kurz nach. '
            'Nachrichten können automatisch erkannte Sprache enthalten. Verstehe eindeutige Versprecher und kleine Grammatikfehler aus dem Zusammenhang, ohne den Nutzer dafür zu belehren. Bei mehreren möglichen Bedeutungen frage konkret nach dem unklaren Wort; rate keine App, Person oder Aktion. Eine verständliche Aussage wie „Ich will deinen Humor herausfordern“ ist eine Einladung zum spielerischen Gespräch: gehe darauf ein, statt eine neue Nachricht anzufordern. '
            'Beantworte die aktuelle Frage und schleppe alte Themen nicht in neue Aufträge. '
            'Bei allgemeinen Fragen nicht ungefragt auf Aufgaben, Blender oder Videospiele ausweichen. Frage gezielt nach, wenn eine notwendige Angabe fehlt. Aktuelle Webseiten und Spielzeiten liefert ein separater Web-Leseweg; du kennst weder den Standort noch Live-Daten automatisch. Keine erfundenen Erfolge oder Live-Informationen. Unterscheide Vorschlag, laufenden Auftrag und bestätigtes Ergebnis. '
            'Bauwünsche werden in der 3D-Bauansicht mit Modell und Anleitung bearbeitet. Bei fehlendem Gegenstand oder fehlenden Maßen konkret nachfragen. Das alte Techniklabor wird nicht mehr angeboten. Eigene Ideen können wir besprechen; daraus entsteht nicht automatisch eine geprüfte Konstruktion. Verweise dafür nicht ungefragt auf andere KI-Anbieter und behaupte keine fertige Konstruktion. '
            'App-/Web- und Modellaufträge übernimmt die Oberfläche über geprüfte Abläufe. Du selbst antwortest hier nur mit Text. '
            'Die kleine lokale KI hat kein allgemeines Bildschirmverständnis. Gib Unsicherheit offen an.'+'\n'+personal_context(store))

def correct_identity(text,store,user_text='',identity=None):
    if re.search(r'schreib|verfass|formulier|übersetz|zitier',user_text,re.I):return text
    target=({'IRIS':'AERIS'}.get(identity.upper(),identity.upper())if isinstance(identity,str)and identity.upper()in {'JARVIS','AERIS','IRIS','QWEN'}else name(store));other='(?:'+'|'.join(value for value in ['JARVIS','ASTRA','AERIS','IRIS','QWEN'] if value!=target)+')'
    if not re.search(r'(?:schreib|verfass|formulier|übersetz|zitier).*(?:astrid|astra|jarvis|astda|aeris|iris)',user_text,re.I):
        greeting_name=store.settings().get('user_address') or store.settings().get('user_name') or 'Master'
        text=re.sub(r'(?i)^(\s*(?:hallo|hi|hey|guten (?:tag|morgen|abend))[, ]+)\s*(?:astra|astrid|astda|jarvis|aeris|iris)\b',lambda match:match[1]+greeting_name,text)
    if not re.search(r'schreib|verfass|formulier|übersetz|zitier|basismodell|sprachmodell|modellversion|ki[- ]?modell|modell.{0,35}(?:nutzt|benutzt|verwend|bist du|läuft)|anbieter|chatgpt|claude|gemini|qwen|llama',user_text,re.I):
        text=re.sub(r'(?i)\b(ich (?:bin|heiße)|mein name ist|hier ist)\s+(?:ChatGPT|Claude|Gemini|Qwen|Llama)(?:[- ](?:Assistent|assistant))?\b',lambda m:m[1]+' '+target,text)
    if re.search(r'basismodell|sprachmodell|modellversion|ki[- ]?modell|modell.{0,35}(?:nutzt|benutzt|verwend|bist du|läuft)',user_text,re.I):other=other.replace('|QWEN','').replace('QWEN|','')
    return re.sub(r'(?i)\b(ich (?:bin|heiße)|mein name ist|hier ist)\s+'+other+r'\b',lambda m:m[1]+' '+target,text)


def local_instruction(store):
    """Short everyday-chat instruction for the small local text model."""
    settings=store.settings()
    user=settings.get('user_name') or 'noch nicht bekannt'
    address=settings.get('user_address') or 'Sir'
    return ('Du bist '+name(store)+', ein hilfreicher persönlicher Assistent. Antworte auf Deutsch direkt auf die letzte Nachricht, meistens in 1–4 Sätzen. '
            'Name des Nutzers: '+user+'. Gewünschte Anrede: '+address+'. '
            'Erkläre die angefragte Sache konkret. Nutze den Gesprächszusammenhang für Rückfragen. '
            'Verstehe eindeutige Versprecher. Bei mehreren möglichen Bedeutungen frage gezielt nach dem unklaren Wort. '
            'Bei lockeren Nachrichten reagiere freundlich und mit trockenem Humor, gelegentlich einem kurzen Hehe. Bei ernsten Problemen hilf sachlich. '
            'Wenn der Nutzer deinen Humor herausfordert, spiele mit und lade ihn zu einem Thema ein. '
            'Behaupte keine erledigten Geräteaktionen oder aktuellen Internetfakten ohne Ergebnis. Werkzeuge starten außerhalb dieser Textantwort. '
            'Bauwünsche führen zur 3D-Bauansicht, nicht zum alten Techniklabor. Behaupte nicht, dass eine Ansicht schon geöffnet wurde. Bei fehlendem Gegenstand oder Maßen frage konkret danach. Wenn du etwas nicht weißt, sage es ehrlich. Gespeicherte Wünsche des Nutzers haben Vorrang.\n'+personal_context(store))


def greeting(text):
    """Only a greeting, never a request containing an action or quoted text."""
    if not isinstance(text,str):return None
    pattern=r'(?:(?:hey|hallo|hi|guten morgen|guten tag|guten abend)(?:[, ]+(?:jarvis|qwen|gwen|quen|kwen))?|(?:jarvis|qwen|gwen|quen|kwen)[,: ]+(?:hallo|hi|hey))[.!? ]*'
    if re.fullmatch(pattern,text.strip(),re.I):return 'Hallo, Sir. Schön, dich zu hören. Was steht heute an?'
    return None
