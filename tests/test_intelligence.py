import unittest
from backend.normalize import normalize
from backend.intelligence import audit,fingerprint
class IntelligenceTests(unittest.TestCase):
 def test_album(self):
  r=normalize(dict(name='Example _18',source='Google Photos album title',status='Check'))
  self.assertEqual((r['name'],r['year']),('Example','2018'))
 def test_confirmed_unchanged(self):
  self.assertEqual(normalize(dict(name='Example _18',source='album',status='Recorded'))['name'],'Example _18')
 def test_audit(self):
  a=dict(id='a',name='Example',country='India',year='2025',when='10 January',status='Recorded')
  b=dict(a,id='b',status='Check')
  self.assertEqual(len(audit([a,b])['exact_matches']),1)
  b['when']='11 January'
  self.assertEqual(audit([a,b])['exact_matches'],[])
 def test_fingerprint(self):
  self.assertNotEqual(fingerprint('gmail','x'),fingerprint('calendar','x'))
