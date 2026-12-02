import unittest,tempfile
from fastapi.testclient import TestClient
from app import create_app
class FeedbackTests(unittest.TestCase):
    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as folder, TestClient(create_app(True,folder)) as c:
            for path,payload in [('/api/search',{'query':''}),('/api/search',{'query':'   '}),('/api/search',{'query':'a'*301}),('/api/simulate',{'source':'x','days':-1}),('/api/compare',{'source':'x','days':[]}),('/api/portfolio',{})]:
                r=c.post(path,json=payload); self.assertEqual(r.status_code,422); self.assertEqual(set(r.json()),{'message'}); self.assertIsInstance(r.json()['message'],str)
            self.assertEqual(c.post('/api/search',json={'query':' payment '}).status_code,200)
if __name__=='__main__':unittest.main()
