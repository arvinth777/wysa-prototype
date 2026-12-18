"""Mirror: coaching where A and B never talk. Run: python3 server.py  (http://localhost:8765)"""
import json, os, secrets, sqlite3, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import scorer

DB = sqlite3.connect(os.environ.get("MIRROR_DB", ":memory:"), check_same_thread=False)
DB.executescript("""
create table if not exists pairing(id text primary key, skill text, nudge text, stage int default 0);
create table if not exists attempt(pairing text, stage text, scenario text, answer text, total int, detail text);
""")
STATIC = os.path.join(os.path.dirname(__file__), "static")


def learner_view(pid):
    row = DB.execute("select skill,nudge,stage from pairing where id=?", (pid,)).fetchone()
    if not row:
        return None
    skill, nudge, stage = row
    done = stage >= len(scorer.STAGES)
    out = {"skill": scorer.SKILLS[skill]["label"], "done": done, "attempts_done": stage}
    if not done:
        name = scorer.STAGES[stage]
        out.update(stage=name, scenario=scorer.SCENARIOS[skill][stage], prompts=scorer.prompts_for(skill, nudge, name))
    return out


def submit(pid, answer):
    row = DB.execute("select skill,stage from pairing where id=?", (pid,)).fetchone()
    if not row or row[1] >= len(scorer.STAGES):
        return None
    skill, stage = row
    result = scorer.score(skill, answer)
    DB.execute("insert into attempt values (?,?,?,?,?,?)", (pid, scorer.STAGES[stage], scorer.SCENARIOS[skill][stage],
                                                           answer, result["total"], json.dumps(result["criteria"])))
    DB.execute("update pairing set stage=stage+1 where id=?", (pid,))
    DB.commit()
    return {"score": result["total"], "out_of": 3, "feedback": result["feedback"], **learner_view(pid)}


def coach_view(pid):
    row = DB.execute("select skill,nudge,stage from pairing where id=?", (pid,)).fetchone()
    if not row:
        return None
    skill, nudge, stage = row
    rows = DB.execute("select stage,total,answer,detail from attempt where pairing=? order by rowid", (pid,)).fetchall()
    attempts = [{"stage": s, "score": t, "excerpt": a[:140], "criteria": json.loads(d)} for s, t, a, d in rows]
    totals = {a["stage"]: a["score"] for a in attempts}
    verdict = "waiting for the learner"
    if "transfer" in totals:
        verdict = ("improved on the hint-free task" if scorer.improved(totals["baseline"], totals["transfer"])
                   else "no clear improvement on the hint-free task")
    elif attempts:
        verdict = "in progress"
    return {"skill": scorer.SKILLS[skill]["label"], "nudge": scorer.NUDGES[nudge], "attempts": attempts,
            "verdict": verdict, "note": "Heuristic scoring of reasoning signals; treat as a prompt for review, not a grade."}


class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        if obj is None:
            obj, code = {"error": "not found"}, 404
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p == "/api/options":
            return self._json({"skills": {k: v["label"] for k, v in scorer.SKILLS.items()}, "nudges": scorer.NUDGES})
        if p.startswith("/api/coach/"):
            return self._json(coach_view(p.rsplit("/", 1)[1]))
        if p.startswith("/api/learner/"):
            return self._json(learner_view(p.rsplit("/", 1)[1]))
        with open(os.path.join(STATIC, "index.html"), "rb") as f:
            body = f.read()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        if p == "/api/pairings":
            if data.get("skill") not in scorer.SKILLS or data.get("nudge") not in scorer.NUDGES:
                return self._json({"error": "bad skill or nudge"}, 400)
            pid = secrets.token_urlsafe(6)
            DB.execute("insert into pairing(id,skill,nudge) values (?,?,?)", (pid, data["skill"], data["nudge"])); DB.commit()
            return self._json({"id": pid, "coach_url": f"/?coach={pid}", "learner_url": f"/?learner={pid}"})
        if p.startswith("/api/learner/") and p.endswith("/answer"):
            return self._json(submit(p.split("/")[3], data.get("answer", "")))
        self._json(None)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8765))
    print(f"Mirror on http://localhost:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
