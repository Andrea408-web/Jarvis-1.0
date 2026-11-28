"""Spoken phrasing must reach real executors rather than a model promise."""
import tempfile
import unittest
from unittest.mock import Mock
from backend.request_language import normalize
from backend.task_router import task_request
from backend.server import Application


class SpokenRequestTests(unittest.TestCase):
    def test_spoken_command_wrappers(self):
        cases={
            'Jarvis, kannst du mir bitte Safari öffnen?':'öffne Safari',
            'Hey Jarvis, erstelle mir doch bitte eine Website über Katzen':'erstelle eine Website über Katzen',
            'Könntest du bitte einen Lernplan schreiben?':'schreibe einen Lernplan',
            'Ich möchte, dass du bitte Blender öffnest':'öffne Blender',
            'Erstelle eine Notiz: morgen Blender öffnen':'Erstelle eine Notiz: morgen Blender öffnen',
        }
        for value,expected in cases.items():
            self.assertEqual(normalize(value),expected)
        for value in ['Kannst du mich hören?', 'Wie kann ich eine Website bauen?', 'Ich möchte wissen, wie Holz bearbeitet wird.']:
            self.assertEqual(normalize(value),value)

    def test_plain_artifact_requests_and_negative_questions(self):
        for value,role in [
            ('Jarvis, kannst du mir bitte eine Website über Katzen erstellen?','builder'),
            ('Ich möchte eine Website über mein Geschäft','builder'),
            ('Schreib mir bitte eine Geschichte über den Weltraum','writer'),
            ('Kannst du mir einen Lernplan schreiben?','planner'),
        ]:
            self.assertEqual(task_request(value)['role'],role)
        for value in ['Erstelle keine Website', 'Kannst du bitte keine Website bauen?', 'Wie kann ich eine Website bauen?', 'Was kann ich machen?', 'Kannst du mir bitte erklären, wie ich eine Website erstellen kann?']:
            self.assertIsNone(task_request(value))

    def test_chat_dispatches_without_using_chat_model(self):
        with tempfile.TemporaryDirectory() as folder:
            app=Application(folder)
            app.dispatch_agent=Application.dispatch_agent.__get__(app)
            app.office.submit=Mock(return_value={'id':'a'*32})
            app.selected_client=Mock(side_effect=AssertionError('No chat model should promise execution'))
            app.desktop.prepare=Mock(return_value={'plan':{'id':'b'*32}})
            try:
                for text in ['Jarvis, kannst du mir bitte eine Website über Katzen erstellen?', 'Schreib mir bitte eine Geschichte über den Weltraum', 'Ich brauche einen Lernplan für Englisch']:
                    result=app.chat(text)
                    self.assertEqual(result['job_id'],'a'*32)
                result=app.chat('Jarvis, könntest du mir bitte Blender öffnen?')
                self.assertEqual(result['view'],'desktop')
                self.assertEqual(app.desktop.prepare.call_args.args[0]['goal'],'öffne Blender')
            finally:app.office.stop()

    def test_vacuous_replies_do_not_pollute_next_question(self):
        from backend.local_ai import _clean_chat_history, _repair_chat_reply
        with tempfile.TemporaryDirectory() as folder:
            from backend.storage import Store
            store=Store(folder)
            bad='Natürlich, ich hoffe, du bist in der Lage, diese Antwort zu geben.'
            history=[{'role':'user','text':'Hallo'}, {'role':'assistant','text':bad}]
            self.assertEqual(_clean_chat_history(history),[])
            reply=_repair_chat_reply(bad,'Hilf mir bitte',history,store)
            self.assertNotEqual(reply,bad)
            self.assertIn('keine passende Antwort',reply)
