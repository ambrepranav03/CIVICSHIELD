import unittest
from fastapi.testclient import TestClient
from app.main import app, correlate, audit, build_report

class CivicShieldTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def test_home(self):
        r=self.client.get('/'); self.assertEqual(r.status_code,200); self.assertIn('CIVICSHIELD',r.text)
    def test_health(self): self.assertEqual(self.client.get('/api/health').status_code,200)
    def test_agents_nine(self): self.assertEqual(len(self.client.get('/api/agents').json()),9)
    def test_investigation_validation(self): self.assertEqual(self.client.post('/api/investigate',json={'query':'x'}).status_code,422)
    def test_correlate(self):
        d=correlate([{'title':'Flooding road closure Pune'},{'title':'Pune flooding update'}]); self.assertGreaterEqual(d['records_analysed'],2)
    def test_audit(self):
        d=audit([{'url':'https://example.com'}],['offline']); self.assertEqual(d['evidence_count'],1); self.assertEqual(len(d['collection_errors']),1)


    def test_media_intelligence_is_metadata_only(self):
        from app.main import media_intelligence
        d=media_intelligence([{'kind':'image','title':'Photo','url':'https://example.com/photo'}])
        self.assertEqual(d['count'],1)
        self.assertEqual(d['items'][0]['authenticity'],'not_assessed')

    def test_evidence_relationships_are_candidates(self):
        from app.main import evidence_relationships
        d=evidence_relationships([{'title':'Pune flood road closure','source':'Outlet A'},{'title':'Pune flood road update','source':'Outlet B'}])
        self.assertEqual(len(d['nodes']),2)
        self.assertIn('edges',d)

    def test_feed_endpoint(self):
        r=self.client.get('/api/feed')
        self.assertEqual(r.status_code,200)
        self.assertIn('items',r.json())


    def test_pdf_report_generates_charted_pdf(self):
        import os
        import app.main as module
        jid='civicshield_test_pdf'
        module._jobs[jid]={'report':{'id':jid,'query':'Test query','location':'Pune','created':module.now(),
          'completed':module.now(),'conclusion':'Test conclusion','executive_summary':'Test summary',
          'model_note':'Test model note','counts':{'total':2,'news':1,'media':1},
          'key_findings':[{'title':'Test source','source':'Test publisher','url':'https://example.com','date':'2026-12-24','kind':'news'}],
          'collection_errors':[],'confidence':'Limited','limitations':['Test limitation'],
          'agent_findings':{},'evidence_graph':{'edges':[],'independent_source_count':1},
          'timeline':[{'date':'2026-12-24','title':'Test source','source':'Test publisher'}]}}
        try:
            response=self.client.get('/api/report/'+jid+'.pdf')
            self.assertEqual(response.status_code,200)
            self.assertTrue(response.content.startswith(b'%PDF'))
        finally:
            module._jobs.pop(jid,None)
            try: os.remove(module.DATA_DIR/(jid+'.pdf'))
            except FileNotFoundError: pass

if __name__=='__main__': unittest.main()
