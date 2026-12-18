# Mirror: coaching without a conversation (Wysa Problem 1)

**What I built.** A small web app where coach A sharpens how learner B thinks without the two ever talking. A picks one thinking skill (separate evidence from assumptions, weigh the other side, or quantify uncertainty) and one nudge from a fixed menu. The app creates a private path for B with three rounds: a baseline, a practice round with hints, and a hint-free transfer round on a different scenario. A sees a dashboard of what B showed in each round. Run it with `python3 server.py`; there are no dependencies. Tests: `python3 test_mirror.py`.

**What sits between A and B.** A structured intent layer, not free text. A's choices are a skill and a nudge, so nothing A writes can be garbled or leaked. The layer turns that intent into questions for B (B never sees A's raw choice, only the wording of the question), scores B's answer against three observable criteria for that skill, and sends B actionable feedback and A a digest with an excerpt.

**How we know B's thinking improved.** Practice scores can rise just because B learned the hints, so the verdict only counts the hint-free transfer round on a new scenario: it must beat the baseline by at least one criterion and reach at least two of three. A also sees the per-criterion trend, not just a total.

**Key decisions and why.**
1. Fixed vocabulary for A (skill plus nudge) instead of free text, to preserve intent without a direct channel.
2. Three different scenarios per skill, so improvement can't come from memorising one case.
3. Scoring is deterministic regex signals. It runs offline and is testable, but it is gameable, and the dashboard says so ("a prompt for review, not a grade"). The `score()` function is the single seam where an LLM judge would replace it.
4. Standard library only (http.server, sqlite3, vanilla JS), so a reviewer can run it in one command.

**What I'd do next with more time.** Swap the regex scorer for an LLM judge with a rubric and check agreement against human-labelled answers; let A review B's flagged answers asynchronously; add accounts and persistence; test with real coach-learner pairs and measure whether transfer scores predict improvement.

**AI tools.** I used Claude Code to draft the code and this write-up. I decided the design, checked it by running the unit tests and a full coach-learner flow over HTTP, and looked at both views in the browser. I rejected sending A's free text straight to B, and kept the scorer deterministic instead of calling a model I could not test here.
