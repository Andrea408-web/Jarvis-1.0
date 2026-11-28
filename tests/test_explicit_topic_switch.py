"""Explicit topic switches exit missing-input state without deleting personal data."""
import tempfile
import unittest
from unittest.mock import Mock
from backend.dialogue import Dialogue
from backend.server import Application

class ExplicitTopicSwitchTests(unittest.TestCase):
    def test_explicit_switch_clears_only_missing_input(self):
        for kind in ['note','app','website','typing_app']:
            for text in ['Andere Frage: Warum ist der Himmel blau?', 'Neues Thema ich will deinen Humor herausfordern', 'Vergiss bitte diese Rückfrage']:
                with self.subTest(kind=kind,text=text):
                    dialogue=Dialogue();dialogue.ask(kind,'Warte?',text='Notizinhalt')
                    self.assertIsNone(dialogue.answer(text))
                    self.assertIsNone(dialogue.get())

    def test_question_shaped_note_contents_are_still_valid(self):
        dialogue=Dialogue();dialogue.ask('note','Was soll drinstehen?')
        text='Warum ist der Himmel blau?'
        self.assertEqual(dialogue.answer(text),{'goal':'Erstelle eine Notiz: '+text})
        dialogue.ask('note','Was soll drinstehen?')
        self.assertEqual(dialogue.answer('Erstelle eine Notiz: Andere Frage: Warum?'),{'goal':'Erstelle eine Notiz: Andere Frage: Warum?'})
        dialogue.ask('note','Was soll drinstehen?')
        text='"Andere Frage: Warum ist der Himmel blau?"'
        self.assertEqual(dialogue.answer(text),{'goal':'Erstelle eine Notiz: '+text})

    def test_switched_question_reaches_model_and_keeps_name_and_history(self):
        with tempfile.TemporaryDirectory() as folder:
            app=Application(folder)
            app.store.update_settings({'user_name':'Maxine'})
            app.store.append('user','Eine ältere Nachricht')
            app.desktop.prepare=Mock(side_effect=AssertionError('No desktop action for new topic'))
            client=Mock();client.chat.return_value={'reply':'Kontrollierte Erklärung','proposed_actions':[]}
            app.selected_client=Mock(return_value=client)
            try:
                app.chat('Erstelle eine Notiz')
                text='Andere Frage: Warum ist der Himmel blau?'
                result=app.chat(text)
                self.assertEqual(result['reply'],'Kontrollierte Erklärung')
                self.assertIsNone(result['pending'])
                self.assertEqual(client.chat.call_args.args,(text,))
                self.assertIsNone(app.dialogue.get())
                self.assertEqual(app.store.settings()['user_name'],'Maxine')
                self.assertIn('Eine ältere Nachricht',str(app.store.history()))
            finally:
                app.office.stop();app.workshop.stop();app.desktop.stop()
