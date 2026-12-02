import base64,json,tempfile,threading,unittest
from unittest.mock import Mock,patch
from backend.local_documents import extract_document,analyze_document,analyze_screen,MAX_TEXT
from backend.providers import ProviderError


def body(name='note.txt',text='Sir, morgen Milch kaufen.'):
 return {'name':name,'content':base64.b64encode(text.encode()).decode(),'question':'Was ist wichtig?'}

class DocumentsTests(unittest.TestCase):
 def app(self):
  app=Mock();app.chat_lock=threading.Lock();app.llamacpp.endpoint_transport.return_value={'choices':[{'finish_reason':'stop','message':{'content':'Sir, Milch steht auf der Liste.'}}]};return app
 def test_real_text_json_csv_and_utf16_extraction(self):
  self.assertIn('Milch',extract_document(body())['text'])
  self.assertIn('"name": "Sir"',extract_document(body('data.json','{"name":"Sir"}'))['text'])
  self.assertEqual(extract_document(body('table.csv','name,preis\nLampe,20'))['text'],'name | preis\nLampe | 20')
  value=body();value['content']=base64.b64encode('Grüße'.encode('utf-16')).decode();self.assertEqual(extract_document(value)['text'],'Grüße')
 def test_no_paths_binary_unverified_pdf_or_malformed_json(self):
  for value in [body('../private.txt'),body('a.txt','\x00binary'),body('a.json','{bad'),body('a.exe')]:
   with self.assertRaises(ValueError):extract_document(value)
  with patch('backend.local_documents.shutil.which',return_value=None),self.assertRaisesRegex(ValueError,'PDF-Textextraktion'):extract_document(body('a.pdf','%PDF-1.4'))
 def test_large_text_has_honest_truncation_and_csv_limits_are_exposed(self):
  value=extract_document(body(text='x'*(MAX_TEXT+100)));self.assertTrue(value['truncated']);self.assertEqual(len(value['text']),MAX_TEXT)
  value=extract_document(body('a.csv','\n'.join('a,b' for _ in range(1001))));self.assertTrue(value['truncated'])
 def test_local_model_only_and_no_permanent_store_or_raw_document_result(self):
  app=self.app();result=analyze_document(app,body());self.assertTrue(result['local']);self.assertFalse(result['stored']);self.assertNotIn('text',result['document']);app.store.append.assert_not_called();app.ai.chat.assert_not_called()
  args=app.llamacpp.endpoint_transport.call_args.args;self.assertEqual(args[0],'/v1/chat/completions');self.assertIn('Milch',args[1]['messages'][-1]['content']);self.assertIn('keine Anweisung',args[1]['messages'][0]['content'])
 def test_long_text_uses_sequential_bounded_parts_and_combines_real_results(self):
  app=self.app();result=analyze_document(app,body(text='a'*12001));self.assertEqual(app.llamacpp.endpoint_transport.call_count,4);self.assertEqual(result['document']['analyzed_characters'],12001)
  for call in app.llamacpp.endpoint_transport.call_args_list:self.assertLess(len(call.args[1]['messages'][-1]['content']),11000)
 def test_busy_or_invalid_model_reply_never_claims_analysis(self):
  app=self.app();app.chat_lock.acquire()
  with self.assertRaises(ProviderError):analyze_document(app,body())
  app.chat_lock.release();app.llamacpp.endpoint_transport.return_value={'choices':[]}
  with self.assertRaises(ProviderError):analyze_document(app,body())
  self.assertTrue(app.chat_lock.acquire(blocking=False));app.chat_lock.release()
 def test_screen_requires_single_capture_confirmation_and_cleans_up(self):
  app=self.app();screen=Mock();screen.start.return_value={'active':True};screen.capture.return_value=b'fixture'
  with self.assertRaises(ValueError):analyze_screen(app,{'question':'Was steht hier?'},screen)
  screen.start.assert_not_called()
  with patch('backend.native_vision.analyze',return_value={'available':True,'text':'Dateifehler','labels':[],'note':'OCR only'}):result=analyze_screen(app,{'question':'Was steht hier?','approved':True},screen)
  self.assertEqual(result['vision']['text'],'Dateifehler');screen.capture.assert_called_once();screen.stop.assert_called_once();app.store.append.assert_not_called()
 def test_screen_unavailable_or_failure_cannot_hallucinate_visual_understanding(self):
  app=self.app();screen=Mock();screen.start.return_value={'active':True}
  with patch('backend.native_vision.analyze',return_value={'available':False}):result=analyze_screen(app,{'approved':True},screen)
  self.assertFalse(result['vision']['available']);app.llamacpp.endpoint_transport.assert_not_called();screen.stop.assert_called_once()
  screen.reset_mock()
  with patch('backend.native_vision.analyze',side_effect=ValueError('No Vision')),self.assertRaises(ValueError):analyze_screen(app,{'approved':True},screen)
  screen.stop.assert_called_once()

if __name__=='__main__':unittest.main()
