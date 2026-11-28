import unittest
from backend.normalize import normalize
class TestNormalize(unittest.TestCase):
 def test_uk(self):
  self.assertEqual(normalize({'country':'Scotland'})['country'],'United Kingdom')
  self.assertEqual(normalize({'country':'Scotland'})['region'],'Scotland')
 def test_alias(self):
  self.assertEqual(normalize({'country':'USA','name':'Banglore'})['name'],'Bengaluru')
  self.assertEqual(normalize({'country':'USA'})['country'],'United States')
 def test_unknown(self):
  self.assertEqual(normalize({'country':'Unknown'})['country'],'')
