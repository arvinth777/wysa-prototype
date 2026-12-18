"""Mirror: asynchronous coaching prototype. Run: python3 server.py"""
import json, os, secrets, sqlite3, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import scorer

DATABASE_URL = os.environ.get('DATABASE_URL')
if DATABASE_URL:
    import psycopg

def db(query, args=(), fetch=False):
    if DATABASE_URL:
        with psycopg.connect(DATABASE_URL) as c:
            with c.cursor() as cur:
                cur.execute(query.replace('?', '%s'), args)
                result = cur.fetchall() if fetch else cur.rowcount
            return result
    cur = local_db.execute(query, args)
    result = cur.fetchall() if fetch else cur.rowcount
    local_db.commit()
    return result

if not DATABASE_URL:
    local_db = sqlite3.connect(os.environ.get('MIRROR_DB', ':memory:'), check_same_thread=False)
db('CREATE TABLE IF NOT EXISTS mirror_sessions (coach_key TEXT PRIMARY KEY, learner_key TEXT UNIQUE NOT NULL, payload TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0)')
STATIC = os.path.join(os.path.dirname(__file__), 'static')
STEPS = ['baseline', 'practice', 'transfer1', 'transfer2']

def load(key, coach=False):
    rows = db('SELECT coach_key, payload, revision FROM mirror_sessions WHERE ' + ('coach_key' if coach else 'learner_key') + ' = ?', (key,), True)
    return (rows[0][0], json.loads(rows[0][1]), rows[0][2]) if rows else None

def save(coach_key, state, revision):
    return db('UPDATE mirror_sessions SET payload=?, revision=revision+1 WHERE coach_key=? AND revision=?', (json.dumps(state), coach_key, revision)) == 1

def valid_text(x, maximum=1000):
    return isinstance(x, str) and 0 < len(x.strip()) <= maximum

def score(skill, answer):
    # Heuristic signals only; the coach's free-text rubric is not automatically evaluated.
    return scorer.score(skill, answer)

def view_learner(state):
    step = state['step']
    out = {'skill': scorer.SKILLS[state['skill']]['label'], 'step': step,
           'done': step == 'done', 'history': state['responses'],
           'sharing': state['sharing'], 'draft': state.get('draft', '')}
    if step != 'done':
        base = 'practice' if step == 'revise' else step
        reflection = None
        if step == 'revise':
            result = score(state['skill'], state['draft'])
            missing = next((x['criterion'] for x in result['criteria'] if not x['met']), None)
            questions = {'Cites evidence':'What specific evidence supports your position?', 'Names an assumption':'What are you assuming, and how could you check it?', 'Says what would change their mind':'What result would change your conclusion?', 'Takes a position':'What position would you take, and why?', 'Raises a counter-argument':'What is the strongest argument against your position?', 'Answers the objection':'How would you respond to the strongest objection?', 'Gives a confidence level':'How confident are you, and why?', 'Names what is unknown':'What key information is still unknown?', 'Proposes a cheap check':'What is one quick check to reduce uncertainty?'}
            reflection = questions.get(missing, scorer.NUDGES[state['nudge']])
        out.update(scenario=state['scenarios'][base], criteria=state['criteria'], reflection=reflection)
    return out

def view_coach(state):
    shared = []
    if state['sharing'] != 'none':
        for r in state['responses']:
            item = {'step': r['step'], 'signals': r['signals'], 'review': state['reviews'].get(r['step'])}
            if state['sharing'] == 'excerpts':
                item['excerpt'] = r['answer'][:200]
                if r.get('draft'): item['draft_excerpt'] = r['draft'][:200]
            shared.append(item)
    return {'skill': scorer.SKILLS[state['skill']]['label'], 'intent': state['intent'],
            'criteria': state['criteria'], 'scenario': state['scenarios']['practice'],
            'sharing': state['sharing'], 'responses': shared, 'step': state['step'],
            'nudge': scorer.NUDGES[state['nudge']]}

class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        if obj is None: obj, code = {'error':'Not found'}, 404
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header('Content-Type', 'application/json'); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p == '/api/options': return self._json({'skills': {k:v['label'] for k,v in scorer.SKILLS.items()}, 'nudges':scorer.NUDGES, 'examples':scorer.SCENARIOS})
        if p.startswith('/api/coach/'):
            r=load(p.rsplit('/',1)[1], True); return self._json(view_coach(r[1]) if r else None)
        if p.startswith('/api/learner/'):
            r=load(p.rsplit('/',1)[1]); return self._json(view_learner(r[1]) if r else None)
        with open(os.path.join(STATIC,'index.html'),'rb') as f: b=f.read()
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        p=urllib.parse.urlparse(self.path).path
        try:
            length=int(self.headers.get('Content-Length','0'))
            if length > 20000: return self._json({'error':'Request is too large.'},413)
            data=json.loads(self.rfile.read(length) or b'{}')
            if not isinstance(data,dict): raise ValueError()
        except (ValueError, json.JSONDecodeError): return self._json({'error':'Invalid request.'},400)
        if p == '/api/pairings':
            skill,nudge=data.get('skill'),data.get('nudge')
            intent,criteria,scenario=(data.get(k,'').strip() if isinstance(data.get(k,''),str) else '' for k in ('intent','criteria','scenario'))
            if skill not in scorer.SKILLS or nudge not in scorer.NUDGES or not all(valid_text(x) for x in (intent,criteria,scenario)):
                return self._json({'error':'Choose a skill and prompt, and enter your goal, criteria and practice scenario.'},400)
            c,l=secrets.token_urlsafe(24),secrets.token_urlsafe(24); examples=scorer.SCENARIOS[skill]
            state={'skill':skill,'nudge':nudge,'intent':intent,'criteria':criteria,'scenarios':{'baseline':examples[0], 'practice':scenario, 'transfer1':examples[1], 'transfer2':examples[2]}, 'step':'baseline','draft':'','sharing':'none','responses':[],'reviews':{}}
            db('INSERT INTO mirror_sessions (coach_key,learner_key,payload) VALUES (?,?,?)',(c,l,json.dumps(state)))
            return self._json({'coach_url':'/?coach='+c,'learner_url':'/?learner='+l})
        parts=p.strip('/').split('/')
        if len(parts)==4 and parts[:2]==['api','learner']:
            found=load(parts[2]); action=parts[3]
            if not found: return self._json(None)
            c,s,rev=found
            if action=='sharing':
                if data.get('sharing') not in ('none','signals','excerpts'): return self._json({'error':'Invalid sharing choice.'},400)
                s['sharing']=data['sharing']
            elif action=='answer':
                answer=data.get('answer','')
                if not valid_text(answer,5000): return self._json({'error':'Enter an answer of up to 5,000 characters.'},400)
                if s['step']=='done': return self._json({'error':'All exercises are complete.'},400)
                if s['step']=='practice': s['draft']=answer.strip(); s['step']='revise'
                else:
                    step=s['step']; result=score(s['skill'],answer)
                    s['responses'].append({'step':step,'answer':answer.strip(),'draft':s['draft'] if step=='revise' else '', 'signals':result['criteria']})
                    s['draft']=''; s['step']={'baseline':'practice','revise':'transfer1','transfer1':'transfer2','transfer2':'done'}[step]
            else: return self._json(None)
            if not save(c,s,rev): return self._json({'error':'This path changed in another tab. Refresh and try again.'},409)
            return self._json(view_learner(s))
        if len(parts)==4 and parts[:2]==['api','coach'] and parts[3]=='review':
            found=load(parts[2],True)
            if not found:return self._json(None)
            c,s,rev=found; step=data.get('step'); decision=data.get('decision'); note=data.get('note','')
            allowed={r['step'] for r in s['responses']} if s['sharing']!='none' else set()
            if step not in allowed or decision not in ('agree','disagree','uncertain') or not isinstance(note,str) or len(note)>1000:
                return self._json({'error':'Invalid review.'},400)
            s['reviews'][step]={'decision':decision,'note':note.strip()}
            if not save(c,s,rev): return self._json({'error':'This path changed in another tab. Refresh and try again.'},409)
            return self._json(view_coach(s))
        return self._json(None)
    def log_message(self,*a): pass

if __name__=='__main__':
    port=int(os.environ.get('PORT',8765)); print(f'Mirror on http://localhost:{port}')
    HTTPServer(('127.0.0.1',port),H).serve_forever()
