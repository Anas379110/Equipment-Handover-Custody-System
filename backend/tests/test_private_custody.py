import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

directory = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = f'sqlite:///{Path(directory.name) / "custody-test.db"}'
os.environ['ADMIN_TOKEN'] = 'synthetic-test-credential'
from app import main
from fastapi.testclient import TestClient

class PrivateCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)
        cls.headers = {'X-Admin-Token': 'synthetic-test-credential'}
        response = cls.client.post('/api/assets', headers=cls.headers, json={'code':'SYN-101','name':'Sample equipment'})
        assert response.status_code == 200
        cls.asset_id = response.json()['id']

    def test_landing_does_not_require_admin(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('Sample equipment', r.text)

    def test_health_does_not_expose_asset_count(self):
        self.assertEqual(self.client.get('/health').json(), {'status': 'ok'})

    def test_asset_data_requires_admin(self):
        for path in ('/api/assets', '/api/assets/SYN-101', '/api/assets/SYN-101/qr.png', '/api/audit', '/api/reports/custody.csv'):
            with self.subTest(path=path):
                r = self.client.get(path)
                self.assertEqual(r.status_code, 401)
                self.assertEqual(r.headers['Cache-Control'], 'no-store')

    def test_bad_admin_token_is_rejected(self):
        self.assertEqual(self.client.get('/api/assets', headers={'X-Admin-Token':'synthetic-wrong'}).status_code, 401)

    def test_unconfigured_token_fails_closed(self):
        with patch.object(main, 'ADMIN_TOKEN', ''):
            self.assertEqual(self.client.get('/api/assets', headers=self.headers).status_code, 401)

    def test_authenticated_list(self):
        r = self.client.get('/api/assets', headers=self.headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['Cache-Control'], 'no-store')
        self.assertEqual(r.json()[0]['name'], 'Sample equipment')

    def test_authenticated_handover_and_history(self):
        r = self.client.post('/api/handovers', headers=self.headers, json={'asset_id':self.asset_id,'to_person':'Synthetic handler','condition':'good'})
        self.assertEqual(r.status_code, 200)
        detail = self.client.get('/api/assets/SYN-101', headers=self.headers)
        self.assertEqual(detail.json()['history'][0]['to'], 'Synthetic handler')
        self.assertEqual(detail.headers['Cache-Control'], 'no-store')

    def test_authenticated_qr_uses_png(self):
        r = self.client.get('/api/assets/SYN-101/qr.png', headers=self.headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['Content-Type'], 'image/png')
        self.assertEqual(r.headers['Cache-Control'], 'no-store')
        self.assertEqual(r.content[:8], b'\x89PNG\r\n\x1a\n')

if __name__ == '__main__':
    unittest.main()
