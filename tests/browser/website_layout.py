"""Render actual static site artifacts; controlled text, no real model-quality claim."""
import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from backend.website import build
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
spec={'title':'Ideen werden Werkzeuge.','intro':'Nordlicht entwickelt übersichtliche Software für die täglichen Abläufe kleiner Teams.','sections':[{'title':'Alles an einem Ort','text':'Aufträge und nächste Schritte bleiben in einer klaren Übersicht. So erkennt dein Team, was als Nächstes ansteht.'},{'title':'Für deinen Ablauf','text':'Beschreibe die Arbeitsschritte, die du vereinfachen möchtest. Daraus entsteht ein passender erster Entwurf.'},{'title':'Gemeinsam ausprobieren','text':'Teste die Idee an einer echten Aufgabe und sammle Rückmeldungen. Kontaktdaten ergänzt du vor Veröffentlichung.'}]}
with tempfile.TemporaryDirectory() as folder,sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 path=Path(folder)/'index.html'
 for task,label in [('Eine dunkle blaue Website für meine Software','software'),('Eine helle Website für mein Café','cafe')]:
  build(json.dumps(spec),task,path,lambda _:None)
  for width in [1440,390]:
   page.set_viewport_size({'width':width,'height':960});page.goto('about:blank');page.set_content(path.read_text());assert page.locator('h1').inner_text()==spec['title'];assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   page.locator('.hero-link').click();assert page.evaluate('location.hash')=='#inhalte'
   page.locator('.site-nav a').first.click();assert page.evaluate('location.hash')=='#section-0'
   if label=='software':assert page.locator('body').evaluate('e=>e.classList.contains("theme-dark")');page.screenshot(path=str(ROOT/'artifacts'/('jarvis-website-neu-'+str(width)+'.png')),full_page=True)
 assert not errors,errors;browser.close()
print('PASS: generated themed HTML, working navigation, desktop/mobile without horizontal overflow; controlled text, no actual model quality claim.')
