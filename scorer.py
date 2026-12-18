"""Intent layer: turns a coach's structured intent into prompts and scores a learner's answer.

Deterministic on purpose (regex signals): it runs offline and is testable. The scoring
function is the single seam where an LLM judge would replace the regexes.
"""
import re

SKILLS = {
    "evidence": {
        "label": "Separate evidence from assumptions",
        "criteria": [
            ("Cites evidence", r"\b(because|data|evidence|source|study|number|\d+%?|measured|observed)\b",
             "Back at least one claim with something you can point to (a number, an observation, a source)."),
            ("Names an assumption", r"\b(assum\w*|presum\w*|taking for granted|if (?:we|this|that|it)|unless|provided that)\b",
             "Say out loud what you are taking for granted."),
            ("Says what would change their mind", r"\b(would change my mind|disprove\w*|proved wrong|i would be wrong if|unless we see|if we saw|falsif\w*)\b",
             "State what result would make you change your conclusion."),
        ],
    },
    "counter": {
        "label": "Weigh the other side",
        "criteria": [
            ("Takes a position", r"\b(i (?:think|believe|would|recommend)|my view|therefore|so we should|the best option)\b",
             "Commit to a position before weighing it."),
            ("Raises a counter-argument", r"\b(however|but|on the other hand|counter\w*|alternatively|the strongest objection|critics)\b",
             "Give the strongest argument against your own position."),
            ("Answers the objection", r"\b(still|even so|nevertheless|the reason (?:i|we)|that is why|which is why|this is outweighed|mitigat\w*)\b",
             "Respond to that objection instead of leaving it hanging."),
        ],
    },
    "uncertainty": {
        "label": "Quantify uncertainty",
        "criteria": [
            ("Gives a confidence level", r"(\b\d{1,3}\s?%|\bconfiden\w*|\blikel\w*|\bprobab\w*|\bodds\b|\bchance\b)",
             "Attach a rough confidence or probability to your answer."),
            ("Names what is unknown", r"\b(unknown|don't know|do not know|not sure|unclear|missing|would need to know|gap in)\b",
             "List the thing you most wish you knew."),
            ("Proposes a cheap check", r"\b(test|check|measure|pilot|experiment|sample|verify|survey|ask)\b",
             "Suggest the cheapest way to reduce that uncertainty."),
        ],
    },
}

# Each skill has three different scenarios: baseline, practice, transfer (no hints).
SCENARIOS = {
    "evidence": [
        "A team's weekly active users rose 12% after a redesign. A manager says the redesign caused it. What do you conclude?",
        "A school adds a homework app and test scores rise. The principal wants to buy it for every class. What do you tell them?",
        "A clinic reports fewer flu cases after installing air purifiers. Should other clinics copy it?",
    ],
    "counter": [
        "Your company can hire two senior engineers or five juniors with the same budget. Which should it do?",
        "A city can build a bike lane or add a bus route with the same budget. Which should it fund?",
        "A startup can raise money now at a low valuation or wait six months. What should it do?",
    ],
    "uncertainty": [
        "Estimate how many people in your city will order food delivery on a rainy Friday. What do you say?",
        "Will a new feature increase paid sign-ups next quarter? Give your answer.",
        "How long will it take a new hire to become productive on a large codebase?",
    ],
}

# The coach picks from this fixed vocabulary; the layer turns each into a question for the learner.
NUDGES = {
    "name_assumption": "Before you answer, list the assumption you are least sure about.",
    "strongest_objection": "Write the strongest objection to your own answer, then respond to it.",
    "confidence": "End with how confident you are, as a percentage, and why.",
    "cheap_test": "Say what quick check would tell you if you are wrong.",
}

STAGES = ["baseline", "practice", "transfer"]


def prompts_for(skill, nudge, stage):
    """Questions the learner sees. The coach's raw intent never reaches the learner."""
    qs = ["What is your answer and why?"]
    if stage == "practice":  # baseline and transfer are both unaided
        qs.append(NUDGES.get(nudge, NUDGES["name_assumption"]))
        qs.append("What would you check next?")
    return qs


def score(skill, answer):
    """Return per-criterion 0/1 hits, a 0-3 total and next-step feedback for the learner."""
    text = (answer or "").lower()
    results, feedback = [], []
    for name, pattern, advice in SKILLS[skill]["criteria"]:
        hit = bool(re.search(pattern, text))
        results.append({"criterion": name, "met": hit})
        if not hit:
            feedback.append(advice)
    total = sum(r["met"] for r in results)
    words = len(text.split())
    if words < 25:
        feedback.append("Your answer is short; give your reasoning in a few sentences.")
        total = min(total, 1)  # very short answers cannot score full marks
    return {"criteria": results, "total": total, "feedback": feedback}


def improved(baseline_total, transfer_total):
    """Honest signal: improvement counts only on the hint-free transfer task."""
    return transfer_total - baseline_total >= 1 and transfer_total >= 2
