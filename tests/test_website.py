import json,tempfile,time,unittest
from pathlib import Path
from backend.server import Application
from backend.website import build,requested

class WebsiteTests(unittest.TestCase):
 def test_real_html_file_escapes_model_text_and_reports_real_stages(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html';stages=[]
   reply=json.dumps({'title':'Mein <script>Projekt</script>','intro':'Hallo!','sections':[{'title':'Idee','text':'<img src=x onerror=alert(1)>'},{'title':'Kontakt','text':'Deine Kontaktdaten ergänzen.'}]})
   result=build(reply,'Website',path,stages.append);data=path.read_text();self.assertIn('Echte HTML-Datei',result);self.assertIn('&lt;script&gt;',data);self.assertNotIn('<script>',data);self.assertEqual(len(stages),4);self.assertIn('section-1',data)
 def test_plain_request_creates_real_job_and_file_without_model_success_claim(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'})
   app.code_room._generate=lambda *a,**k:json.dumps({'title':'Mein Radladen','intro':'Willkommen','sections':[{'title':'Service','text':'Reparaturen nach Absprache.'}]})
   try:
    app.chat('Erstelle eine Notiz')
    result=app.chat('Erstelle mir eine Website für meinen Radladen');self.assertEqual(result['artifact'],'website')
    deadline=time.monotonic()+4
    while time.monotonic()<deadline:
     job=app.office.snapshot()['jobs'][0]
     if job['status'] not in {'running','queued'}:break
     time.sleep(.01)
    self.assertEqual(job['status'],'completed');self.assertEqual(job['artifact'],'website');self.assertIn(b'Mein Radladen',app.office.site(result['job_id']))
   finally:app.office.stop()
 def test_invalid_spec_fails_and_plain_prose_is_labelled_basic_draft(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html'
   with self.assertRaises(ValueError):build('{"title":"Invalid"}','Website',path,lambda _:None)
   self.assertFalse(path.exists());result=build('Ein Textentwurf.','Meine Website',path,lambda _:None);self.assertIn('Grundentwurf',result);self.assertTrue(path.is_file())
 def test_no_accidental_dispatch_of_explanations_or_open_requests(self):
  self.assertTrue(requested('Kannst du eine Website erstellen?'))
  self.assertTrue(requested('Erstelle eine Website für meine Band'))
  self.assertFalse(requested('Öffne eine Website'));self.assertFalse(requested('Wie erstelle ich eine Website?'))

 def test_polished_static_layout_has_working_local_navigation_and_no_external_dependencies(self):
  from html.parser import HTMLParser
  class Structure(HTMLParser):
   def __init__(self):super().__init__();self.ids=set();self.links=[];self.tags=[]
   def handle_starttag(self,tag,attrs):
    attrs=dict(attrs);self.tags.append(tag)
    if 'id' in attrs:self.ids.add(attrs['id'])
    if tag=='a':self.links.append(attrs.get('href',''))
  spec={'title':'Kaffeepause','intro':'Frischer Kaffee und eine ruhige Pause.','sections':[{'title':'Die Idee','text':'Ein kleines Café mit saisonaler Auswahl.'},{'title':'Das Angebot','text':'Kaffee und hausgemachtes Gebäck.'},{'title':'Dein Besuch','text':'Öffnungszeiten und Adresse bitte vor Veröffentlichung ergänzen.'}]}
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html';build(json.dumps(spec),'Website für mein Café',path,lambda _:None)
   data=path.read_text();parsed=Structure();parsed.feed(data)
   for tag in ['header','nav','main','footer','h1','h2','h3','svg']:self.assertIn(tag,parsed.tags)
   self.assertTrue(all(link.startswith('#') and link[1:] in parsed.ids for link in parsed.links))
   self.assertIn('content-grid',data);self.assertIn('hero-art',data);self.assertIn('@media(max-width:640px)',data)
   self.assertNotIn('script',parsed.tags);self.assertNotIn('iframe',parsed.tags);self.assertNotIn('form',parsed.tags);self.assertNotIn('img',parsed.tags)
   self.assertNotIn('https://',data);self.assertNotIn('@import',data)
   for section in spec['sections']:self.assertIn(section['text'],data)
   self.assertIn('nicht angebunden',data)

 def test_xss_attributes_and_fallback_are_visible_text_not_executable_markup(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html'
   attack='</title><script>alert(1)</script><img src=x onerror="alert(2)">'
   data=json.dumps({'title':attack,'intro':'<svg onload=alert(3)>','sections':[{'title':'<a href="javascript:alert(4)">','text':'<iframe src="https://evil.example">'}]})
   build(data,'Test-Website',path,lambda _:None)
   output=path.read_text();self.assertNotIn('<script>',output);self.assertNotIn('<img ',output);self.assertNotIn('<iframe ',output);self.assertIn('&lt;script&gt;',output);self.assertIn('&quot;javascript:',output)
   build(attack,'Test-Website',path,lambda _:None)
   output=path.read_text();self.assertIn('BASISENTWURF',output);self.assertIn('Einfacher Grundentwurf',output);self.assertIn('&lt;script&gt;',output)

 def test_incremental_artifact_has_completed_sections_and_no_temporary_file_left(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html';snapshots=[]
   spec={'title':'Meine Idee','intro':'Ein brauchbarer Entwurf.','sections':[{'title':'Start','text':'Erster Inhalt.'},{'title':'Danach','text':'Zweiter Inhalt.'}]}
   def progress(stage):snapshots.append((stage,path.read_text() if path.exists() else ''))
   build(json.dumps(spec),'Test-Website',path,progress)
   self.assertNotIn('Erster Inhalt.',snapshots[1][1]);self.assertIn('Erster Inhalt.',snapshots[2][1]);self.assertNotIn('Zweiter Inhalt.',snapshots[2][1]);self.assertIn('Zweiter Inhalt.',snapshots[-1][1])
   self.assertTrue(all(html.endswith('</html>') for _,html in snapshots if html))
   self.assertFalse(path.with_suffix('.tmp').exists());self.assertEqual(path.stat().st_mode&0o777,0o600)

 def test_exact_spoken_test_website_request_routes_to_real_artifact(self):
  self.assertTrue(requested('mach mal eine Test-Website'))
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'})
   app.code_room._generate=lambda *a,**k:json.dumps({'title':'Testprojekt','intro':'Eine konkrete Testseite.','sections':[{'title':'Los geht es','text':'Dieser Inhalt stammt aus der kontrollierten Modellantwort.'}]})
   try:
    result=app.chat('mach mal eine Test-Website');self.assertEqual(result['artifact'],'website')
    deadline=time.monotonic()+4
    while time.monotonic()<deadline:
     job=app.office.snapshot()['jobs'][0]
     if job['status'] not in {'running','queued'}:break
     time.sleep(.01)
    self.assertEqual(job['status'],'completed');page=app.office.site(result['job_id']).decode();self.assertIn('Testprojekt',page);self.assertIn('hero-art',page);self.assertIn('kontrollierten Modellantwort',page)
   finally:app.office.stop()

 def test_website_purpose_changes_layout_and_local_action_without_changing_model_text(self):
  spec={'title':'Nordlicht','intro':'Ein klarer Entwurf für eine konkrete Idee.','sections':[{'title':'Idee','text':'Dieser erste Inhalt kommt aus der Modellantwort.'},{'title':'Arbeitsweise','text':'Dieser zweite Inhalt bleibt unverändert.'},{'title':'Details','text':'Dieser dritte Inhalt bleibt unverändert.'}]}
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html';outputs=[]
   for task,purpose,cta in [('Website für meinen Handwerksbetrieb','business','Angebot entdecken'),('Ein Portfolio für meine Fotografie','portfolio','Arbeiten ansehen'),('Eine Produkt-Website für meine Marke','product','Details entdecken')]:
    with self.subTest(purpose=purpose):
     build(json.dumps(spec),task,path,lambda _:None);data=path.read_text();outputs.append(data)
     self.assertIn('class="purpose-'+purpose+'"',data);self.assertIn('href="#inhalte">'+cta,data)
     for section in spec['sections']:self.assertIn(section['text'],data)
     self.assertNotIn('M249 168h29',data)  # Coffee illustration is reserved for a matching topic.
     self.assertNotIn('<script',data);self.assertNotIn('onclick=',data)
   self.assertEqual(len(set(outputs)),3)


class WebsiteThemesTests(unittest.TestCase):
 def test_requested_dark_blue_software_theme_and_sports_are_distinct(self):
  spec=json.dumps({'title':'Nordlicht','intro':'Software nach Maß.','sections':[{'title':'Das Produkt','text':'Ein lokaler Entwurf.'}]})
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'index.html';build(spec,'Erstelle eine dunkle blaue Website für meine Software',path,lambda _:None);page=path.read_text()
   self.assertIn('<body class="purpose-product theme-dark"',page);self.assertIn('--accent:#85b6ff',page);self.assertIn('width="316" height="242"',page)
   build(spec,'Erstelle eine Website für meinen Karateverein',path,lambda _:None);sports=path.read_text()
   self.assertIn('--accent:#c3e553',sports);self.assertIn('stroke-linejoin="round"',sports)
   self.assertNotEqual(page,sports)

class StructuredWebsiteJobsTests(unittest.TestCase):
 def wait(self,app):
  deadline=time.monotonic()+4
  while time.monotonic()<deadline:
   job=app.office.snapshot()['jobs'][0]
   if job['status'] not in {'running','queued'}:return job
   time.sleep(.01)
  self.fail('Controlled website job did not finish')

 def test_actual_runtime_contract_uses_schema_and_keeps_personal_profile_out(self):
  from unittest.mock import Mock
  from backend.personal_profile import EMPTY
  spec={'title':'Meine Werkstatt','intro':'Ein lokaler Entwurf.','sections':[{'title':'Angebot','text':'Arbeit nach deinen Vorgaben.'},{'title':'Vorgehen','text':'Gemeinsam einen Entwurf prüfen.'},{'title':'Nächster Schritt','text':'Ein Beispielprojekt besprechen.'}]}
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'})
   app.personal_profile.save({**EMPTY,'interests':'Karate und Schlafen'},app.personal_profile.read()['expected'])
   app.llamacpp.endpoint_transport=Mock(return_value={'choices':[{'finish_reason':'stop','message':{'content':json.dumps(spec)}}]})
   app.llamacpp.chat=Mock(side_effect=AssertionError('Website must not use free chat'))
   try:
    result=app.chat('Ich hätte gerne eine Website für meine Werkstatt');job=self.wait(app)
    self.assertEqual(job['status'],'completed',job);self.assertEqual(job['artifact'],'website')
    payload=app.llamacpp.endpoint_transport.call_args.args[1]
    self.assertEqual(payload['response_format']['type'],'json_schema');self.assertEqual(payload['max_tokens'],1400)
    self.assertNotIn('Karate',json.dumps(payload['messages']));self.assertIn('Werkstatt',payload['messages'][-1]['content'])
    output=app.office.site(result['job_id']).decode();self.assertIn('Meine Werkstatt',output);self.assertNotIn('BASISENTWURF',output)
    app.llamacpp.chat.assert_not_called()
   finally:app.office.stop()

 def test_truncated_runtime_reply_fails_without_publishing_partial_json_as_website(self):
  from unittest.mock import Mock
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder);app.store.update_settings({'ai_provider':'llamacpp'})
   app.llamacpp.endpoint_transport=Mock(return_value={'choices':[{'finish_reason':'length','message':{'content':'{"title":"Unfertig"'}}]})
   try:
    result=app.chat('Erstelle eine Website für meine Werkstatt');job=self.wait(app)
    self.assertEqual(job['status'],'failed',job);self.assertIn('nicht vollständig',job['result']);self.assertEqual(job['artifact'],'')
    self.assertFalse((app.office.asset_dir/(result['job_id']+'.html')).exists())
    with self.assertRaises(ValueError):app.office.site(result['job_id'])
   finally:app.office.stop()

 def test_natural_website_wish_routes_but_explanations_and_negations_do_not(self):
  for task in ['Ich möchte eine Website für meinen Verein','Ich will eine Homepage mit meinen Projekten','Ich brauche eine eigene Webseite']:
   self.assertTrue(requested(task),task)
  for task in ['Ich will eine Website verstehen','Wie baue ich eine Website?','Ich möchte keine Website bauen']:
   self.assertFalse(requested(task),task)

 def test_malformed_json_is_an_error_rather_than_a_prose_fallback(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'site.html'
   with self.assertRaisesRegex(ValueError,'unvollständige Website-Struktur'):build('{"title":"Nur halb','Website',path,lambda _:None)
   self.assertFalse(path.exists())
