"""Normalize spoken request wrappers without changing quoted task contents."""
import re

_NAMES = r'jarvis|astra|asta|astda|astrid|asuka|aeris|abriss'
_VERBS = {'öffnen':'öffne', 'starten':'starte', 'erstellen':'erstelle',
          'bauen':'baue', 'schreiben':'schreibe', 'machen':'mach',
          'gestalten':'gestalte', 'entwickeln':'entwickle', 'suchen':'suche',
          'öffnest':'öffne', 'startest':'starte', 'erstellst':'erstelle',
          'baust':'baue', 'schreibst':'schreibe', 'machst':'mach'}
_ACTION = r'öffne|starte|erstell\w*|bau\w*|schreib\w*|mach\w*|gestalt\w*|entwickl\w*|suche|zeig\w*|notier\w*|speicher\w*|beauftrag\w*'


def normalize(text):
    value=text.strip()
    value=re.sub(r'^(?:hey\s+|hallo\s+)?(?:'+_NAMES+r')[,:!\s]+', '', value, flags=re.I)
    addressed=value
    value=re.sub(r'^(?:kannst|könntest|würdest)\s+du\s+', '', value, flags=re.I)
    value=re.sub(r'^(?:ich (?:möchte|will),?\s+dass du\s+)', '', value, flags=re.I)
    value=re.sub(r'^(?:(?:bitte|mal|doch|mir|für mich)\s+)+', '', value, flags=re.I)
    # In German polite requests the action is often the last word.
    found=re.fullmatch(r'(.+?)\s+('+ '|'.join(_VERBS) +r')[?.!\s]*',value,re.I|re.S)
    if found and not re.match(r'^(?:'+_ACTION+r'|was|wie|warum|wieso|wer|wann|wo|welche|ich)\b',value,re.I):
        value=_VERBS[found[2].lower()]+' '+found[1]
    value=re.sub(r'^('+_ACTION+r')\s+(?:(?:bitte|mal|doch|mir|für mich)\s+)+',r'\1 ',value,flags=re.I)
    # A wish for an artifact is a request, not a general chat question.
    value=re.sub(r'^ich (?:möchte|will|brauche)\s+(?=(?:eine?|einen|meine?)\s+(?:website|webseite|homepage|landingpage|text|lernplan|plan|checkliste|werbeclip)\b)', 'erstelle ',value,flags=re.I)
    if not re.match(r'^(?:'+_ACTION+r')\b',value,re.I):return addressed
    return value


def negated_request(text):
    # Inspect only the action prefix, not text the user wants written.
    prefix=re.split(r'[:\n]|\b(?:über|zum thema|mit dem (?:text|inhalt))\b',text,maxsplit=1,flags=re.I)[0]
    return bool(re.search(r'\b(?:nicht|keine[nmrs]?|niemals)\b',prefix,re.I))
