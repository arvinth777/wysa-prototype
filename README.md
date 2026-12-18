# Mirror

**A small prototype for coaching someone’s thinking without a direct conversation.**

[Try the live demo](https://wysa-mirror.vercel.app/) · [Watch the demo](demo/mirror-walkthrough.mp4) · [Read the one-page write-up](WRITEUP.md)

Mirror lets a coach design a practice exercise. A learner works through it independently, reflects on their first answer, and chooses what the coach can see. The app is a prototype for Wysa’s “Coaching without a conversation” prompt—not a clinical product or a validated assessment.

## The idea in one picture

```text
  COACH                      MIRROR                       LEARNER
  ─────                      ──────                       ───────
  Sets a private goal ──┐
  Chooses a skill      ──┼──> Creates separate links ───> Opens learner link
  Writes a scenario    ──┤         and exercises          Chooses what to share
  Defines criteria     ──┘                                      │
       │                                                        ▼
       │                        Baseline: independent answer
       │                                      │
       │                        Practice: draft → question → revision
       │                                      │
       │                        Two more independent exercises
       │                                      │
       └──> Opens coach dashboard <── Learner's sharing choice
             Reviews shared signals
             and records a private judgment
```

There is **no chat** between the two people inside Mirror. They need another way to exchange the learner link. The coach’s private goal is a note for the coach; the app does not send it to the learner or interpret it with AI. The coach's selected skill, practice scenario and criteria shape what the learner sees.

## Try it

### 1. Create a path as the coach

1. Open [Mirror](https://wysa-mirror.vercel.app/).
2. Select **Try a ready-made example** to explore immediately, or select **Create my own coaching path** and follow the three guided steps. Choose a thinking skill, write a **private goal**, a practice scenario and the things a strong answer should consider.
3. Select a fallback reflection question and check the preview. The scenario and criteria appear during practice; the private goal stays on the coach dashboard.
4. Select **Create coaching path**. Keep the coach dashboard link private and send the learner link to the person practising.

For example, the goal might be “help someone question assumptions before making a decision.” The scenario could ask them to investigate why product usage fell after a redesign. The criteria could be “identify the evidence, an assumption and a useful check.”

### 2. Work through it as the learner

1. Open the learner link. Choose whether to share **nothing**, **detected reasoning signals**, or **signals and short answer excerpts** with the coach. You can change this choice later.
2. Answer the baseline question without a hint.
3. Write a first draft for the coach’s practice scenario. Mirror selects one reflection question from its fixed question set, then lets you revise the answer.
4. Complete two additional independent exercises. These use predefined scenarios for the chosen skill and do not include hints.

### 3. Review as the coach

Open the coach dashboard and refresh it as the learner progresses. What appears depends on the learner’s sharing choice. For each shared response, the dashboard shows which reasoning signals the app detected. If the learner chose excerpts, it also shows short portions of their answers and the practice draft. The coach can agree, disagree or mark the signals uncertain and leave a **private** review note. The review note is not sent to the learner.

The dashboard groups the independent exercises separately from the coached revision. This is a starting point for reflection—not proof that someone’s thinking has improved.

## How the feedback works

```text
  Learner's practice draft
            │
            ▼
  Check a few text patterns for the selected skill
  (for example, words suggesting evidence or an assumption)
            │
            ├── A signal appears absent → ask a related reflection question
            │
            └── No missing signal found → use the coach-selected fallback
            │
            ▼
  Learner revises → signals appear on the dashboard only if shared
```

The checker uses **rules and text patterns**, not an AI model. It can miss sound reasoning, mistake a keyword for understanding, or be gamed. The coach’s custom criteria are displayed to the learner and coach, but are **not automatically scored**. Independent scenarios differ in difficulty. A higher number of detected signals is not a reliable measure of learning or intelligence; human review and research with real users would be needed.

## How the repository fits together

```text
  Browser
  static/index.html           Coach and learner screens
          │
          │  JSON requests
          ▼
  server.py                   Creates paths, manages privacy choices,
          │                   stores answers and serves the dashboard
          ├── scorer.py       Thinking skills, example scenarios,
          │                   reflection prompts and heuristic signals
          │
          └── Database        SQLite locally; Postgres when DATABASE_URL is set

  api/index.py + vercel.json  Vercel entry point and routing
  WRITEUP.md                  One-page product explanation
  test_mirror.py              Scoring and prompt unit tests
  test_flow.py                End-to-end HTTP flow and privacy checks
  requirements.txt            Postgres driver for hosted use
```

## Run locally

You need Python 3.10 or newer. Local use requires no external packages or API key.

```bash
cd wysa-prototype
python3 server.py
```

Open [http://localhost:8765](http://localhost:8765). By default, local data is held in memory and disappears when the server stops. To keep local data between restarts, set a SQLite file path:

```bash
MIRROR_DB=mirror.db python3 server.py
```

To use Postgres instead, install the hosted dependency and set `DATABASE_URL` in your environment. Keep credentials out of the repository. The deployed site uses the Vercel entry point and Postgres; the local server binds to `127.0.0.1`.

## Run the tests

```bash
python3 test_mirror.py
python3 test_flow.py
```

The first file checks the scoring and prompt rules. The second exercises path creation, draft and revision, independent exercises, sharing choices, coach review and separation of the two links. These tests verify software behavior; they do not validate learning outcomes.

## Privacy and prototype limits

- **A link is a key, not an identity check.** Anyone with a learner link can submit answers and change sharing settings; anyone with a coach link can access that dashboard. There are no accounts, link revocation or retention controls.
- **Answers are stored on the server**, even if the learner chooses not to show them to the coach. Changing sharing to “nothing” hides them from the dashboard but cannot recall anything the coach has already seen.
- **Do not enter sensitive personal, health or employment information.** Use fictional examples when trying the demo.
- The app has not been evaluated with real coach–learner pairs. Future work includes stronger access and deletion controls, usability studies, more comparable exercises and human-reviewed evaluation.
