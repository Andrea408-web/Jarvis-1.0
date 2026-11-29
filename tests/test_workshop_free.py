import copy,json,tempfile,unittest
from unittest.mock import Mock
from backend.workshop import DEFAULT,design
from backend.workshop_free import assembly,bounds
from backend.server import Application
RAW={'title':'Runder Beistelltisch','parts':[{'name':'Runde Tischplatte','shape':'cylinder','size':[280,12,280],'position':[0,180,0],'material':'wood'},{'name':'Rundfuß','shape':'cylinder','size':[60,170,60],'position':[0,85,0],'material':'metal'},{'name':'Sockel','shape':'cylinder','size':[180,10,180],'position':[0,5,0],'material':'wood'}],'steps':['Zuschnitte und Verbindungen mit dem Fachhandel klären.','Zuerst trocken aufstellen und die Stabilität prüfen.'],'features':['Runde Ablagefläche als ungeprüfter Vorentwurf']}
class FreeWorkshopTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.app=Application(self.tmp.name);self.addCleanup(self.app.office.stop);self.app.store.update_settings({'ai_provider':'llamacpp'});self.model=Mock(return_value=json.dumps(RAW));self.app.code_room._generate=self.model
 def test_unknown_goal_calls_real_local_generation_path_and_returns_round_parts(self):
  data=design({'spec':DEFAULT,'request':'Baue mir einen Beistelltisch aus schwarzem Holz'},self.app);self.model.assert_called_once();self.assertEqual(data['spec']['template'],'custom');self.assertEqual(data['spec']['finish'],'black');self.assertTrue(all(p['shape']=='cylinder'for p in data['parts']));self.assertIn('schwarz',' '.join(data['steps']));self.assertTrue(all('schwarz'in p['material']for p in data['supplies']));self.assertEqual(data['spec']['height'],186);self.assertFalse(self.app.chat_lock.locked())
 def test_malformed_or_executable_geometry_is_not_replaced_by_a_box(self):
  self.model.return_value='Anfrage erfüllt'
  with self.assertRaisesRegex(ValueError,'keine gültigen'):design({'spec':DEFAULT,'request':'Baue einen Beistelltisch'},self.app)
  self.assertFalse(self.app.chat_lock.locked())
  bad=copy.deepcopy(RAW);bad['parts'][0]['script']='rm anything'
  with self.assertRaises(ValueError):assembly(bad)
  for shape in ['javascript','<script>','mesh-url']:
   bad=copy.deepcopy(RAW);bad['parts'][0]['shape']=shape
   with self.assertRaises(ValueError):assembly(bad)
 def test_edit_preserves_custom_geometry_without_a_model_call(self):
  data=design({'spec':DEFAULT,'request':'Baue einen Beistelltisch'},self.app);self.model.reset_mock();updated=design({'spec':data['spec'],'request':'kleiner, schwarzes Holz','previous':data},self.app);self.model.assert_not_called();self.assertEqual(updated['spec']['template'],'custom');self.assertEqual(updated['parts'][0]['shape'],'cylinder');self.assertIn('schwarz',' '.join(updated['steps']));self.assertAlmostEqual(updated['spec']['width'],238)
 def test_no_cloud_fallback_and_busy_lock_is_preserved(self):
  self.app.store.update_settings({'ai_provider':'openai'})
  with self.assertRaises(ValueError):design({'spec':DEFAULT,'request':'Baue einen Beistelltisch'},self.app)
  self.model.assert_not_called();self.app.store.update_settings({'ai_provider':'llamacpp'});self.app.chat_lock.acquire()
  try:
   with self.assertRaises(Exception):design({'spec':DEFAULT,'request':'Baue einen Beistelltisch'},self.app)
   self.assertTrue(self.app.chat_lock.locked())
  finally:self.app.chat_lock.release()
 def test_finish_and_shape_are_distinct_in_recipes(self):
  lamp=design({'spec':DEFAULT,'request':'Ich will eine runde Tischlampe aus schwarzem Holz','automatic':True});panel=design({'spec':DEFAULT,'request':'Ich will ein Leuchtpaneel aus Holz','automatic':True});self.assertNotEqual([p['shape']for p in lamp['parts']],[p['shape']for p in panel['parts']]);self.assertEqual(lamp['spec']['finish'],'black');self.assertIn('schwarz',' '.join(lamp['steps']))

 def test_complex_display_keeps_small_generated_fastener_tools_and_part_specific_steps(self):
  from backend.workshop_requirements import complex_goal
  self.assertTrue(complex_goal('Ich möchte ein Display zum Selberbauen'))
  self.assertFalse(complex_goal('Ein passendes fertiges Optik-Display-Modul'))
  self.assertFalse(complex_goal('Baue eine VR-Brillenfassung\nZusätzliche Angaben: Ein fertiges Optik-Display-Modul'))
  raw=copy.deepcopy(RAW);raw.update(title='Display-Prototyp',tools=['Schraubendreher passend zur ausgewählten Schraube','Messschieber'],concept={'systems':[{'name':'Display und Halter','function':'Zeigt das separat zu wählende Anzeigemodul und seinen mechanischen Halt.'},{'name':'Versorgung','function':'Modul und Verbindung werden erst nach Datenblatt gewählt.'}],'workflow':['Abmessungen des realen Displaymoduls mit dem Modell vergleichen.'],'unresolved':['Welches Displaymodul und welche Versorgung werden verwendet?']})
  raw['parts'][0].update(name='Display-Platzhalter',shape='box',size=[120,70,4],position=[0,110,0],material='plastic')
  raw['parts'].append({'name':'Schraubenkopf als Größenstudie','shape':'cylinder','size':[3,'0.5',3],'position':[10,176,0],'material':'metal'})
  raw['steps']=['Das Displaymodul mit dem Display-Platzhalter vergleichen; Montagebohrungen erst aus dessen Datenblatt übernehmen.','Rundfuß am Sockel positionieren. Die konkrete Befestigung passend zum tatsächlichen Material prüfen.']
  self.model.return_value=json.dumps(raw)
  data=design({'spec':DEFAULT,'request':'Ich möchte ein Display zum Selberbauen','free_design':True},self.app)
  self.assertEqual(data['parts'][-1]['size'],[3,.5,3]);self.assertEqual(data['tools'],raw['tools']);self.assertIn(raw['steps'][1],data['steps'])
  contract=self.model.call_args.kwargs['structured']['anyOf'][0]
  self.assertEqual(contract['properties']['parts']['maxItems'],12);self.assertEqual(contract['properties']['parts']['minItems'],3)
  self.assertEqual(contract['properties']['steps']['maxItems'],8)
  self.assertEqual(self.model.call_count,1)
  data2=design({'spec':data['spec'],'request':'kleiner','previous':data},self.app)
  self.assertEqual(data2['tools'],raw['tools']);self.assertEqual(self.model.call_count,1)
 def test_tool_data_remains_bounded_and_complex_placeholder_is_not_accepted(self):
  raw=copy.deepcopy(RAW);raw['tools']=['Werkzeug']*7
  with self.assertRaisesRegex(ValueError,'Werkzeugliste'):assembly(raw)
  raw=copy.deepcopy(RAW);raw['parts']=raw['parts'][:1]
  raw['concept']={'systems':[{'name':'Form','function':'Nicht ausgearbeitet'},{'name':'Funktion','function':'Nicht ausgearbeitet'}],'workflow':['Ungeklärt'],'unresolved':['Auslegen']}
  self.model.return_value=json.dumps(raw)
  with self.assertRaisesRegex(ValueError,'getrennte Baugruppen'):design({'spec':DEFAULT,'request':'Komplexes mechanisches Gerät','free_design':True},self.app)
  self.assertEqual(self.model.call_count,2);self.assertFalse(self.app.chat_lock.locked())


class DialogueContextRequirementsTests(unittest.TestCase):
 setUp=FreeWorkshopTests.setUp
 def test_asked_options_are_not_silently_promoted_to_design_requirements(self):
  request='Baue mir einen Beistelltisch\nZusätzliche Angaben: Nein\nBeantwortete Rückfragen:\nFrage: Soll er LEDs oder eine Kamera bekommen?\nAntwort: Nein'
  result=design({'spec':DEFAULT,'request':request},self.app)
  self.model.assert_called_once();messages=self.model.call_args.args[1]
  self.assertIn('Soll er LEDs',messages[-1]['content'])
  self.assertNotIn('LEDs sind gewünscht',messages[0]['content'])
  self.assertNotIn('Gestensteuerung als eigenes',messages[0]['content'].split('Maß-/Materialvorgaben:')[-1])
  self.assertNotIn('Beantwortete Rückfragen',result['brief'])
  self.assertFalse(any(p['material']=='light' for p in result['parts']))
