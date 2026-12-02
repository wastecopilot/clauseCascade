import unittest, os, json, io
from unittest.mock import patch
from ai_provider import chat, config

class ProviderTests(unittest.TestCase):
    def test_gemini(self):
        with patch.dict(os.environ, {'AI_PROVIDER':'gemini','GEMINI_API_KEY':'dummy','OPENAI_API_KEY':'other','GEMINI_MODEL':'gemini-3.5-flash-lite'}, clear=True), patch('ai_provider.urllib.request.urlopen') as url:
            url.return_value.__enter__.return_value = io.BytesIO(json.dumps({'candidates':[{'content':{'role':'model','parts':[{'text':'ok'}]}}]}).encode())
            self.assertEqual(chat([{'role':'user','content':'test'}])['content'],'ok')
            req=url.call_args.args[0]
            self.assertEqual(req.full_url,'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent')
            self.assertEqual(req.get_header('X-goog-api-key'),'dummy')
            self.assertEqual(json.loads(req.data)['contents'],[{'role':'user','parts':[{'text':'test'}]}])

    def test_openai(self):
        with patch.dict(os.environ, {'AI_PROVIDER':'openai','OPENAI_API_KEY':'dummy','GEMINI_API_KEY':'other'}, clear=True):
            self.assertEqual(config()[1],'dummy')
            self.assertIn('api.openai.com',config()[3])

    def test_gemini_tool_signature(self):
        part={'functionCall':{'name':'retrieve','args':{'query':'delivery'},'id':'call1'},'thoughtSignature':'opaque-signature'}
        with patch.dict(os.environ, {'AI_PROVIDER':'gemini','GEMINI_API_KEY':'dummy'}, clear=True), patch('ai_provider.urllib.request.urlopen') as url:
            url.return_value.__enter__.side_effect=[io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[part]}}]}).encode()),io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'done'}]}}]}).encode())]
            messages=[{'role':'user','content':'test'}]
            assistant=chat(messages)
            messages.extend([assistant,{'role':'tool','tool_call_id':assistant['tool_calls'][0]['id'],'content':'{"evidence": []}'}])
            self.assertEqual(chat(messages)['content'],'done')
            contents=json.loads(url.call_args.args[0].data)['contents']
            self.assertEqual(contents[1]['parts'][0],part)
            self.assertEqual(contents[2]['parts'][0]['functionResponse'],{'name':'retrieve','id':'call1','response':{'result':{'evidence':[]}}})
