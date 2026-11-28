import tempfile,unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from backend.server import Application
from backend.company import requested,lookup

class CompanyTests(unittest.TestCase):
 def test_request_and_fresh_official_sources(self):
  self.assertEqual(requested('Zeig mir von dem Unternehmen Apple so ein bisschen irgendwas.'),'Apple')
  self.assertIsNone(requested('Erstelle eine Website für Apple'))
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder)
   try:
    result=lookup(app,'Apple',lambda url:('<title>Apple Deutschland</title><p>Apple zeigt hier die eigenen Produkte und beschreibt deren Merkmale auf der offiziellen Unternehmenswebsite.</p>',url),lambda:datetime(2026,11,28,16,0,tzinfo=ZoneInfo('Europe/Berlin')))
    self.assertEqual(result['company']['status'],'retrieved');self.assertEqual(result['company']['sources'][0]['url'],'https://www.apple.com/de/')
    self.assertIn('eigenen Produkte',result['reply']);self.assertNotIn('Marktkapitalisierung',result['reply'])
    self.assertTrue(result['company']['retrieved_at'].endswith('+01:00'))
   finally:app.office.stop();app.workshop.stop()
 def test_failed_lookup_has_no_invented_facts(self):
  with tempfile.TemporaryDirectory() as folder:
   app=Application(folder)
   try:
    def fail(url):raise OSError('controlled offline')
    result=lookup(app,'Apple',fail)
    self.assertEqual(result['company']['status'],'unavailable');self.assertEqual(result['company']['sources'][0]['kind'],'link_only');self.assertIn('keine erfundenen',result['reply'])
   finally:app.office.stop();app.workshop.stop()
