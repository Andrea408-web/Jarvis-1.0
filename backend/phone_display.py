"""Ephemeral iPhone identification hints from local OCR, never general image recognition.

Only whitelisted product names/model codes and a labelled iOS version leave this
module. Photos, raw OCR, serial numbers and IMEIs are not returned or written.
"""
import base64
import re
from . import native_vision

MAX_IMAGE = 4 * 1024 * 1024
# Deliberately bounded: unlisted codes are not guessed from visual similarity.
MODEL_CODES = {
    'A1428':'iPhone 5', 'A1429':'iPhone 5', 'A1442':'iPhone 5',
    'A1453':'iPhone 5s', 'A1457':'iPhone 5s', 'A1530':'iPhone 5s', 'A1533':'iPhone 5s',
    'A1549':'iPhone 6', 'A1586':'iPhone 6', 'A1589':'iPhone 6',
    'A1522':'iPhone 6 Plus', 'A1524':'iPhone 6 Plus', 'A1593':'iPhone 6 Plus',
    'A1633':'iPhone 6s', 'A1688':'iPhone 6s', 'A1700':'iPhone 6s',
    'A1662':'iPhone SE (1. Generation)', 'A1723':'iPhone SE (1. Generation)', 'A1724':'iPhone SE (1. Generation)',
    'A1660':'iPhone 7', 'A1778':'iPhone 7', 'A1779':'iPhone 7',
    'A1863':'iPhone 8', 'A1905':'iPhone 8', 'A1906':'iPhone 8',
    'A1865':'iPhone X', 'A1901':'iPhone X', 'A1902':'iPhone X',
}
NAMES = ['iPhone '+str(n)+suffix for n in [4,5,6,7,8,11,12,13,14,15,16,17] for suffix in ['']]
NAMES += ['iPhone 4s','iPhone 5c','iPhone 5s','iPhone 6 Plus','iPhone 6s','iPhone 6s Plus',
          'iPhone 7 Plus','iPhone 8 Plus','iPhone X','iPhone XR','iPhone XS','iPhone XS Max','iPhone SE']
NAMES += ['iPhone '+str(n)+suffix for n in range(11,18) for suffix in [' Pro',' Pro Max']]
NAMES += ['iPhone 12 mini','iPhone 13 mini','iPhone 14 Plus','iPhone 15 Plus','iPhone 16 Plus','iPhone 16e']
NAME_PATTERN = re.compile(r'\b('+ '|'.join(re.escape(name) for name in sorted(NAMES,key=len,reverse=True)) +r')(?!\w|\s+(?:Pro|Max|mini|Plus)\b)',re.I)
CANONICAL = {name.casefold():name for name in NAMES}


def _reply(available=False):
    return {'available':available,'needs_confirmation':True,'candidates':[], 'ios_version':None,
            'message':'Das genaue iPhone-Modell konnte nicht lokal aus lesbarem Text bestimmt werden. Trage Modellname und iOS-Version unter Einstellungen → Allgemein → Info manuell ein.',
            'privacy':'Das Bild wird nur für diesen lokalen Scan verarbeitet. Kein Bild, Rohtext, Seriennummer oder IMEI wird hier gespeichert oder zurückgegeben.'}


def scan(body, analyzer=None):
    if not isinstance(body,dict) or set(body)!={'image','mime'}:raise ValueError('Bitte nur Foto und Bildformat angeben.')
    encoded,mime=body['image'],body['mime']
    if not isinstance(mime,str) or mime not in {'image/jpeg','image/png'}:raise ValueError('Bitte ein JPEG- oder PNG-Foto verwenden.')
    if not isinstance(encoded,str) or not 1<=len(encoded)<=5592408:raise ValueError('Bitte ein Foto bis 4 MB verwenden.')
    try:image=base64.b64decode(encoded,validate=True)
    except ValueError:raise ValueError('Das Foto ist nicht gültig kodiert.') from None
    signature=image.startswith(b'\xff\xd8\xff') if mime=='image/jpeg' else image.startswith(b'\x89PNG\r\n\x1a\n')
    if not signature or not 1<=len(image)<=MAX_IMAGE:raise ValueError('Das Fotoformat stimmt nicht oder das Foto überschreitet 4 MB.')
    try:findings=(analyzer or native_vision.analyze)(image)
    except (OSError,ValueError,RuntimeError,AttributeError,TypeError):return _reply()
    if not isinstance(findings,dict) or not findings.get('available'):return _reply()
    result=_reply(True);text=findings.get('text','')
    if not isinstance(text,str):return result
    text=text[:20000];candidates={}
    def evidence(name,kind,value):
        entry=candidates.setdefault(name,{'name':name,'evidence':[]})
        item={'type':kind,'value':value}
        if item not in entry['evidence']:entry['evidence'].append(item)
    for match in re.finditer(r'\bA\d{4}\b',text,re.I):
        code=match[0].upper()
        if code in MODEL_CODES:evidence(MODEL_CODES[code],'model_number',code)
    for match in NAME_PATTERN.finditer(text):
        name=CANONICAL[match[0].casefold()]
        # 'iPhone SE' alone cannot establish which SE generation this is.
        if name=='iPhone SE' and any(row.startswith('iPhone SE (') for row in candidates):continue
        evidence(name,'model_name',name)
    version=re.search(r'\b(?:iOS(?:[ -]Version)?|Software[ -]?Version)\s*[:：]?\s*(\d{1,2}(?:\.\d{1,2}){0,2})\b',text,re.I)
    if version:result['ios_version']=version[1]
    result['candidates']=list(candidates.values())[:6]
    if len(result['candidates'])==1:
        result['message']='Ein Modellhinweis wurde aus lesbarem Text erkannt. Bitte mit Einstellungen → Allgemein → Info abgleichen und bestätigen; das Foto allein beweist das Modell nicht.'
    elif result['candidates']:
        result['message']='Es wurden mehrere Modellhinweise gelesen. Wähle erst nach Abgleich mit Einstellungen → Allgemein → Info; die Hinweise können widersprüchlich sein.'
    return result
