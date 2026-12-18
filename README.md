# Mirror — coaching without a conversation

Mirror is an asynchronous prototype for coaching thinking. A coach selects a skill, describes a private goal, supplies a practice scenario and defines what a good answer should consider. The learner completes an independent baseline, a coached draft → reflection → revision exercise, and two additional independent exercises. Coach and learner never message each other in the app.

The reflection question is selected with simple pattern matching against the draft, with the coach-selected question as a fallback. The free-text goal is private coach reference; it is not interpreted by AI. The coach's practice scenario and success criteria are shown to the learner during practice. The learner chooses whether the coach sees nothing, reasoning signals only, or signals plus short answer excerpts; they may change that choice. Coaches can privately agree, disagree or express uncertainty about the signals.

## Run and test

Run `python3 server.py` and open http://localhost:8765. Run `python3 test_mirror.py` and `python3 test_flow.py`. Local use needs only Python's standard library and uses an in-memory database; set `MIRROR_DB` to a SQLite file for persistence. A deployed instance may use Postgres via `DATABASE_URL` with `pip install -r requirements.txt`. Never commit credentials.

## Limitations

Links are bearer secrets, not accounts: there is no identity verification, link revocation, retention policy or strong authorization. Anyone with a learner link can change its sharing choice. Do not enter health, employment, or other sensitive information. If sharing is revoked the dashboard hides results but previously viewed data cannot be recalled. The draft and responses are stored on the server, even when the learner chooses not to share them with the coach. Text matching is easy to game and can miss sound reasoning. The coach's free-text criteria are not automatically scored. Several unprompted tasks give richer evidence than one, but differing scenarios and heuristic detection do not prove learning. No human study has been conducted.
