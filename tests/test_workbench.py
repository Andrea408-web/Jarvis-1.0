"""Conversation bridge reuses actual validated jobs; model responses are fixtures."""
import copy
import json
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock

from backend.server import Application
from backend.workbench import Workbench, requested, cancel_requested

VR={
 'title':'VR-Formmodell mit getrennten Optikmodulen',
 'parts':[
  {'name':'Brillenfassung als Kontur','shape':'extrude','size':[150,55,12],'position':[0,30,0],'material':'plastic','outline':[[-.5,-.3],[-.35,-.5],[.35,-.5],[.5,-.3],[.45,.4],[0,.5],[-.45,.4]]},
  {'name':'Linke Linse Platzhalter','shape':'cylinder','size':[40,3,40],'position':[-32,30,12],'rotation':[90,0,0],'material':'diffuser'},
  {'name':'Rechte Linse Platzhalter','shape':'cylinder','size':[40,3,40],'position':[32,30,12],'rotation':[90,0,0],'material':'diffuser'},
  {'name':'Displaymodul Platzhalter','shape':'box','size':[125,48,5],'position':[0,30,-24],'material':'plastic'}
 ],
 'steps':['Papiermuster der Fassung nach den dargestellten Maßen anlegen.','Display- und Optikplatzhalter unbetrieben aufstellen und Freiräume vergleichen.'],
 'features':['Getrennte Module zeigen den Platzbedarf, nicht die Bildfunktion.'],
 'explanation':'Die eigene Kontur hält Platzhalter für Anzeige und Optik; die Optik ist nicht ausgelegt.'
}

class WorkbenchTests(unittest.TestCase):
 def setUp(self):
  self.folder=tempfile.TemporaryDirectory();self.app=Application(self.folder.name)
  self.app.store.update_settings({'ai_provider':'llamacpp'})
  self.model=Mock(return_value=json.dumps(VR));self.app.code_room._generate=self.model
  self.bench=Workbench(self.app)
 def tearDown(self):
  self.bench.clear();self.app.workshop.stop();self.app.office.stop();self.folder.cleanup()
 def wait(self,job):
  end=time.monotonic()+4
  while time.monotonic()<end:
   data=self.bench.status(job['id'],'owner-a')
   if data['state']!='running':return data
   time.sleep(.01)
  self.fail('Controlled workshop did not complete')
 def start(self,text='Mach mir eine 3D-Anleitung, wie ich eine VR-Brille mit dünnen Gläsern bauen kann'):
  return self.wait(self.bench.submit({'text':text},'owner-a'))

 def test_real_free_design_job_and_inline_guide_do_not_claim_functional_optics(self):
  result=self.start();self.assertEqual(result['state'],'ready',result)
  self.model.assert_called_once();self.assertEqual(result['parts'][0]['shape'],'extrude')
  self.assertEqual(result['guide']['feasibility']['status'],'concept_only')
  self.assertIn('Normale dünne Brillengläser',result['guide']['feasibility']['summary'])
  self.assertGreaterEqual(len(result['guide']['steps']),5)
  self.assertEqual(len(result['guide']['materials']),4)
  self.assertTrue(all(not step['verified'] for step in result['guide']['steps']))
  self.assertEqual(self.bench.current('owner-a')['id'],result['id'])

 def test_general_ideas_are_not_a_vr_template_and_revisions_reuse_real_parts(self):
  fixture=copy.deepcopy(VR);fixture.update(title='Eigene Werkzeugablage',parts=[{'name':'Geschwungene Ablage','shape':'extrude','size':[220,12,90],'position':[0,6,0],'material':'wood','outline':[[-.5,-.5],[.2,-.5],[.5,0],[.2,.5],[-.5,.5]]}])
  self.model.return_value=json.dumps(fixture)
  first=self.start('Entwirf eine Werkzeugablage als 3D-Modell');self.assertEqual(first['state'],'ready',first)
  self.assertNotIn('VR',first['title']);self.assertTrue(self.bench.handles('kleiner','owner-a'))
  edited=self.start('kleiner');self.assertEqual(edited['state'],'ready',edited)
  self.model.assert_called_once();self.assertAlmostEqual(edited['parts'][0]['size'][0],187)
  self.assertEqual(edited['parts'][0]['shape'],'extrude')
  self.assertFalse(self.bench.handles('Was ist ein Widerstand?','owner-a'))
  self.assertFalse(requested('kleiner'))

 def test_failed_geometry_retains_previous_without_substituting_a_box(self):
  first=self.start();self.assertEqual(first['state'],'ready',first)
  self.model.return_value='Anfrage erfüllt'
  failed=self.start('Entwirf eine neue VR-Brille als 3D-Modell')
  self.assertEqual(failed['state'],'error',failed);self.assertTrue(failed['previous_retained'])
  self.assertNotIn('parts',failed);self.assertEqual(failed['previous_model']['parts'],first['parts'])

 def test_wrong_subject_is_not_published_as_vr(self):
  wrong=copy.deepcopy(VR);wrong['parts']=[{'name':'Beliebiger Sockel','shape':'cylinder','size':[80,8,80],'position':[0,4,0],'material':'wood'}]
  self.model.return_value=json.dumps(wrong)
  failed=self.start();self.assertEqual(failed['state'],'error',failed)
  self.assertIn('Optik- und Display',failed['message']);self.assertNotIn('parts',failed)

 def test_owner_isolation_and_idempotency(self):
  body={'text':'Entwirf eine 3D-Brille','id':'b'*32}
  first=self.bench.submit(body,'owner-a');done=self.wait(first)
  self.assertEqual(done['state'],'ready',done)
  repeated=self.bench.submit(body,'owner-a');self.assertEqual(repeated['id'],first['id']);self.model.assert_called_once()
  for operation in [lambda:self.bench.status(first['id'],'owner-b'),lambda:self.bench.cancel(first['id'],'owner-b'),lambda:self.bench.submit(body,'owner-b')]:
   with self.assertRaises(ValueError):operation()
  self.assertIsNone(self.bench.current('owner-b'))

 def test_questions_accept_details_without_throwing_away_original_idea(self):
  self.model.return_value=json.dumps({'questions':['Welches Display ist vorhanden?']})
  first=self.start();self.assertEqual(first['state'],'needs_details',first)
  self.assertTrue(self.bench.handles('Ein passendes fertiges Optik-Display-Modul','owner-a'))
  self.model.return_value=json.dumps(VR)
  second=self.start('Ein passendes fertiges Optik-Display-Modul')
  self.assertEqual(second['state'],'ready',second)
  self.assertIn('dünnen Gläsern',self.model.call_args.args[1][-1]['content']);self.assertIn('Zusätzliche Angaben',self.model.call_args.args[1][-1]['content'])

 def test_explicit_stop_and_clear_cancel_only_bridge_jobs(self):
  gate=threading.Event()
  self.model.side_effect=lambda *a,**k:(gate.wait(2),json.dumps(VR))[1]
  try:
   first=self.bench.submit({'text':'Entwirf ein 3D-Modell einer VR-Brille'},'owner-a')
   self.assertTrue(self.bench.handles('3D Auftrag abbrechen','owner-a'))
   stopped=self.bench.submit({'text':'3D Auftrag abbrechen'},'owner-a')
   self.assertEqual(stopped['id'],first['id']);self.assertEqual(stopped['state'],'cancelled')
   self.bench.clear();self.assertIsNone(self.bench.current('owner-a'))
   with self.assertRaises(ValueError):self.bench.status(first['id'],'owner-a')
  finally:gate.set()

 def test_routing_excludes_unrelated_software_questions_and_negative_requests(self):
  for text in ['Mach mir eine 3D-Anleitung für eine Lampe','Entwirf einen Gehäuse-Prototyp','Baue mir eine Halterung','Mach mir eine 3D-Anleitung für eine VR-Brille, die wie in Blender aussieht']:
   self.assertTrue(requested(text),text)
  for text in ['Öffne Blender und baue ein Modell','Erstelle ein Roblox-Spiel','Baue eine Website','Wie funktioniert eine VR-Brille?','Erstelle keinen 3D-Entwurf','Hallo']:
   self.assertFalse(requested(text),text)
  self.assertTrue(cancel_requested('Entwurf stoppen'));self.assertTrue(cancel_requested('3D Auftrag abbrechen'))
  self.assertFalse(cancel_requested('Der Entwurf gefällt mir nicht'))

 def test_expired_job_does_not_break_normal_chat_or_next_design(self):
  first=self.start();self.assertEqual(first['state'],'ready',first)
  with self.app.workshop.lock:self.app.workshop.jobs[first['id']]['updated']-=901
  self.assertIsNone(self.bench.current('owner-a'))
  self.assertFalse(self.bench.handles('Wie geht es dir?','owner-a'))
  next_job=self.start('Entwirf ein neues 3D-Modell einer VR-Brille')
  self.assertEqual(next_job['state'],'ready',next_job)

 def test_new_explicit_object_does_not_inherit_old_geometry(self):
  first=self.start();self.assertEqual(first['state'],'ready',first)
  self.model.reset_mock()
  second=self.start('Entwirf eine Werkzeugablage als 3D-Modell')
  self.assertEqual(second['state'],'ready',second)
  prompt=self.model.call_args.args[1][0]['content']
  self.assertNotIn('Aktuelle Bauteile',prompt)


class NaturalBuildIntentTests(unittest.TestCase):
 def test_normal_build_requests_do_not_require_special_3d_phrase(self):
  for text in ['Bau mir eine LED-Tischlampe','Mach mir mal eine Tischlampe mit LEDs','Lass uns eine Lampe bauen','Können wir eine LED-Lampe bauen?','Kannst du mir bitte eine LED-Tischlampe bauen?']:
   self.assertTrue(requested(text),text)
  for text in ['Was ist eine LED?','Ich möchte eine Lampe kaufen','Mach Musik an','Baue eine Website über Lampen']:
   self.assertFalse(requested(text),text)
