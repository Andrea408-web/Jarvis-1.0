"""Controlled OCR transport; no physical camera/Apple Vision accuracy claim."""
import base64,json,unittest
from unittest.mock import Mock,patch
from backend.phone_display import scan
JPEG=b'\xff\xd8\xfffixture'
BODY={'image':base64.b64encode(JPEG).decode(),'mime':'image/jpeg'}

class PhoneDisplayScanTests(unittest.TestCase):
 def test_local_code_and_ios_hint_never_return_raw_private_ocr(self):
  raw='Modellnummer A1549\nSeriennummer SECRET-SERIAL\nIMEI 123456789012345\niOS-Version 12.5.7'
  analyzer=Mock(return_value={'available':True,'text':raw,'labels':[{'label':'SECRET-LABEL'}]})
  result=scan(BODY,analyzer);analyzer.assert_called_once_with(JPEG)
  self.assertEqual(result['candidates'],[{'name':'iPhone 6','evidence':[{'type':'model_number','value':'A1549'}]}])
  self.assertEqual(result['ios_version'],'12.5.7');self.assertTrue(result['needs_confirmation'])
  encoded=json.dumps(result);self.assertNotIn('SECRET',encoded);self.assertNotIn('123456789012345',encoded);self.assertNotIn('text',result)
 def test_explicit_product_name_is_hint_not_confirmed_visual_identity(self):
  result=scan(BODY,lambda _: {'available':True,'text':'Modellname\niPhone 8\nSoftwareversion 16.7.10'})
  self.assertEqual(result['candidates'][0]['name'],'iPhone 8');self.assertEqual(result['ios_version'],'16.7.10');self.assertTrue(result['needs_confirmation'])
 def test_no_ocr_or_non_mac_supports_manual_path_without_label_guess(self):
  for finding in [{'available':False,'text':'iPhone 6'}, {'available':True,'text':'','labels':[{'label':'phone','confidence':.99}]}]:
   result=scan(BODY,lambda _,finding=finding:finding);self.assertEqual(result['candidates'],[]);self.assertIn('manuell',result['message'])
  with patch('backend.native_vision.platform.system',return_value='Linux'):
   self.assertFalse(scan(BODY)['available'])
 def test_unknown_or_conflicting_codes_are_not_resolved_by_guessing(self):
  self.assertEqual(scan(BODY,lambda _: {'available':True,'text':'A9999'})['candidates'],[])
  self.assertEqual(scan(BODY,lambda _: {'available':True,'text':'iPhone 9 / iPhone 10 / iPhone 11 Plus'})['candidates'],[])
  result=scan(BODY,lambda _: {'available':True,'text':'A1549\niPhone 8'})
  self.assertEqual({row['name'] for row in result['candidates']},{'iPhone 6','iPhone 8'});self.assertTrue(result['needs_confirmation'])
 def test_generationally_ambiguous_se_stays_ambiguous_without_code(self):
  self.assertEqual(scan(BODY,lambda _: {'available':True,'text':'iPhone SE'})['candidates'][0]['name'],'iPhone SE')
  self.assertEqual(len(scan(BODY,lambda _: {'available':True,'text':'A1723\niPhone SE'})['candidates']),1)
 def test_invalid_payloads_are_rejected_before_analysis(self):
  analyzer=Mock()
  for body in [{}, {**BODY,'extra':'x'}, {**BODY,'image':'bad!'}, {**BODY,'mime':'image/webp'}, {**BODY,'image':base64.b64encode(b'not an image').decode()}, {**BODY,'image':'a'*5592409}]:
   with self.subTest(keys=list(body)),self.assertRaises(ValueError):scan(body,analyzer)
  analyzer.assert_not_called()
 def test_native_scan_failure_falls_back_and_discloses_no_exception_details(self):
  result=scan(BODY,Mock(side_effect=OSError('PRIVATE PATH')))
  self.assertFalse(result['available']);self.assertNotIn('PRIVATE PATH',json.dumps(result))
