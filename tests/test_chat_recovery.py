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
