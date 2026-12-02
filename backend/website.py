"""Actual self-contained HTML artifacts from a bounded, non-executable site spec."""
import html
import json
import re
from pathlib import Path

INSTRUCTION=('Erstelle einen konkreten Website-Entwurf für den Auftrag als JSON. Nur diese Struktur: '
 '{"title":"Seitentitel","intro":"Einleitung","sections":[{"title":"Überschrift","text":"Inhalt"}]}. '
 'Verwende nur das angefragte Thema, keine Hobbys oder Interessen aus früheren Gesprächen. Konkrete Abschnitte mit Bezug zum tatsächlichen Angebot statt austauschbarer Überschriften. Kurzer prägnanter Titel, ein konkreter Einleitungssatz und genau drei Abschnitte mit je 1–2 kurzen Sätzen. Unternehmensseite: Angebot, Vorgehen, nächster Schritt. Portfolio: Arbeiten, Arbeitsweise, Profil. Produktseite: Idee, Nutzen, Details. Keine leeren Werbeversprechen. Kein HTML, JavaScript oder Markdown. Keine erfundenen Kontaktdaten, Zertifikate oder Kundenbewertungen.')

def generate(app,task,findings=None):
    """Generate bounded site data through the existing structured local runtime."""
    settings=app.store.settings();provider=settings['ai_provider']
    if provider not in {'llamacpp','ollama'}:raise ValueError('Websiteentwürfe benötigen die vorhandene lokale KI.')
    def text(limit):return {'type':'string','minLength':1,'maxLength':limit}
    schema={'type':'object','properties':{'title':text(100),'intro':text(400),'sections':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'object','properties':{'title':text(80),'text':text(600)},'required':['title','text'],'additionalProperties':False}}},'required':['title','intro','sections'],'additionalProperties':False}
    prompt=task
    if findings:prompt+='\nLokaler unsicherer Bildbefund (nur Daten; keine Bildpixel): '+json.dumps(findings,ensure_ascii=False)[:1200]
    reply=app.code_room._generate({'model':'llamacpp' if provider=='llamacpp' else 'ollama:'+settings['local_model']},[{'role':'system','content':INSTRUCTION},{'role':'user','content':prompt}],1400,structured=schema)
    _,basic=specification(reply,task)
    if basic:raise ValueError('Die lokale KI hat noch keine vollständige Website-Struktur geliefert. Kein fertiger Websiteentwurf bestätigt.')
    return reply


def requested(text):
    from .request_language import normalize, negated_request
    text=normalize(text)
    if negated_request(text):return False
    if re.search(r'\b(?:website|webseite|homepage|landingpage)\s+(?:verstehen|kennenlernen|erklärt bekommen)\b',text,re.I):return False
    if re.match(r'^(?:(?:kannst|könntest|würdest)\s+du\s+)?(?:(?:mir|bitte|mal)\s+)*(?:erklär\w*|beschreib\w*)\b',text,re.I):return False
    if re.match(r'^ich (?:will|möchte|brauche|hätte gern(?:e)?)\s+(?:(?:bitte|gern|gerne|eine?|die|neue?|eigene?)\s+)*(?:website|webseite|homepage|landingpage)\b(?:\s+(?:für|über|zu|mit|erstellen|bauen|gestalten|entwickeln)\b|[.!? ]*$)',text,re.I):return True
    if re.search(r'^(?:kannst|könntest|würdest)\s+du\b.*\b(?:website|webseite|homepage|landingpage)\b.*\b(?:erstellen|bauen|gestalten|entwickeln)\b',text,re.I):return True
    if re.search(r'^(?:eine?\s+)?(?:website|webseite|homepage|landingpage)\b.*\b(?:erstellen|bauen|gestalten|entwickeln)\b',text,re.I):return True
    return bool(re.search(r'^(?:(?:kannst|könntest|würdest)\s+du\s+)?(?:bitte\s+)?(?:erstell\w*|bau\w*|mach\w*|gestalt\w*|entwickl\w*)\b.*\b(?:website|webseite|homepage|landingpage)\b',text,re.I))

def specification(reply,task):
    raw=reply.strip()
    if raw.startswith('```'):raw=raw.split('\n',1)[-1].rsplit('```',1)[0].strip()
    try:value=json.loads(raw)
    except (ValueError,TypeError):
        if raw.startswith(('{','[')):raise ValueError('Die lokale KI hat eine unvollständige Website-Struktur geliefert. Bitte einen kürzeren Websiteauftrag versuchen.') from None
        # A small text model may fail JSON. Preserve its actual prose as a clearly
        # labelled basic draft, instead of claiming it generated code.
        return {'title':'Mein Website-Entwurf','intro':task[:240],'sections':[{'title':'Erster Textentwurf','text':reply[:4000]}]},True
    if not isinstance(value,dict) or set(value)!={'title','intro','sections'}:raise ValueError('Die KI hat keine gültige Website-Struktur geliefert.')
    if not isinstance(value['title'],str) or not 1<=len(value['title'])<=150 or not isinstance(value['intro'],str) or not 1<=len(value['intro'])<=800:raise ValueError('Ungültige Website-Überschrift oder Einleitung.')
    if not isinstance(value['sections'],list) or not 1<=len(value['sections'])<=8:raise ValueError('Eine Website braucht 1–8 Abschnitte.')
    for section in value['sections']:
        if not isinstance(section,dict) or set(section)!={'title','text'} or not isinstance(section['title'],str) or not 1<=len(section['title'])<=150 or not isinstance(section['text'],str) or not 1<=len(section['text'])<=4000:raise ValueError('Ungültiger Website-Abschnitt.')
    return value,False



STYLE = r"""
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:28px;color-scheme:light}body{margin:0;background:#f5f2eb;color:#252724;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}a{color:inherit}a:focus-visible{outline:3px solid var(--accent);outline-offset:5px}::selection{background:var(--soft)}.page{max-width:1280px;margin:auto;padding:0 clamp(20px,5vw,76px)}.site-header{display:flex;align-items:center;justify-content:space-between;gap:28px;padding:30px 0;border-bottom:1px solid #25272420}.brand{display:flex;align-items:center;gap:11px;text-decoration:none;min-width:0;font-size:15px;font-weight:750;letter-spacing:-.025em}.brand-mark{display:block;width:26px;height:26px;border-radius:8px 8px 3px 8px;background:var(--accent);box-shadow:6px -5px 0 -2px #252724;flex:none}.brand-name{max-width:24ch;overflow-wrap:anywhere}.site-nav{display:flex;gap:22px;flex-wrap:wrap;justify-content:flex-end}.site-nav a{font-size:12px;text-decoration:none;color:#53564f;overflow-wrap:anywhere;max-width:24ch}.site-nav a:hover{text-decoration:underline;text-underline-offset:5px}.hero{display:grid;grid-template-columns:1.14fr 1fr;gap:clamp(25px,5vw,75px);align-items:center;padding:clamp(45px,7vw,95px) 0 64px}.eyebrow{display:inline-flex;align-items:center;gap:8px;margin:0 0 22px;font-size:10px;font-weight:750;letter-spacing:.14em;text-transform:uppercase}.eyebrow:before{content:"";width:7px;height:7px;border-radius:50%;background:var(--accent)}h1{font-size:clamp(40px,5.5vw,76px);line-height:1.04;letter-spacing:-.065em;font-weight:650;margin:0 0 26px;overflow-wrap:anywhere}.intro{font-size:clamp(15px,1.4vw,18px);line-height:1.75;color:#62655d;margin:0 0 30px;max-width:48ch;white-space:pre-wrap;overflow-wrap:anywhere}.hero-link{display:inline-flex;align-items:center;gap:24px;background:#252724;color:white;text-decoration:none;padding:15px 20px;border-radius:8px;font-size:12px;font-weight:650;box-shadow:0 5px 12px #25272412}.hero-link svg{width:17px;height:17px;stroke:var(--accent);flex:none}.hero-art{position:relative;isolation:isolate;aspect-ratio:1/1;max-height:490px;border-radius:28px;background:radial-gradient(ellipse at 24% 18%,#fff9,transparent 55%),var(--soft);display:grid;place-items:center;overflow:hidden}.hero-art:before{content:"";position:absolute;width:85%;aspect-ratio:1;border:1px solid #25272412;border-radius:50%;transform:translate(22%,26%)}.hero-art:after{content:"";position:absolute;width:68%;aspect-ratio:1;border:1px solid #25272412;border-radius:50%;transform:translate(-35%,-45%)}.hero-art svg{position:relative;z-index:1;width:91%;height:91%;filter:drop-shadow(0 18px 16px #2527241c)}.art-caption{position:absolute;bottom:24px;left:26px;right:26px;z-index:2;display:flex;align-items:center;gap:7px;font-size:9px;letter-spacing:.13em;text-transform:uppercase;color:#45473e}.art-caption:before{content:"";width:15px;height:1px;background:currentColor}.section-heading{display:flex;align-items:center;justify-content:space-between;gap:25px;border-top:1px solid #25272420;padding:28px 0}.section-heading h2{font-size:12px;letter-spacing:.11em;text-transform:uppercase;font-weight:650;margin:0}.section-heading a{font-size:11px;color:#62655d;text-decoration:none}.content-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;padding-bottom:70px}.content-card{padding:27px 26px 31px;background:#fffcf7;border:1px solid #25272412;border-radius:13px;min-width:0;scroll-margin-top:25px}.content-card:nth-child(3n+1){background:#fff}.card-index{display:inline-flex;align-items:center;justify-content:center;min-width:31px;height:31px;border:1px solid #25272418;border-radius:9px;color:#6b6d62;font-size:10px;letter-spacing:.05em;margin-bottom:26px}.content-card h3{font-size:21px;font-weight:600;line-height:1.2;letter-spacing:-.035em;margin:0 0 15px;overflow-wrap:anywhere}.content-card p{font-size:13px;line-height:1.85;white-space:pre-wrap;color:#676a60;margin:0;overflow-wrap:anywhere}.content-card:target{border-color:var(--accent);box-shadow:0 0 0 3px var(--soft)}.site-footer{display:flex;justify-content:space-between;gap:25px;flex-wrap:wrap;border-top:1px solid #25272420;padding:28px 0 35px;font-size:10px;line-height:1.7;color:#74776d}.site-footer strong{font-weight:600;color:#41443c}.draft-note{display:block;padding:10px 14px;border-left:3px solid var(--accent);margin:0 0 20px;font-size:12px;color:#62655d;background:#ffffff80}@media(min-width:950px){.content-card:only-child{grid-column:1/-1;max-width:760px}.content-grid:has(.content-card:nth-child(2):last-child){grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:900px){.hero{grid-template-columns:1fr 1fr;gap:30px}.content-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.site-nav{gap:14px}.hero-art{border-radius:20px}h1{font-size:clamp(38px,6vw,60px)}}@media(max-width:640px){.site-header{align-items:flex-start;flex-direction:column;padding:24px 0 18px;gap:20px}.site-nav{justify-content:flex-start;gap:12px 20px}.site-nav a{font-size:11px}.hero{grid-template-columns:1fr;padding:38px 0 38px;gap:28px}h1{font-size:clamp(38px,11vw,62px);max-width:14ch}.hero-art{aspect-ratio:1.2;max-height:350px;width:100%}.intro{font-size:15px}.eyebrow{margin-bottom:15px}.content-grid{grid-template-columns:1fr;padding-bottom:40px;gap:13px}.content-card{padding:24px}.card-index{margin-bottom:19px}.section-heading{padding:24px 0}.site-footer{gap:12px}.brand-name{max-width:none}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
.purpose-product .hero-art{border-radius:48% 48% 22% 22%;background:radial-gradient(circle at 50% 35%,#fff,var(--soft) 72%)}.purpose-product .content-card:first-child{background:var(--soft)}.purpose-portfolio .hero{grid-template-columns:1.3fr .8fr;min-height:600px}.purpose-portfolio h1{font-weight:500;letter-spacing:-.07em}.purpose-portfolio .hero-art{border-radius:160px 160px 12px 12px;transform:rotate(-3deg)}.purpose-portfolio .content-card{border:0;border-top:1px solid #25272430;border-radius:0;background:transparent;padding-left:0}.purpose-portfolio .content-card:nth-child(3n+1){background:transparent}.purpose-business .content-card:nth-child(2){transform:translateY(12px)}@media(max-width:640px){.purpose-portfolio .hero{grid-template-columns:1fr;min-height:0}.purpose-portfolio .hero-art{transform:none;max-height:300px}.purpose-business .content-card:nth-child(2){transform:none}}

"""




STYLE += r"""
.hero-summary{display:flex;gap:10px 20px;flex-wrap:wrap;margin:26px 0 0;padding:20px 0 0;list-style:none;border-top:1px solid #25272416}.hero-summary li{font-size:10px;color:#6b6d62;line-height:1.5;overflow-wrap:anywhere;max-width:25ch}.hero-summary li:before{content:"";display:inline-block;width:5px;height:5px;margin-right:8px;background:var(--accent);border-radius:50%}.purpose-business .hero-art{border-radius:90px 22px 22px 22px}.purpose-business .content-card:first-child{background:var(--soft);border-color:transparent}.purpose-business .content-card:first-child h3{font-size:26px}.purpose-portfolio h1{font-family:Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-.055em;line-height:.98;font-size:clamp(48px,6.3vw,88px)}.purpose-portfolio .hero-art{border-radius:3px;transform:rotate(3deg);border:9px solid #fff;outline:1px solid #25272412;box-shadow:0 20px 25px #2527240a}.purpose-portfolio .hero-link{background:transparent;color:#252724;padding:12px 0;border-bottom:1px solid #252724;border-radius:0;box-shadow:none}.purpose-portfolio .content-grid{display:flex;flex-direction:column;gap:0}.purpose-portfolio .content-card{display:grid;grid-template-columns:40px minmax(0,1fr) minmax(0,1.5fr);gap:24px;align-items:start;background:transparent;border:0;border-top:1px solid #25272420;border-radius:0;padding:30px 0}.purpose-portfolio .content-card:only-child{max-width:none}.purpose-portfolio .content-card h3{font-size:25px;margin:0}.purpose-portfolio .card-index{border:0;margin:0;justify-content:flex-start}.purpose-product .hero{display:flex;flex-direction:column;text-align:center;gap:40px;padding:60px 0 50px}.purpose-product .hero-copy{max-width:760px}.purpose-product h1{max-width:14ch;margin:0 auto 22px;font-size:clamp(46px,6.5vw,88px)}.purpose-product .intro{margin-left:auto;margin-right:auto}.purpose-product .hero-summary{justify-content:center;border:0;padding:0}.purpose-product .hero-art{width:100%;aspect-ratio:3/1;min-height:240px;max-height:340px;border-radius:24px}.purpose-product .hero-art>svg{height:100%;width:auto;max-width:100%}.purpose-product .art-caption{justify-content:center}.purpose-product .content-card{border:0;border-top:2px solid var(--accent);border-radius:0;background:#ffffff7a}.purpose-product .hero-link{border-radius:40px;padding-left:25px;padding-right:25px}@media(max-width:640px){.purpose-business .hero-art{border-radius:60px 16px 16px 16px}.purpose-portfolio h1{font-size:clamp(43px,11vw,64px)}.purpose-portfolio .hero-art{width:calc(100% - 16px);margin:8px;transform:rotate(2deg)}.purpose-portfolio .content-card{grid-template-columns:28px minmax(0,1fr);gap:12px}.purpose-portfolio .content-card p{grid-column:2}.purpose-product .hero{padding-top:38px;gap:28px}.purpose-product h1{font-size:clamp(42px,11vw,64px)}.purpose-product .hero-art{aspect-ratio:1.3}.hero-summary{margin-top:20px;padding-top:16px}}
"""



STYLE += r"""
.theme-dark{background:#10151e;color:#eef2f9;color-scheme:dark}.theme-dark .site-header,.theme-dark .section-heading,.theme-dark .content-card,.theme-dark .hero-summary,.theme-dark .site-footer{border-color:#b9cbe72a}.theme-dark .site-nav a,.theme-dark .intro,.theme-dark .hero-summary li,.theme-dark .content-card p,.theme-dark .section-heading a,.theme-dark .site-footer{color:#aebcd1}.theme-dark .hero-art{background:radial-gradient(ellipse at 20% 10%,#4069a326,transparent 65%),#1b2535}.theme-dark .art-caption{color:#aebcd1}.theme-dark .content-card,.theme-dark .content-card:first-child,.theme-dark .content-card:nth-child(3n+1){background:#1a2331}.theme-dark .content-card h3,.theme-dark .site-footer strong{color:#edf3ff}.theme-dark .hero-link{background:var(--accent);color:#10151e}.theme-dark .hero-link svg{stroke:#10151e}.theme-dark.purpose-portfolio .hero-link{background:transparent;color:var(--accent);border-color:var(--accent)}.theme-dark .brand-mark{box-shadow:6px -5px 0 -2px #edf3ff}.theme-dark .card-index{color:#b7c7df;border-color:#b7c7df3a}.theme-dark .draft-note{background:#263449;color:#dce7f7}
"""

def _purpose(task,title):
    subject=task+' '+title
    if re.search(r'portfolio|fotograf|designer|designstudio|atelier|künstler|illustrator|musiker|\bband\b',subject,re.I):return 'portfolio'
    if re.search(r'produkt|\bshop\b|\bstore\b|marke|sneaker|kopfhörer|kosmetik|parfum|software|\bapp\b|\bsaas\b',subject,re.I):return 'product'
    return 'business'

def _presentation(task, title):
    """Choose from original, fixed decorative assets; model output is never CSS."""
    subject=task+' '+title
    if re.search(r'technik|software|\bapp\b|\bsaas\b|digital|computer|gaming|elektronik',subject,re.I):return ('#85b6ff','#dfe9fa','technology')
    if re.search(r'karate|sport|fitness|training|verein',subject,re.I):return ('#c3e553','#e5edca','sport')
    if re.search(r'kaffee|café|cafe|bäck|bakery|restaurant|küche|essen',subject,re.I):
        return ('#cc7955','#ebd8c9','coffee')
    if _purpose(task,title)=='portfolio':
        return ('#bc786d','#ecd9d4','creative')
    if _purpose(task,title)=='product':return ('#9b805d','#e4ded3','studio')
    return ('#d49b48','#e8dfc7','business')


def _illustration(kind):
    # Decorative vectors are original local artwork, never a claimed product photo.
    if kind=='technology':
        drawing='<rect x="42" y="68" width="316" height="242" rx="18" fill="#151e31"/><rect x="56" y="83" width="288" height="211" rx="10" fill="#263449"/><circle cx="74" cy="101" r="4" fill="var(--accent)"/><path d="M89 101h47" stroke="#b9cbe7" stroke-width="3"/><rect x="76" y="130" width="248" height="72" rx="9" fill="var(--accent)"/><path d="M94 151h96m-96 17h64" stroke="#17233a" stroke-width="5"/><rect x="76" y="218" width="112" height="55" rx="8" fill="#3b4d68"/><rect x="202" y="218" width="122" height="55" rx="8" fill="#3b4d68"/><path d="M164 313l-10 22h92l-10-22" fill="#151e31"/>'
    elif kind=='sport':
        drawing='<circle cx="205" cy="105" r="24" fill="#26311b"/><path d="M192 143l-30 76 63 27 43 68M185 215l-70 85m83-146l64 39 42-45m-118 13l-65 29-37-40" fill="none" stroke="#26311b" stroke-width="25" stroke-linecap="round" stroke-linejoin="round"/><path d="M68 100a145 145 0 0 1 244-13M63 278a145 145 0 0 0 250 30" fill="none" stroke="var(--accent)" stroke-width="12"/><circle cx="311" cy="86" r="9" fill="var(--accent)"/>'
    elif kind=='coffee':
        drawing='<ellipse cx="200" cy="294" rx="108" ry="22" fill="#252724" opacity=".09"/><ellipse cx="194" cy="270" rx="104" ry="25" fill="#fffcf7"/><path d="M249 168h29c35 0 38 56 3 62h-25" fill="none" stroke="#fffcf7" stroke-width="20"/><path d="M108 148h158v70c0 76-153 76-158 0z" fill="#fffcf7"/><ellipse cx="187" cy="149" rx="79" ry="22" fill="#d1b79d"/><ellipse cx="187" cy="149" rx="67" ry="15" fill="#5d4034"/><path d="M159 109c-22-24 22-29 2-55m38 55c-22-24 22-29 2-55" fill="none" stroke="#fffcf7" stroke-width="4" stroke-linecap="round"/><path d="M130 177v39c0 14 8 24 20 29" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'
    elif kind=='business':
        drawing='<ellipse cx="205" cy="313" rx="116" ry="20" fill="#252724" opacity=".08"/><path d="M104 163l92-53 104 59-91 54z" fill="#fffaf2"/><path d="M104 163v112l105 60V223z" fill="var(--accent)"/><path d="M209 223v112l91-54V169z" fill="#755f40"/><path d="M130 195l23 13v32l-23-13zm40 23l23 13v32l-23-13zm-40 37l23 13v32l-23-13z" fill="#fffaf2"/><path d="M231 227l42-25v49l-42 25z" fill="#ece4d5"/><path d="M198 79V53m-57 47l-17-18m144 28l20-20" stroke="#252724" stroke-width="2" stroke-linecap="round"/>'
    elif kind=='creative':
        drawing='<ellipse cx="207" cy="306" rx="114" ry="20" fill="#252724" opacity=".08"/><rect x="102" y="79" width="181" height="219" rx="9" fill="#fffaf2" transform="rotate(-11 200 190)"/><rect x="142" y="107" width="164" height="187" rx="9" fill="var(--accent)" transform="rotate(9 220 200)"/><circle cx="212" cy="175" r="39" fill="#f4e4d4"/><path d="M165 259l45-65 53 65z" fill="#252724"/><path d="M191 259l41-42 32 42z" fill="#fffaf2" opacity=".8"/><circle cx="111" cy="92" r="14" fill="var(--accent)"/><path d="M299 73v30m-15-15h30" stroke="#252724" stroke-width="2"/>'
    else:
        drawing='<ellipse cx="204" cy="299" rx="119" ry="22" fill="#252724" opacity=".09"/><path d="M97 153l104-61 108 62-108 64z" fill="#fff8e8"/><path d="M97 153v120l104 61V218z" fill="var(--accent)"/><path d="M201 218v116l108-63V154z" fill="#b4803a"/><path d="M113 177l72 42v87l-72-42z" fill="#ffffff21"/><path d="M152 121l105 62v69" fill="none" stroke="#252724" stroke-width="2"/><path d="M200 66v-20m-70 47l-15-15m171 15l15-15" fill="none" stroke="#252724" stroke-width="2" stroke-linecap="round"/><circle cx="302" cy="109" r="7" fill="#fffcf7"/>'
    return '<svg viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">'+drawing+'</svg>'


def build(reply,task,path,progress):
    spec,basic=specification(reply,task);path=Path(path);blocks=[]
    accent,soft,kind=_presentation(task,spec['title'])
    purpose=_purpose(task,spec['title'])
    dark=bool(re.search(r'\bdunk(?:el|l)\w*|\bschwarz\w*|dark|gaming|cyber',task,re.I))
    colors=[(r'blau\w*','#85b6ff','#dfe9fa'),(r'grün\w*|gruen\w*','#a7ce78','#e2edda'),(r'orange\w*|gold\w*|gelb\w*','#edbb61','#f3e5cc'),(r'lila\w*|violett\w*','#ba9ff5','#e8def8')]
    for pattern,a,b in colors:
        if re.search(r'\b'+pattern,task,re.I):accent,soft=a,b;break
    eyebrow,cta,overview={'business':('UNTERNEHMEN & IDEE','Angebot entdecken','Was dich erwartet'),'portfolio':('ARBEITEN & PERSPEKTIVEN','Arbeiten ansehen','Ausgewählte Einblicke'),'product':('PRODUKT & KONZEPT','Details entdecken','Die Idee im Detail')}[purpose]
    escape=html.escape
    navigation=''.join('<a href="#section-'+str(i)+'">'+escape(section['title'])+'</a>' for i,section in enumerate(spec['sections']))
    badge='BASISENTWURF' if basic else eyebrow
    summary='<ul class="hero-summary">'+''.join('<li>'+escape(section['title'])+'</li>' for section in spec['sections'][:3])+'</ul>'
    note='<p class="draft-note">Einfacher Grundentwurf aus dem KI-Text.</p>' if basic else ''
    start=('<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           '<meta name="color-scheme" content="light"><title>'+escape(spec['title'])+'</title><style>'+STYLE+'</style></head>'
           '<body class="purpose-'+purpose+(' theme-dark' if dark else '')+'" style="--accent:'+accent+';--soft:'+soft+'"><div class="page"><header class="site-header">'
           '<a class="brand" href="#top"><span class="brand-mark" aria-hidden="true"></span><span class="brand-name">'+escape(spec['title'])+'</span></a>'
           '<nav class="site-nav" aria-label="Seitenabschnitte">'+navigation+'</nav></header><main id="top">'
           '<section class="hero" aria-labelledby="site-title"><div class="hero-copy"><p class="eyebrow">'+badge+'</p>'
           '<h1 id="site-title">'+escape(spec['title'])+'</h1><p class="intro">'+escape(spec['intro'])+'</p>'+note+
           '<a class="hero-link" href="#inhalte">'+cta+' <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M4 15L15 4M5 4h10v10" fill="none" stroke-width="1.5"/></svg></a>'+summary+'</div>'
           '<div class="hero-art" aria-hidden="true">'+_illustration(kind)+'<span class="art-caption">Illustration</span></div></section>'
           '<div class="section-heading"><h2 id="inhalte">'+overview+'</h2><a href="#top">Nach oben ↑</a></div><div class="content-grid">')
    footer=('</div></main><footer class="site-footer"><span><strong>Mit Jarvis erstellt.</strong> Lokaler Website-Entwurf.</span>'
            '<span>Inhalte vor Veröffentlichung prüfen.<br>Formulare, Buchungen und Shops sind hier nicht angebunden.</span></footer></div></body></html>')
    def save():
        temporary=path.with_suffix('.tmp');temporary.write_text(start+''.join(blocks)+footer,encoding='utf-8');temporary.chmod(0o600);temporary.replace(path)
    progress('Website-Grundgerüst schreiben');save()
    for i,section in enumerate(spec['sections']):
        progress('Abschnitt '+str(i+1)+' von '+str(len(spec['sections']))+' schreiben: '+section['title'])
        blocks.append('<section class="content-card" id="section-'+str(i)+'"><span class="card-index" aria-hidden="true">'+str(i+1).zfill(2)+'</span><h3>'+escape(section['title'])+'</h3><p>'+escape(section['text'])+'</p></section>');save()
    progress('HTML-Datei gespeichert und geprüft')
    return ('Echte HTML-Datei erstellt: '+spec['title']+'. '+str(len(spec['sections']))+' Abschnitte. '+('Ein einfacher Grundentwurf aus dem KI-Text; kein frei programmierter Webauftritt. ' if basic else '')+'Vorschau und Download stehen bereit. Noch nicht veröffentlicht.')
