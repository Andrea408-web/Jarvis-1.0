import json,tempfile,threading,time,unittest
from types import SimpleNamespace
from unittest.mock import Mock
from backend.storage import Store
from backend.dual_assistants import DualAssistants
from backend.providers import ProviderError

class DualTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.store=Store(self.temp.name);self.calls=[];self.answers=[];self.block=None
  self.app=SimpleNamespace(store=self.store,chat_lock=threading.Lock(),llamacpp=SimpleNamespace(endpoint_transport=self.transport),local_ai=Mock())
  self.room=DualAssistants(self.app);self.addCleanup(self.room.stop)
 def transport(self,path,payload):
  if path=='/health':return {'status':'ok'}
  self.calls.append(payload)
  if self.block:self.block.wait(3)
  answer=self.answers.pop(0) if self.answers else 'Sir, konkrete lokale Antwort.'
  if isinstance(answer,Exception):raise answer
  return {'choices':[{'finish_reason':'stop','message':{'content':answer}}]}
 def run_job(self,mode='jarvis',text='Erkläre eine Schleife.',owner='one'):
  ident=self.room.submit({'mode':mode,'text':text},owner)['id'];return self.done(ident,owner)
 def done(self,ident,owner='one'):
  deadline=time.monotonic()+4
  while time.monotonic()<deadline:
   data=self.room.get(ident,owner)
   if data['status'] in {'completed','error','cancelled','interrupted'}:return data
   time.sleep(.01)
  self.fail('job did not terminate')
 def test_greeting_skips_tools_and_dual_planning(self):
  registry=Mock();registry.catalogue.side_effect=AssertionError('Greeting must not choose tools');self.app.assistant_tools=registry
  for mode in ('qwen','dual'):
   data=self.run_job(mode,'Hallo');self.assertEqual(data['status'],'completed');self.assertEqual(len(data['messages']),1);self.assertEqual(data['messages'][0]['phase'],'answering');self.assertEqual(data['tools'],[])
  registry.execute.assert_not_called()
 def test_explicit_open_prepares_without_model_tool_guessing(self):
  registry=Mock(max_steps=1);registry.catalogue.side_effect=AssertionError('Explicit opening must not guess tools');registry.execute.return_value={'requires_confirmation':True,'desktop':{'plan':{'state':'review'}}};self.app.assistant_tools=registry
  for mode in ('qwen','dual'):
   data=self.run_job(mode,'Öffne YouTube');self.assertEqual(data['status'],'completed');self.assertEqual(data['tools'][0]['name'],'desktop_prepare');self.assertEqual(data['execution'],'proposal_only')
  self.assertEqual(registry.execute.call_count,2);self.assertEqual(registry.execute.call_args.args[:2],('desktop_prepare',{'goal':'Öffne YouTube'}))
 def test_spoken_name_and_polite_opening_reach_real_desktop_preparation(self):
  registry=Mock(max_steps=1);registry.catalogue.side_effect=AssertionError('Explicit opening must not guess tools');registry.execute.return_value={'requires_confirmation':True,'desktop':{'plan':{'state':'review'}}};self.app.assistant_tools=registry
  for text in ('Gwen, öffne YouTube','Hey Qwen, kannst du bitte Safari öffnen?','Jarvis, würdest du mir Spotify starten?'):
   data=self.run_job('dual',text);self.assertEqual(data['status'],'completed');self.assertEqual(data['tools'][0]['name'],'desktop_prepare');self.assertEqual(data['execution'],'proposal_only')
  self.assertEqual([call.args[1]['goal'] for call in registry.execute.call_args_list],['Öffne YouTube','Öffne Safari','Öffne Spotify'])
 def test_addressed_greeting_uses_no_tools_and_one_answer(self):
  registry=Mock();registry.catalogue.side_effect=AssertionError('Greeting must not choose tools');self.app.assistant_tools=registry
  for text in ('Gwen, Hallo','Hey Qwen, guten Morgen','Hallo Qwen'):
   data=self.run_job('qwen',text);self.assertEqual(data['status'],'completed');self.assertEqual(len(data['messages']),1);self.assertEqual(data['tools'],[])
 def test_tool_selection_has_own_short_system_without_contradictory_persona(self):
  registry=self.registry();self.answers=[json.dumps({'tool':'none','args':{}}),'Sir, eine konkrete Erklärung.']
  data=self.run_job('qwen','Erkläre mir, wie ein Bildschirm funktioniert.');self.assertEqual(data['status'],'completed')
  selection=self.calls[0]['messages'];self.assertEqual(len(selection),2);self.assertIn('genau ein verfügbares Werkzeug oder none',selection[0]['content']);self.assertNotIn('kannst hier keine Apps',selection[0]['content']);registry.execute.assert_not_called()
 def test_single_assistants_have_separate_persistent_histories_and_owner_scope(self):
  self.answers=['Jarvis erklärt.','Qwen erklärt.'];jarvis=self.run_job();qwen=self.run_job('qwen')
  self.assertEqual(jarvis['status'],'completed');self.assertEqual(qwen['status'],'completed');self.assertEqual(len(self.calls),2)
  self.assertEqual([m['text'] for m in self.room.history('jarvis','one')['messages']],['Erkläre eine Schleife.','Jarvis erklärt.'])
  self.assertEqual([m['text'] for m in self.room.history('qwen','one')['messages']],['Erkläre eine Schleife.','Qwen erklärt.'])
  self.assertEqual(self.room.history('qwen','two')['messages'],[])
  with self.assertRaises(ValueError):self.room.get(jarvis['id'],'two')
  restored=DualAssistants(self.app);self.addCleanup(restored.stop);self.assertEqual(restored.get(qwen['id'],'one')['reply'],'Qwen erklärt.')
  self.app.local_ai.assert_not_called()
 def test_dual_really_calls_plan_work_review_sequentially_and_passes_peer_outputs(self):
  self.answers=['Plan: Variablen benennen.','Qwen-Entwurf: Eine Schleife wiederholt.','Sir, geprüfte Erklärung: Wiederholung mit Abbruchbedingung.']
  data=self.run_job('dual');self.assertEqual(data['status'],'completed');self.assertEqual(len(self.calls),3)
  self.assertEqual([m['actor'] for m in data['messages']],['jarvis','qwen','jarvis']);self.assertIn('Plan: Variablen benennen.',self.calls[1]['messages'][-1]['content']);self.assertIn('Qwen-Entwurf:',self.calls[2]['messages'][-1]['content'])
  self.assertEqual(data['verification'],'model_review_only');self.assertEqual(data['execution'],'text_only');self.assertNotIn('percent',data)
  self.assertEqual([e['phase'] for e in data['events']],['waiting','planning','handoff','working','handoff','reviewing','completed'])
 def test_memory_is_explicit_scoped_persistent_and_used_as_data(self):
  j=self.room.remember({'scope':'jarvis','text':'Ich mag trockenen Humor.'},'one');s=self.room.remember({'scope':'shared','text':'Mein Name ist Maxine.'},'one');self.room.remember({'scope':'shared','text':'Nicht im fremden Kontext.'},'two')
  self.run_job();self.run_job('qwen');a=self.calls[0]['messages'][0]['content'];b=self.calls[1]['messages'][0]['content'];self.assertIn('trockenen Humor',a);self.assertNotIn('trockenen Humor',b);self.assertIn('Maxine',b);self.assertNotIn('fremden Kontext',a)
  restored=DualAssistants(self.app);self.addCleanup(restored.stop);self.assertEqual(len(restored.memory('one')),2)
  with self.assertRaises(ValueError):self.room.forget(j['id'],'two')
  self.room.forget(j['id'],'one');self.assertEqual(self.room.memory('one')[0]['id'],s['id'])
 def test_cancel_inflight_discards_output_and_does_not_start_peer(self):
  self.block=threading.Event();ident=self.room.submit({'mode':'dual','text':'Ein Plan.'},'one')['id']
  deadline=time.monotonic()+2
  while not self.calls and time.monotonic()<deadline:time.sleep(.01)
  data=self.room.cancel(ident,'one');self.assertEqual(data['status'],'cancelled');self.block.set();self.app.chat_lock.acquire(timeout=2);self.app.chat_lock.release();self.assertEqual(len(self.calls),1);self.assertEqual(self.room.get(ident,'one')['messages'],[]);self.assertEqual(self.room.history('jarvis','one')['messages'],[])
 def test_global_chat_delete_invalidates_inflight_answer(self):
  self.block=threading.Event();ident=self.room.submit({'text':'Ein Plan.'},'one')['id']
  deadline=time.monotonic()+2
  while not self.calls and time.monotonic()<deadline:time.sleep(.01)
  self.store.clear_all_history();self.block.set();self.app.chat_lock.acquire(timeout=2);self.app.chat_lock.release();self.assertEqual(self.done(ident)['status'],'cancelled');self.assertEqual(self.room.history('jarvis','one')['messages'],[])
 def test_provider_failure_has_no_ollama_or_cloud_fallback_and_no_success(self):
  self.answers=[ProviderError('Die lokale Engine ist nicht bereit.',503)];data=self.run_job('dual');self.assertEqual(data['status'],'error');self.assertEqual(data['reply'],'');self.assertEqual(len(self.calls),1);self.assertIn('lokale Engine',data['error']);self.app.local_ai.assert_not_called()
 def test_incomplete_or_tool_call_response_is_not_claimed_complete(self):
  self.app.llamacpp.endpoint_transport=lambda *args:{'choices':[{'finish_reason':'length','message':{'content':'Nur halb'}}]}
  data=self.run_job();self.assertEqual(data['status'],'error');self.assertEqual(data['messages'],[])
 def test_restart_marks_queued_job_interrupted_instead_of_faking_resume(self):
  self.app.chat_lock.acquire()
  try:
   ident=self.room.submit({'text':'Warte'},'one')['id'];restored=DualAssistants(self.app);self.addCleanup(restored.stop);data=restored.get(ident,'one');self.assertEqual(data['status'],'interrupted');self.assertIn('nicht automatisch',data['error'])
   self.room.cancel(ident,'one')
  finally:self.app.chat_lock.release()
 def test_status_uses_only_local_health_and_owner_recent_jobs(self):
  self.run_job();data=self.room.status('one');self.assertTrue(data['ready']);self.assertEqual(data['engine'],'llama.cpp');self.assertEqual(len(data['recent_jobs']),1);self.assertEqual(self.room.status('two')['recent_jobs'],[])
 def test_input_validation_and_stopped_room(self):
  for body in [{'mode':'cloud','text':'x'},{'text':'x','api_key':'secret'},{'text':''}]:
   with self.assertRaises(ValueError):self.room.submit(body)
  self.room.stop()
  with self.assertRaises(ValueError):self.room.submit({'text':'x'})

 def registry(self):
  registry=Mock();registry.catalogue.return_value=[{'name':'system_status','description':'Read actual local system snapshot','parameters':{'type':'object','properties':{},'additionalProperties':False}},{'name':'desktop_prepare','description':'Prepare only, never execute','parameters':{'type':'object','properties':{'goal':{'type':'string'}},'required':['goal'],'additionalProperties':False}}]
  self.app.assistant_tools=registry;return registry
 def test_real_tool_selection_calls_allowlisted_registry_outside_model_lock(self):
  registry=self.registry();self.answers=[json.dumps({'tool':'system_status','args':{}}),'Sir, der tatsächlich gelesene Status ist verfügbar.']
  def execute(name,args,owner):
   self.assertFalse(self.app.chat_lock.locked());self.assertEqual(owner,'one');return {'ok':True,'free_memory_mb':1234}
  registry.execute.side_effect=execute;data=self.run_job();self.assertEqual(data['status'],'completed');self.assertEqual(len(self.calls),2);registry.execute.assert_called_once_with('system_status',{},'one');self.assertEqual(data['tools'][0]['result']['free_memory_mb'],1234);self.assertEqual(data['execution'],'read_only_tools');self.assertIn('1234',self.calls[1]['messages'][-1]['content']);self.assertIn('response_format',self.calls[0])
 def test_followup_tool_uses_real_evidence_and_stops_before_confirmation(self):
  registry=self.registry();registry.max_steps=3
  registry.catalogue.return_value=[{'name':'browser_inspect','parameters':{'type':'object','properties':{},'additionalProperties':False}},{'name':'browser_prepare','parameters':{'type':'object','properties':{'ref':{'type':'string'}},'required':['ref'],'additionalProperties':False}}]
  self.answers=[json.dumps({'tool':'browser_inspect','args':{}}),json.dumps({'tool':'browser_prepare','args':{'ref':'5'}}),'Sir, der Klick ist nur vorbereitet.']
  registry.execute.side_effect=[{'controls':[{'ref':'5','label':'Weiter'}]},{'requires_confirmation':True,'browser':{'id':'p'}}]
  data=self.run_job('qwen');self.assertEqual(data['status'],'completed');self.assertEqual(len(data['tools']),2);self.assertEqual(data['execution'],'proposal_only');self.assertEqual(len(self.calls),3);self.assertIn('Weiter',self.calls[1]['messages'][-1]['content'])
 def test_identical_followup_is_not_executed_twice(self):
  registry=self.registry();registry.max_steps=3;registry.catalogue.return_value=[{'name':'web_read','parameters':{'type':'object','properties':{'url':{'type':'string'}},'required':['url'],'additionalProperties':False}}]
  choice=json.dumps({'tool':'web_read','args':{'url':'https://example.com/'}});self.answers=[choice,choice,'Sir, die Quelle ist gelesen.'];registry.execute.return_value={'reply':'Quelle'}
  data=self.run_job('qwen');self.assertEqual(data['status'],'completed');registry.execute.assert_called_once();self.assertEqual(len(data['tools']),1)
 def test_no_tool_decision_does_not_execute_and_still_produces_actual_answer(self):
  registry=self.registry();self.answers=[json.dumps({'tool':'none','args':{}}),'Sir, eine reine Textantwort.'];data=self.run_job('qwen');self.assertEqual(data['status'],'completed');self.assertEqual(data['tools'],[]);registry.execute.assert_not_called();self.assertEqual(data['messages'][0]['actor'],'qwen')
 def test_unknown_or_malformed_tool_selection_never_executes(self):
  for answer in ['not JSON',json.dumps({'tool':'shell','args':{'command':'arbitrary'}}),json.dumps({'tool':'none','args':{'ignored':True}})]:
   registry=self.registry();self.answers=[answer];data=self.run_job();self.assertEqual(data['status'],'error');registry.execute.assert_not_called();self.assertEqual(data['reply'],'')
 def test_desktop_tool_is_a_proposal_and_not_reported_as_executed(self):
  registry=self.registry();self.answers=[json.dumps({'tool':'desktop_prepare','args':{'goal':'Öffne Finder'}}),'Sir, der Ablauf wartet auf deine Bestätigung.'];registry.execute.return_value={'requires_confirmation':True,'desktop':{'plan':{'id':'plan-1','state':'review'}},'reply':'Nur vorbereitet.'};data=self.run_job();self.assertEqual(data['status'],'completed');self.assertEqual(data['execution'],'proposal_only');self.assertTrue(data['tools'][0]['result']['requires_confirmation']);self.assertIn('niemals ausgeführt',self.calls[1]['messages'][-1]['content']);self.assertTrue(any('nicht ausgeführt' in event['message'] for event in data['events']))
 def test_tool_failure_is_real_evidence_for_answer_not_invented_success(self):
  registry=self.registry();self.answers=[json.dumps({'tool':'system_status','args':{}}),'Sir, die Statusprüfung ist fehlgeschlagen.'];registry.execute.side_effect=ValueError('Keine Systemdaten verfügbar.');data=self.run_job();self.assertEqual(data['status'],'completed');self.assertFalse(data['tools'][0]['result']['ok']);self.assertIn('Keine Systemdaten',self.calls[1]['messages'][-1]['content'])
 def test_clear_history_removes_job_content_but_keeps_explicit_memory(self):
  memory=self.room.remember({'scope':'shared','text':'Persönliche Vorliebe.'},'one');data=self.run_job();self.room.clear_history('jarvis','one');self.assertEqual(self.room.list('one'),[]);self.assertEqual(self.room.history('jarvis','one')['messages'],[]);self.assertEqual(self.room.memory('one')[0]['id'],memory['id'])

if __name__=='__main__':unittest.main()
