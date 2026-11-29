"""UI-only opening offers must produce a real owner-scoped view, not device actions."""
import tempfile
import time
import unittest
from unittest.mock import Mock
from backend.server import Application

class WorkbenchOpeningTests(unittest.TestCase):
 def setUp(self):
  self.folder=tempfile.TemporaryDirectory();self.app=Application(self.folder.name);self.app.store.update_settings({'ai_provider':'llamacpp'})
  self.app.llamacpp.chat=Mock(return_value={'reply':'Eine kleine Lampe wäre eine Idee. Soll ich das Techniklabor öffnen?','proposed_actions':[]})
  self.app.code_room._generate=Mock(side_effect=AssertionError('Opening a view must not call a model'))
 def tearDown(self):
  self.app.workbench.clear();self.app.workshop.stop();self.app.office.stop();self.app.desktop.stop();self.folder.cleanup()
 def offer(self,owner='owner-a'):
  result=self.app.chat('Ich möchte über eine neue Bastelidee sprechen.',owner)
  self.assertIn('Soll ich die 3D-Bauansicht öffnen?',result['reply']);return result
 def test_yes_opens_real_new_view_and_clarifies_without_generation(self):
  self.offer();result=self.app.chat('Ja bitte','owner-a')
  self.assertEqual(result['view'],'workbench');self.assertEqual(result['workbench']['state'],'needs_details')
  self.assertIn('Was möchtest du',result['workbench']['questions'][0]);self.app.code_room._generate.assert_not_called()
  self.assertEqual(len(self.app.workbench.entries),1)
 def test_no_and_unrelated_confirmation_do_not_create_jobs(self):
  self.offer();result=self.app.chat('Nein danke','owner-a');self.assertNotIn('workbench',result);self.assertEqual(self.app.workbench.entries,{})
  result=self.app.chat('Ja','owner-a');self.assertNotIn('workbench',result)
 def test_owner_clear_expiry_and_new_topic_prevent_stale_opening(self):
  self.offer();self.assertNotIn('workbench',self.app.chat('Ja','owner-b'))
  self.assertEqual(self.app.chat('Ja','owner-a')['view'],'workbench')
  self.app.clear_chat();self.offer();self.app.clear_chat();self.assertNotIn('workbench',self.app.chat('Ja','owner-a'))
  self.offer();self.app.workbench.open_offers['owner-a']=time.monotonic()-1;self.assertNotIn('workbench',self.app.chat('Ja','owner-a'))
  self.offer();self.app.chat('Wie heißt du?','owner-a');self.assertNotIn('workbench',self.app.chat('Ja','owner-a'))
 def test_explicit_old_lab_name_opens_new_view_without_old_lab(self):
  result=self.app.chat('Öffne das Techniklabor','owner-a');self.assertEqual(result['view'],'workbench');self.assertEqual(result['workbench']['state'],'needs_details')
  key=result['workbench']['id'];self.assertEqual(self.app.chat('Öffne die Bauansicht','owner-a')['workbench']['id'],key)
  self.app.code_room._generate.assert_not_called()
