# Mirror — coaching without a conversation

A coach selects a thinking skill and a practice prompt; a learner completes an unaided baseline, a guided practice, and an unaided transfer scenario. The coach and learner get separate unguessable links. The optional coach note is private reference material: it is not interpreted by AI and does not change the generated prompt. The coach explicitly selects the prompt and reviews its preview.

## Try it locally

Run `python3 server.py` and open http://localhost:8765. Run `python3 test_mirror.py` for the unit tests. There are no required dependencies for local use. Local data is in memory unless `MIRROR_DB` names a SQLite file. For hosted Postgres, install `requirements.txt` and set `DATABASE_URL` (never commit credentials). The server should only be exposed publicly via the Vercel handler.

## Prototype limitations

Link possession grants access: there are no accounts, revocation, retention controls, or strong identity verification. Do not enter sensitive personal or health information. The learner is informed that the coach sees scores, criteria and answer excerpts. The heuristic pattern scorer can misclassify valid answers or be gamed; different scenarios also differ in difficulty. Its signals are not proof of learning. See WRITEUP.md for product decisions and future work.
