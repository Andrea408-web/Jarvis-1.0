"""Recover once from degenerate local responses without tools or cloud calls."""
import tempfile
import unittest
from unittest.mock import Mock
from backend.storage import Store
from backend.local_ai import LocalClient, _clean_chat_history
from backend.llamacpp import LlamaCppClient
from backend.providers import ProviderError

BAD='Natürlich, ich hoffe, du bist in der Lage, derzeit kleine Nachricht mir zu geben.'

def response(text):return {'done':True,'message':{'content':text}}

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.store=Store(self.folder.name)

    def test_exact_report_is_removed_and_question_retried_without_broken_context(self):
        self.store.append('user','Hallo')
        self.store.append('assistant',BAD)
        transport=Mock(side_effect=[response(BAD),response('LEDs wandeln elektrische Energie in Licht um.')])
        reply=LocalClient(self.store,transport).chat('Wie funktioniert eine LED?')['reply']
        self.assertTrue(reply.startswith('LEDs'))
        self.assertEqual(transport.call_count,2)
        for call in transport.call_args_list:
            self.assertNotIn(BAD,str(call))
            self.assertNotIn('tools',call.args[1])
        messages=transport.call_args.args[1]['messages']
        self.assertEqual(len(messages),2)
        self.assertEqual(messages[-1]['content'],'Wie funktioniert eine LED?')
        self.assertEqual(self.store.history()[-1]['text'],reply)
        self.assertEqual(sum(row['text']=='Wie funktioniert eine LED?' for row in self.store.history()),1)

    def test_failed_recovery_stops_after_two_calls(self):
        transport=Mock(return_value=response(BAD))
        reply=LocalClient(self.store,transport).chat('Hilf mir')['reply']
        self.assertEqual(transport.call_count,2)
        self.assertNotIn(BAD,reply)
        self.assertIn('keine passende Antwort',reply)
        self.assertNotIn(BAD,str(self.store.history()))

    def test_llamacpp_uses_same_recovery(self):
        def result(text):return {'choices':[{'finish_reason':'stop','message':{'content':text}}]}
        transport=Mock(side_effect=[result(BAD),result('Ein Widerstand begrenzt den Strom.')])
        reply=LlamaCppClient(self.store,transport).chat('Was macht ein Widerstand?')['reply']
        self.assertEqual(transport.call_count,2)
        self.assertEqual(reply,'Ein Widerstand begrenzt den Strom.')
        self.assertTrue(all(call.args[0]=='/v1/chat/completions' for call in transport.call_args_list))

    def test_invalid_retry_is_not_saved_or_executed(self):
        transport=Mock(side_effect=[response(BAD),{'done':True,'message':{'content':'Fertig','tool_calls':[{}]}}])
        with self.assertRaises(ProviderError):LocalClient(self.store,transport).chat('Hallo')
        self.assertEqual(self.store.history(),[])

    def test_healthy_response_and_agent_conversations_are_not_retried(self):
        transport=Mock(return_value=response('Eine passende Antwort.'))
        LocalClient(self.store,transport).chat('Hallo');transport.assert_called_once()
        transport=Mock(return_value=response(BAD))
        LocalClient(self.store,transport).chat('Entwurf',conversation='agent-test')
        transport.assert_called_once()
        self.assertEqual(_clean_chat_history([{'role':'user','text':'Hallo'},{'role':'assistant','text':BAD}]),[])

    def test_humor_invitation_is_preserved_and_recovery_requests_contextual_clarification(self):
        text='Ich will deinen Humor herausfordern'
        transport=Mock(side_effect=[response(BAD),response('Dann leg los, Sir. Gib mir ein Thema.')])
        reply=LocalClient(self.store,transport).chat(text)['reply']
        self.assertIn('leg los',reply)
        self.assertEqual(transport.call_args.args[1]['messages'][-1]['content'],text)
        self.assertIn('mehreren möglichen Bedeutungen',transport.call_args.args[1]['messages'][0]['content'])

    def test_first_local_prompt_is_compact_and_keeps_user_preferences(self):
        from backend.persona import instruction
        transport=Mock(return_value=response('Dann leg los, Sir.'))
        LocalClient(self.store,transport).chat('Ich will deinen Humor herausfordern')
        prompt=transport.call_args.args[1]['messages'][0]['content']
        self.assertLess(len(prompt),len(instruction(self.store)))
        self.assertIn('Versprecher',prompt)
        self.assertIn('Humor',prompt)
        self.assertIn('JARVIS',prompt)

    def test_generic_help_on_concrete_question_is_retried_and_not_repeated(self):
        bad='Ja, ich kann dir helfen. Wie kann ich dir helfen?'
        self.store.append('user','Warum ist der Himmel blau?')
        self.store.append('assistant',bad)
        transport=Mock(side_effect=[response(bad),response('Luft streut blaues Sonnenlicht stärker als rotes.')])
        text='Warum ist der Himmel blau?'
        reply=LocalClient(self.store,transport).chat(text)['reply']
        self.assertEqual(transport.call_count,2)
        self.assertIn('Sonnenlicht',reply)
        self.assertNotIn(bad,str(transport.call_args_list))
        self.assertEqual(transport.call_args.args[1]['messages'][-1]['content'],text)
        self.assertEqual(_clean_chat_history([{'role':'user','text':text},{'role':'assistant','text':bad}]),[])

    def test_generic_detector_preserves_greetings_quotes_and_substantive_answers(self):
        from backend.local_ai import _generic_help_reply
        bad='Natürlich! Wie kann ich dir helfen, Sir?'
        self.assertTrue(_generic_help_reply('Ja ich kann dir helfen wie kann ich helfen','Ich will deinen Humor herausfordern'))
        for text in ['Hallo', 'Hallo Jarvis', 'Kannst du mir helfen?', 'Ich brauche Hilfe', 'Hilf mir bitte', 'Ich verstehe das nicht', 'Wiederhole genau: Wie kann ich dir helfen?']:
            with self.subTest(text=text):
                self.assertFalse(_generic_help_reply(bad,text))
        for text in ['Erkläre mir den Unterschied zwischen Strom und Spannung', 'Ich will deinen Humor herausfordern', 'Kannst du mir bei linearen Gleichungen helfen?']:
            with self.subTest(text=text):
                self.assertTrue(_generic_help_reply(bad,text))
        for reply in ['Spannung ist die Potentialdifferenz. Wie kann ich dir helfen?', 'Ja.', 'Bei welchem Teil der Gleichung brauchst du Hilfe?', 'Ich kann dir helfen. Für eine LED brauchst du einen Vorwiderstand.']:
            with self.subTest(reply=reply):
                self.assertFalse(_generic_help_reply(reply,'Was braucht eine LED?'))

    def test_greeting_help_and_quoted_reply_are_not_retried(self):
        bad='Ja, ich kann dir helfen. Wie kann ich dir helfen?'
        for text in ['Hallo Jarvis', 'Kannst du mir helfen?', 'Wiederhole genau: Wie kann ich dir helfen?']:
            transport=Mock(return_value=response(bad))
            self.assertEqual(LocalClient(self.store,transport).chat(text)['reply'],bad)
            transport.assert_called_once()
        history=[{'role':'user','text':'Hallo Jarvis'},{'role':'assistant','text':bad}]
        self.assertEqual(_clean_chat_history(history),history)

    def test_generic_failure_does_not_ask_same_concrete_question_again(self):
        bad='Ich kann dir helfen. Wie kann ich dir helfen?'
        transport=Mock(return_value=response(bad))
        reply=LocalClient(self.store,transport).chat('Warum ist der Himmel blau?')['reply']
        self.assertEqual(transport.call_count,2)
        self.assertIn('keine passende Antwort',reply)
        self.assertNotIn('Wie kann ich',reply)
        self.assertNotIn('Sag mir',reply)

    def test_followup_recovery_keeps_recent_clean_context(self):
        self.store.append('user','Warum schwimmt Holz?')
        self.store.append('assistant','Seine mittlere Dichte ist kleiner als die von Wasser.')
        transport=Mock(side_effect=[response('Wie kann ich dir helfen?'),response('Weil die Auftriebskraft sein Gewicht ausgleichen kann.')])
        reply=LocalClient(self.store,transport).chat('Und warum?')['reply']
        messages=transport.call_args.args[1]['messages']
        self.assertEqual(transport.call_count,2)
        self.assertIn('Warum schwimmt Holz?',str(messages))
        self.assertNotIn('Wie kann ich dir helfen?',str(messages))
        self.assertEqual(messages[-1]['content'],'Und warum?')
        self.assertIn('Auftriebskraft',reply)
