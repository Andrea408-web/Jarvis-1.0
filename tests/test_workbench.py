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


class SemanticAdequacyTests(unittest.TestCase):
 setUp=WorkbenchTests.setUp
 tearDown=WorkbenchTests.tearDown
 wait=WorkbenchTests.wait
 start=WorkbenchTests.start
 def box_fixture(self,name='Beliebiger Körper',material='plastic'):
  return {'title':name,'parts':[{'name':name,'shape':'box','size':[120,80,50],'position':[0,40,0],'material':material}],
          'steps':['Maße zuerst an einem Papiermodell prüfen.'],'features':['Ungeprüfter Formvorschlag.']}

 def test_rich_object_single_box_reports_model_error_without_requesting_user_details(self):
  self.model.return_value=json.dumps(self.box_fixture())
  result=self.start('Entwirf einen Fahrradständer als 3D-Modell')
  self.assertEqual(result['state'],'error',result);self.assertEqual(result['reason'],'inadequate_model');self.assertNotIn('questions',result)
  self.assertNotIn('parts',result);self.assertIn('nur aus einem Quader',result['diagnostics'][0])
  self.model.assert_called_once()  # No new semantic retry or stock replacement.
  self.assertIsNone(self.bench.owners['owner-a']['model'])

 def test_explicit_solid_block_is_a_legitimate_single_part(self):
  self.model.return_value=json.dumps(self.box_fixture('Massiver Quader'))
  result=self.start('Erstelle einen einfachen Quader als 3D-Modell')
  self.assertEqual(result['state'],'ready',result)
  self.assertEqual(len(result['parts']),1);self.assertEqual(result['parts'][0]['shape'],'box')

 def test_single_emitting_box_is_not_accepted_as_led_lamp_and_keeps_previous(self):
  first=self.start();self.assertEqual(first['state'],'ready',first)
  self.model.return_value=json.dumps(self.box_fixture('LED-Modul','light'))
  result=self.start('Bau mir eine LED-Tischlampe')
  self.assertEqual(result['state'],'error',result);self.assertEqual(result['reason'],'inadequate_model');self.assertNotIn('questions',result)
  self.assertTrue(result['previous_retained']);self.assertNotIn('parts',result)
  self.assertEqual(result['previous_model']['parts'],first['parts'])
  self.assertTrue(any('Lichtquelle' in row for row in result['diagnostics']))
  prompt=self.model.call_args.args[1][-1]['content']
  self.assertIn('material light',prompt);self.assertIn('Bestandteile getrennt',prompt)

 def test_valid_minimal_two_part_lamp_remains_available(self):
  lamp=self.box_fixture('Kompakte LED-Leuchte')
  lamp['parts']=[{'name':'Fertiges LED-Modul','shape':'cylinder','size':[60,4,60],'position':[0,24,0],'material':'light'},
                 {'name':'Lampensockel','shape':'cylinder','size':[75,20,75],'position':[0,10,0],'material':'plastic'}]
  self.model.return_value=json.dumps(lamp)
  result=self.start('Entwirf eine kleine LED-Tischlampe als 3D-Modell')
  self.assertEqual(result['state'],'ready',result);self.assertEqual(len(result['parts']),2)
  self.assertNotIn('Modellierungsanforderung',result['model']['brief'])

 def test_renaming_identical_overlapping_parts_is_not_an_assembly(self):
  lamp=self.box_fixture('Fertiges LED-Modul','light')
  lamp['parts'].append({**copy.deepcopy(lamp['parts'][0]),'name':'Lampensockel','material':'plastic'})
  self.model.return_value=json.dumps(lamp)
  result=self.start('Entwirf eine LED-Tischlampe als 3D-Modell')
  self.assertEqual(result['state'],'error',result);self.assertEqual(result['reason'],'inadequate_model');self.assertNotIn('questions',result)
  self.assertTrue(any('übereinander' in question for question in result['diagnostics']))

 def test_material_plate_does_not_turn_rich_object_request_into_primitive(self):
  self.model.return_value=json.dumps(self.box_fixture('Platte'))
  result=self.start('Entwirf einen Fahrradständer aus einer einfachen Platte als 3D-Modell')
  self.assertEqual(result['state'],'error',result);self.assertEqual(result['reason'],'inadequate_model');self.assertNotIn('questions',result)

 def test_explicit_topic_free_simple_test_model_is_allowed(self):
  self.model.return_value=json.dumps(self.box_fixture('Testkörper'))
  result=self.start('Erstelle nur ein einfaches Testmodell')
  self.assertEqual(result['state'],'ready',result)

class BuildClarificationTests(unittest.TestCase):
 setUp=WorkbenchTests.setUp
 tearDown=WorkbenchTests.tearDown
 wait=WorkbenchTests.wait
 start=WorkbenchTests.start

 def lamp(self):
  return {'title':'Kleine LED-Tischlampe','parts':[
   {'name':'Holzsockel','shape':'cylinder','size':[80,15,80],'position':[0,7.5,0],'material':'wood'},
   {'name':'LED-Modul','shape':'cylinder','size':[60,4,60],'position':[0,100,0],'material':'light'}],
   'steps':['Zuerst ein unbetriebenes Pappmodell mit den vorhandenen Komponenten vergleichen.'],'features':['Lichtquelle und Sockel sind getrennt dargestellt.']}

 def test_bare_lamp_asks_before_generation_and_keeps_spoken_details(self):
  self.model.return_value=json.dumps(self.lamp())
  first=self.start('Ich will eine Mini-Tischlampe bauen')
  self.assertEqual(first['state'],'needs_details');self.assertEqual(first['stage'],'clarifying')
  self.assertIn('LEDs',first['message']);self.model.assert_not_called()
  self.assertTrue(self.bench.handles('20 cm hoch, aus Holz und mit LEDs','owner-a'))
  done=self.start('20 cm hoch, aus Holz und mit LEDs')
  self.assertEqual(done['state'],'ready',done);self.model.assert_called_once()
  prompt=self.model.call_args.args[1][-1]['content']
  self.assertIn('Mini-Tischlampe bauen',prompt);self.assertIn('20 cm hoch',prompt)
  self.assertTrue(done['guide']['steps']);self.assertEqual(len(done['parts']),2)

 def test_subject_free_3d_request_does_not_invent_from_hobbies(self):
  first=self.start('Ich will ein 3D-Modell')
  self.assertEqual(first['state'],'needs_details');self.assertIn('Gegenstand',first['message'])
  self.model.assert_not_called()
  for unrelated in ['Ich mag Essen, Schlafen und Karate','Ich heiße Maxine','Mach mir eine Website','Erzähl einen Witz','Andere Frage: Wie geht es dir?']:
   self.assertFalse(self.bench.handles(unrelated,'owner-a'),unrelated)
  second=self.start('Eine Tischlampe')
  self.assertEqual(second['state'],'needs_details');self.assertIn('LEDs',second['message']);self.model.assert_not_called()
  self.model.return_value=json.dumps(self.lamp())
  done=self.start('Mit LEDs, aus Holz, etwa 20 cm hoch')
  self.assertEqual(done['state'],'ready',done)
  prompt=self.model.call_args.args[1][-1]['content']
  self.assertIn('Tischlampe',prompt);self.assertNotIn('Karate',prompt)

 def test_instruction_phrasings_are_build_intent_but_unrelated_howtos_are_not(self):
  for text in ['Gib mir eine Anleitung, ich will eine Mini-Tischlampe bauen','Gib mir eine Anleitung für eine Mini-Tischlampe','Anleitung für eine Tischlampe bitte','Wie kann ich eine Tischlampe bauen?','Ich möchte einen drehbaren Kabelhalter bauen']:
   self.assertTrue(requested(text),text)
  for text in ['Gib mir eine Anleitung zum Schachspielen','Wie kann ich besser schlafen?','Gib mir Tipps für Karate','Ich mag Essen und Schlafen']:
   self.assertFalse(requested(text),text)

 def test_local_questions_are_scoped_idempotent_cancellable_and_clearable(self):
  body={'text':'Ich will eine Tischlampe bauen','id':'c'*32}
  first=self.bench.submit(body,'owner-a')
  self.assertEqual(self.bench.submit(body,'owner-a'),first)
  self.assertEqual(self.bench.current('owner-a'),first)
  with self.assertRaises(ValueError):self.bench.status(first['id'],'owner-b')
  with self.assertRaises(ValueError):self.bench.cancel(first['id'],'owner-b')
  self.assertEqual(self.bench.cancel(first['id'],'owner-a')['state'],'cancelled')
  self.bench.clear();self.assertIsNone(self.bench.current('owner-a'));self.model.assert_not_called()

 def test_directive_detail_answer_does_not_replace_original_goal(self):
  first=self.start('Ich will eine Mini-Tischlampe bauen');self.assertEqual(first['state'],'needs_details')
  self.model.return_value=json.dumps(self.lamp())
  done=self.start('Mach die Tischlampe aus Holz mit LEDs und 20 cm hoch')
  self.assertEqual(done['state'],'ready',done)
  prompt=self.model.call_args.args[1][-1]['content']
  self.assertIn('Mini-Tischlampe bauen',prompt);self.assertIn('Zusätzliche Angaben',prompt)


class ClarificationProgressTests(unittest.TestCase):
 setUp=WorkbenchTests.setUp
 tearDown=WorkbenchTests.tearDown
 wait=WorkbenchTests.wait
 start=WorkbenchTests.start

 def holder(self):
  return {'title':'Kabelhalter','parts':[{'name':'Kabelhalter','shape':'cylinder','size':[30,12,30],'position':[0,6,0],'material':'plastic'}],
          'steps':['Die Maße mit dem tatsächlichen Kabel und der Befestigung abgleichen.'],'features':['Ein Konzept für die besprochene Befestigung.']}

 def test_short_model_question_answer_retains_lamp_goal_and_actual_question(self):
  question='Soll es eine Tischlampe oder eine Wandlampe werden?'
  self.model.return_value=json.dumps({'questions':[question]})
  first=self.start('Entwirf eine kleine Leuchte aus Holz als 3D-Modell')
  self.assertEqual(first['state'],'needs_details');self.assertEqual(first['message'],question)
  self.model.return_value=json.dumps(BuildClarificationTests.lamp(self))
  done=self.start('Tischlampe')
  self.assertEqual(done['state'],'ready',done)
  prompt=self.model.call_args.args[1][-1]['content']
  self.assertIn('Leuchte aus Holz',prompt);self.assertIn('Frage: '+question,prompt);self.assertIn('Antwort: Tischlampe',prompt)

 def test_unknown_object_short_answer_is_not_replaced_by_lamp_rules(self):
  question='Wird der Kabelhalter an der Wand oder am Tisch befestigt?'
  self.model.return_value=json.dumps({'questions':[question]})
  self.assertEqual(self.start('Entwirf einen Kabelhalter als 3D-Modell')['state'],'needs_details')
  self.model.return_value=json.dumps(self.holder())
  done=self.start('Am Tisch')
  self.assertEqual(done['state'],'ready',done)
  prompt=self.model.call_args.args[1][-1]['content'];self.assertIn('Kabelhalter',prompt);self.assertIn('Antwort: Am Tisch',prompt)
  self.assertNotIn('Tischlampe',prompt)

 def test_repeated_model_question_is_model_failure_not_a_new_user_question(self):
  question='Wird der Kabelhalter an der Wand oder am Tisch befestigt?'
  self.model.return_value=json.dumps({'questions':[question]})
  self.assertEqual(self.start('Entwirf einen Kabelhalter als 3D-Modell')['state'],'needs_details')
  done=self.start('Am Tisch')
  self.assertEqual(done['state'],'error',done);self.assertEqual(done['reason'],'repeated_question');self.assertNotIn('questions',done)
  self.assertEqual(self.model.call_count,2)

 def test_answered_question_is_filtered_when_a_new_question_is_needed(self):
  question='Wird der Kabelhalter an der Wand oder am Tisch befestigt?'
  self.model.return_value=json.dumps({'questions':[question]})
  self.start('Entwirf einen Kabelhalter als 3D-Modell')
  self.model.return_value=json.dumps({'questions':[question,'Welchen Durchmesser hat dein Kabel?']})
  done=self.start('Am Tisch')
  self.assertEqual(done['state'],'needs_details',done);self.assertEqual(done['questions'],['Welchen Durchmesser hat dein Kabel?'])

 def test_local_question_is_not_repeated_after_a_short_answer(self):
  first=self.start('Ich will eine Tischlampe bauen');self.assertEqual(first['state'],'needs_details')
  self.model.return_value=json.dumps(BuildClarificationTests.lamp(self))
  done=self.start('Tischlampe')
  self.assertEqual(done['state'],'ready',done)
  prompt=self.model.call_args.args[1][-1]['content'];self.assertIn('Beantwortete Rückfragen',prompt);self.assertIn('Antwort: Tischlampe',prompt)
