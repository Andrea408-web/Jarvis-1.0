"""Fresh public company excerpts, without invented metrics or model-generated facts."""
import html
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import quote_plus,urlsplit
from http.client import HTTPException
from .web_assistant import SEARCH,Page,public_url


def requested(text):
    if not isinstance(text,str):return None
    value=text.strip()
    match=re.match(r'^(?:zeig\w*|öffne|recherchiere|erzähl\w*)\s+(?:(?:mir|bitte|mal|etwas|was|ein bisschen|von|über|zu|dem|der|das|die|den)\s+)*(?:unternehmen|firma)\s+(.+)',value,re.I)
    if not match:
        match=re.match(r'^(?:zeig\w*|erzähl\w*)\s+(?:(?:mir|bitte|mal|etwas|was|von|über|zu)\s+)*(Apple|Microsoft|Tesla|Nike|Adidas)[.!? ]*$',value,re.I)
    if not match:return None
    name=re.split(r'\s+(?:so ein bisschen|ein bisschen|irgendwas|bitte|anzeigen|zeigen)\b',match[1],maxsplit=1,flags=re.I)[0].strip(' .!?"„“')
    return name if 1<len(name)<=80 and not re.search(r'https?://|[<>\n]',name) else None


def lookup(app,name,reader=None,clock=None):
    if not isinstance(name,str) or not 2<=len(name.strip())<=80:raise ValueError('Bitte einen Unternehmensnamen angeben.')
    name=name.strip();now=(clock or (lambda:datetime.now(ZoneInfo('Europe/Berlin'))))()
    board={'name':name,'retrieved_at':now.isoformat(),'sources':[],'status':'unavailable','note':'Keine aktuellen Kennzahlen oder Kurse bestätigt.'}
    if not app.store.settings().get('web_enabled',True):return {'reply':'Die öffentliche Websuche ist ausgeschaltet.','company':board,'view':'company','sources':[],'proposals':[]}
    read=reader or app.web.reader
    official={'apple':'https://www.apple.com/de/','microsoft':'https://www.microsoft.com/de-de/','tesla':'https://www.tesla.com/de_de'}
    url=official.get(name.casefold())
    try:
        if url:
            raw,final=read(url)
            if not public_url(final):raise ValueError()
            page=Page();page.feed(raw)
            fragments=[' '.join(value.split()) for value in page.text]
            excerpts=[]
            for value in fragments:
                if 45<=len(value)<=900 and not re.search(r'cookie|datenschutz|privacy|javascript|navigation|alle rechte',value,re.I) and value not in excerpts:excerpts.append(value)
                if len(excerpts)==3:break
            title=re.search(r'<title[^>]*>(.*?)</title>',raw,re.I|re.S)
            board['sources']=[{'title':html.unescape(re.sub('<[^>]*>','',title[1]))[:150] if title else name+' · Offizielle Website','url':final,'text':'\n'.join(excerpts)[:1800] or 'Die Seite ist erreichbar, lieferte aber keinen geeigneten Textauszug.','kind':'official_page'}]
        else:
            raw,_=read(SEARCH+quote_plus(name+' Unternehmen offizielle Website Produkte'));page=Page();page.feed(raw)
            board['sources']=[{'title':str(row.get('title') or urlsplit(row['url']).hostname)[:150],'url':row['url'],'text':str(row.get('snippet') or 'Kein Suchauszug verfügbar.')[:600],'kind':'search_excerpt'} for row in page.links[:20] if public_url(row.get('url'))][:4]
        if board['sources']:board['status']='retrieved';board['note']='Öffentliche Seiten-/Suchauszüge, gerade abgerufen. Keine Echtzeitkurse oder geprüften Unternehmenskennzahlen.'
    except (ValueError,OSError,TimeoutError,HTTPException,RecursionError):pass
    if board['status']=='retrieved':
        reply='Hier sind die gerade abgerufenen öffentlichen Quellen zu '+name+', Sir. '+board['sources'][0]['text'][:430]
    else:
        reply='Ich konnte die öffentlichen Quellen zu '+name+' gerade nicht abrufen, Sir. Ich zeige dir keine erfundenen aktuellen Daten.'
        if url:board['sources']=[{'title':name+' · Offizielle Website','url':url,'text':'Direkter Link; Inhalt konnte hier gerade nicht gelesen werden.','kind':'link_only'}]
    return {'reply':reply,'company':board,'view':'company','sources':[{'title':s['title'],'url':s['url']} for s in board['sources']],'proposals':[]}
