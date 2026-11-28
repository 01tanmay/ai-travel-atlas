import unittest
from fastapi.testclient import TestClient
from backend.main import app
class StoragePolicyTests(unittest.TestCase):
 def test_photo_upload_disabled(self):
  self.assertEqual(TestClient(app).post('/api/photo-upload',content=b'image').status_code,410)
