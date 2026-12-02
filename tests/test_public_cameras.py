import unittest
import json
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from backend import public_cameras


class PublicCameraCatalogueTests(unittest.TestCase):
 def test_sources_are_public_provenance_not_live_availability_claims(self):
  data=public_cameras.catalogue();self.assertEqual(data['count'],len(data['items']));self.assertTrue(data['network_required'])
  self.assertGreaterEqual(sum(c['country_id']=='DE' for c in data['items']),3)
  for camera in data['items']:
   self.assertEqual(camera['availability'],'not_checked');self.assertIsNone(camera['verified_at'])
   self.assertEqual(camera['url'],camera['embed_url']);self.assertTrue(camera['provider'])
   self.assertIn(urlsplit(camera['embed_url']).hostname,public_cameras._PROVIDER_NAMES)
   self.assertTrue(-90<=camera['lat']<=90);self.assertTrue(-180<=camera['lon']<=180)
  one=data['items'][0];one['aliases'].append('changed in UI');self.assertNotIn('changed in UI',public_cameras.catalogue()['items'][0]['aliases'])
 def test_bundled_device_catalogue_matches_backend(self):
  stored=json.loads((Path(__file__).resolve().parents[1]/'frontend/public-cameras.json').read_text())
  self.assertEqual(stored,public_cameras.catalogue())
 def test_noncurated_origins_credentials_and_http_are_not_exposed(self):
  base=dict(public_cameras.CAMERAS[0]);urls=['http://www.earthcam.com/','https://user:password@www.earthcam.com/','https://127.0.0.1/','https://private.example/camera','https://www.earthcam.com:8443/']
  with patch.object(public_cameras,'CAMERAS',[{**base,'url':url} for url in urls]):self.assertEqual(public_cameras.catalogue()['items'],[])


if __name__=='__main__':unittest.main()
