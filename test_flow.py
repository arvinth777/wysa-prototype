import json, os, socket, subprocess, sys, time, unittest, urllib.request, urllib.error

class Flow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0)); cls.port=s.getsockname()[1]
        cls.server=subprocess.Popen([sys.executable,'server.py'],env={**os.environ,'PORT':str(cls.port)},stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        for _ in range(50):
            try: cls.req('/api/options'); break
            except (OSError, urllib.error.URLError): time.sleep(.05)
        else: raise RuntimeError('server did not start')
    @classmethod
    def tearDownClass(cls): cls.server.terminate(); cls.server.wait(timeout=5)
    @classmethod
    def req(cls,path,data=None):
        b=json.dumps(data).encode() if data is not None else None
        return json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{cls.port}'+path,b,{'Content-Type':'application/json'}),timeout=5))
    def test_full_coaching_and_privacy(self):
        x=self.req('/api/pairings',{'skill':'evidence','nudge':'name_assumption','intent':'private goal','criteria':'Compare evidence','scenario':'A product loses users. What would you check?'})
        c=x['coach_url'].split('=')[1]; l=x['learner_url'].split('=')[1]
        self.assertNotEqual(c,l)
        with self.assertRaises(urllib.error.HTTPError): self.req('/api/coach/'+l)
        v=self.req('/api/learner/'+l); self.assertEqual(v['step'],'baseline'); self.assertNotIn('intent',v); self.assertIsNone(v['reflection'])
        self.req('/api/learner/'+l+'/answer',{'answer':'I need to check whether this change caused the results.'})
        v=self.req('/api/learner/'+l); self.assertEqual(v['step'],'practice'); self.assertIn('product loses users',v['scenario'])
        self.req('/api/learner/'+l+'/answer',{'answer':'I would investigate the fall in usage.'})
        v=self.req('/api/learner/'+l); self.assertEqual(v['step'],'revise'); self.assertTrue(v['reflection']); self.assertEqual(v['draft'],'I would investigate the fall in usage.')
        self.req('/api/learner/'+l+'/answer',{'answer':'The evidence is usage fell. I assume the measurement is comparable. I would change my mind if data showed a tracking error.'})
        self.assertEqual(self.req('/api/coach/'+c)['responses'],[])
        self.req('/api/learner/'+l+'/sharing',{'sharing':'signals'})
        self.assertNotIn('excerpt',self.req('/api/coach/'+c)['responses'][0])
        for step in ('transfer1','transfer2'):
            v=self.req('/api/learner/'+l); self.assertEqual(v['step'],step); self.assertIsNone(v['reflection'])
            self.req('/api/learner/'+l+'/answer',{'answer':'I would check evidence and test assumptions before deciding.'})
        self.assertTrue(self.req('/api/learner/'+l)['done'])
        self.req('/api/learner/'+l+'/sharing',{'sharing':'excerpts'})
        dashboard=self.req('/api/coach/'+c); self.assertEqual(len(dashboard['responses']),4); self.assertIn('draft_excerpt',dashboard['responses'][1])
        self.req('/api/coach/'+c+'/review',{'step':'revise','decision':'disagree','note':'Missed the reasoning.'})
        self.assertEqual(self.req('/api/coach/'+c)['responses'][1]['review']['decision'],'disagree')
        self.req('/api/learner/'+l+'/sharing',{'sharing':'none'})
        self.assertEqual(self.req('/api/coach/'+c)['responses'],[])
    def test_validation(self):
        with self.assertRaises(urllib.error.HTTPError): self.req('/api/pairings',{'skill':'evidence','nudge':'name_assumption'})

if __name__=='__main__': unittest.main()
