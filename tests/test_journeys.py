import unittest
from backend.journeys import suggest,matching_photos
class TestJourneys(unittest.TestCase):
 def test_group(self):
  rows=[dict(id='a',name='A',country='India',status='Recorded',when='2025-01-01'),dict(id='b',name='B',country='India',status='Visited',when='2025-01-03')]
  self.assertEqual(len(suggest(rows)),1)
  rows[1]['status']='Check'
  self.assertEqual(suggest(rows),[])
 def test_unknown(self):
  self.assertEqual(suggest([dict(id='a',name='A',country='India',status='Recorded',when='January')]),[])
 def test_photos(self):
  self.assertEqual(matching_photos({},[]),[])
