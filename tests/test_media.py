import unittest,tempfile,io
from PIL import Image
from backend.media import save_image,photo_record
class MediaTests(unittest.TestCase):
 def test_image(self):
  raw=io.BytesIO();Image.new('RGB',(8,8)).save(raw,format='PNG')
  with tempfile.TemporaryDirectory() as d:
   name=save_image(raw.getvalue(),d)
   self.assertEqual(name,save_image(raw.getvalue(),d))
   self.assertTrue(name.endswith('.jpg'))
 def test_invalid(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):save_image(b'not an image',d)
 def test_date(self):
  self.assertEqual(photo_record('a.jpg','a','b','', '')['timestamp'],'')
