import os, unittest
from pathlib import Path
from io import BytesIO
os.environ.setdefault('DJANGO_SETTINGS_MODULE','backend.config.settings')
try:
    import django
except ImportError:
    django=None
if django:
    django.setup()
    from django.test import Client
    from django.core.files.uploadedfile import SimpleUploadedFile
ROOT=Path(__file__).resolve().parents[1]

@unittest.skipIf(django is None,'Django не установлен')
class WebTests(unittest.TestCase):
    def setUp(self): self.client=Client(HTTP_HOST='localhost')
    def test_home(self): self.assertContainsText(self.client.get('/'),'PlanCheck')
    def assertContainsText(self,response,text):
        self.assertEqual(response.status_code,200); self.assertIn(text,response.content.decode())
    def test_demo(self): self.assertEqual(self.client.get('/api/demo/').json()['counts']['duplicate'],1)
    def test_upload(self):
        f=SimpleUploadedFile('demo.dxf',(ROOT/'examples/demo.dxf').read_bytes()); r=self.client.post('/api/check/',{'drawing':f}); self.assertEqual(r.status_code,200); self.assertEqual(r.json()['counts']['connection'],1)
    def test_wrong_extension(self): self.assertEqual(self.client.post('/api/check/',{'drawing':SimpleUploadedFile('test.txt',b'x')}).status_code,400)
    def test_empty(self): self.assertEqual(self.client.post('/api/check/').status_code,400)
    def test_corrupt(self): self.assertEqual(self.client.post('/api/check/',{'drawing':SimpleUploadedFile('broken.dxf',b'wrong')}).status_code,422)
    def test_csrf(self): self.assertEqual(Client(enforce_csrf_checks=True,HTTP_HOST='localhost').post('/api/check/').status_code,403)

    def test_health(self): self.assertEqual(self.client.get('/health/').json(), {'status':'ok'})
    def test_upload_limit(self): self.assertEqual(self.client.post('/api/check/', CONTENT_LENGTH=str(22*1024*1024)).status_code,413)
