import unittest
from backend.journeys import visit_dates,suggest
class TestDateRegression(unittest.TestCase):
 def test_range(self):
  a,b=visit_dates({'year':2025,'when':'10 & 11 January'})
  self.assertEqual(str(a),'2025-01-10')
  self.assertEqual(str(b),'2025-01-11')
 def test_ambiguous(self):
  self.assertEqual(visit_dates({'year':2026,'when':'30 to 3 May'}),(None,None))
  self.assertEqual(visit_dates({'when':'15 August'}),(None,None))
 def test_suggestion(self):
  rows=[dict(id='a',name='A',country='India',status='Recorded',year=2025,when='10 & 11 January'),dict(id='b',name='B',country='India',status='Recorded',year=2025,when='12 January')]
  self.assertEqual(suggest(rows)[0]['end'],'2025-01-12')
