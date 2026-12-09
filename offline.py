"""Offline demo engine - the app still works with NO API key and NO internet.

It uses rule-based heuristics (question banks, keyword and length signals,
templates). It is a fallback and a safety net for live demos; real AI mode
(Gemini / Groq / Claude) gives far more specific questions and feedback.
"""
import random
import re
import zlib

from analyzer import BUZZWORDS, HEDGES, count_terms, has_digits, wc
from judges import CRITERIA, DIFFICULTY, JUDGES

SKIPPED = "(skipped)"

# ----------------------------------------------------------------------------
# Question banks. {name} is replaced with the project name.
# ----------------------------------------------------------------------------
BANK = {
    "tech": [
        "Walk me through exactly what happens, step by step, from the moment a user opens {name} to the moment they get value.",
        "What is the hardest technical problem in {name}, and what happens when that part fails?",
        "Why did you choose this tech stack, and what would you replace first if usage grew 100 times?",
        "What data does {name} depend on, where does it come from, and what happens if that data is wrong or missing?",
        "What have you actually built so far, and what is still only on the slides?",
        "How do you test that {name} gives correct results before a real user relies on it?",
        "How could {name} be misused, and what stops that from happening?",
        "Whose data does {name} store, and how do you protect their privacy?",
    ],
    "biz": [
        "Who pays for {name}, how much, and why would they pay instead of using what they have today?",
        "What does it cost you to serve one user, and when do you break even?",
        "How will you get your first 1,000 users without a big marketing budget?",
        "Who is your biggest competitor, including 'doing nothing', and why would users switch?",
        "If a bigger company copies this in three months, what protects you?",
        "What is the one number you would track every week to know {name} is working?",
        "If I gave you 5 lakh rupees today, what would you do with it in the next 90 days?",
        "Which customer segment do you start with, and why that one first?",
    ],
    "impact": [
        "Who exactly is helped by {name}, and how will you know their life got measurably better?",
        "Have you spoken to a real person with this problem? What did they say that surprised you?",
        "Who could be left out or harmed by {name}: people without smartphones, language barriers, low literacy?",
        "How does {name} work for someone who speaks only Kannada or has a slow internet connection?",
        "How big is this problem in numbers: how many people, how often, and at what cost?",
        "What changes in the world if {name} succeeds at scale in five years?",
        "How will you keep {name} affordable and accessible for the people who need it most?",
        "What would make you shut {name} down because it was causing harm?",
    ],
    "skeptic": [
        "Convince me that {name} is a real product and not just a feature of something that already exists.",
        "Give me one reason {name} will fail. Why will that not happen to you?",
        "Is this a problem people truly care about, or one that only looks big on a slide?",
        "Why would anyone change their habit for {name}? What is the switching cost?",
        "Strip away the technology buzzwords. What is the core insight behind {name}?",
        "Your team is students and the deadline is tight. What do you cut first, and what is non-negotiable?",
        "What is the weakest part of your pitch? Be honest.",
        "I have seen ten teams build something like this. What is your answer?",
    ],
}

# A gap in the written pitch -> (judge who asks, question)
GAP_QUESTIONS = {
    "numbers": ("impact", "You did not give me a single number. How many people face this problem, and what does it cost them?"),
    "users": ("biz", "You described your users very broadly. Name the one specific person you build {name} for first."),
    "diff": ("skeptic", "What do people use today instead of {name}, and why is {name} clearly better than that?"),
    "biz": ("biz", "I did not hear how {name} makes money or sustains itself. How does it?"),
    "proof": ("tech", "What proof do you have that {name} works: a prototype, a test, a survey or a pilot?"),
    "tech": ("tech", "You barely mentioned how {name} is built. What is under the hood?"),
}

REACTIONS = {
    "tech": {
        "low": ["That answer stayed on the surface. I need the mechanism, not the slogan.", "I am not convinced you have built the hard part yet."],
        "mid": ["Reasonable direction, but I want more precision on how it behaves under stress.", "Okay, that is partly clear. The details are still thin."],
        "high": ["Good. That tells me you have actually thought about how this runs.", "That is a convincing technical answer. Nicely structured."],
    },
    "biz": {
        "low": ["I did not hear a customer, a price or a number. That worries me.", "That is a hope, not a business model."],
        "mid": ["There is a business hiding in there, but you have not quantified it yet.", "Plausible. Now put numbers on it."],
        "high": ["Now that is an answer an investor can work with.", "Clear customer, clear logic. I like it."],
    },
    "impact": {
        "low": ["I hear good intentions but no evidence of real users.", "Who exactly benefits? I could not tell from that."],
        "mid": ["The heart is right. I would like to see more proof from real people.", "Getting there. Measure it so we know it works."],
        "high": ["That shows you understand the people you are serving.", "Strong. Specific, human and measurable."],
    },
    "skeptic": {
        "low": ["That did not change my doubt at all.", "You dodged the question. Try again next time."],
        "mid": ["Hmm. You scratched the surface of my doubt, not the core.", "Partly convincing. I still see a gap."],
        "high": ["Fine, I am impressed. That is a real answer.", "You defended that well. I have fewer doubts now."],
    },
}

HINTS = {
    "tech": "Structure it as: 1) the flow in 3 short steps, 2) the riskiest part, 3) how you handle it when it fails. Mention your actual tools.",
    "biz": "Name the customer, the price or revenue source, and one number (cost per user, expected users, or break-even). Then say why they would pay.",
    "impact": "Name a real person who benefits, give one number for the size of the problem, and say how you will measure success.",
    "skeptic": "Admit the real risk first, then show why it is manageable. Use one concrete example or piece of evidence.",
}

FALLBACK_QUESTION = "If you had one more week to improve {name}, what would you change first, and why?"


def _rng(game, salt=0):
    seed = f"{game.get('pitch', {}).get('name', '')}|{len(game.get('turns', []))}|{salt}"
    return random.Random(zlib.crc32(seed.encode()))


def _asked(game):
    qs = {t["question"] for t in game.get("turns", [])}
    pending = game.get("pending")
    if pending:
        qs.add(pending["question"])
    return qs


def pick_question(game, judge_key: str) -> str:
    name = game["pitch"].get("name", "your project") or "your project"
    asked = _asked(game)
    gaps = game.get("analysis", {}).get("gaps", [])
    # 1) a question that targets a real gap in THEIR pitch, if this judge owns it
    for gap in gaps:
        owner, text = GAP_QUESTIONS.get(gap, (None, None))
        if owner == judge_key:
            q = text.format(name=name)
            if q not in asked:
                return q
    # 2) otherwise something fresh from this judge's bank
    options = [q.format(name=name) for q in BANK[judge_key] if q.format(name=name) not in asked]
    if options:
        return _rng(game).choice(options)
    return FALLBACK_QUESTION.format(name=name)


def band(score: float) -> str:
    return "low" if score < 4 else ("mid" if score < 7 else "high")


def reaction(game, judge_key: str, score: float) -> str:
    return _rng(game, 7).choice(REACTIONS[judge_key][band(score)])


def hint(judge_key: str) -> str:
    return HINTS[judge_key]


def _content_words(text: str) -> set:
    stop = {"the", "and", "for", "that", "this", "with", "what", "how", "why", "who", "are", "you", "your", "from", "will", "would", "have", "has", "not", "can", "does", "did", "its", "was", "but", "about", "they", "them", "then", "into", "out", "one", "than", "any"}
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower()) if w not in stop}


def score_answer(game, question: str, answer: str) -> dict:
    """Heuristic answer scoring: length, specificity, reasoning, relevance, hedging, buzzwords."""
    offset = DIFFICULTY[game.get("difficulty", "Tough")]["offset"]
    if answer.strip() == SKIPPED or wc(answer) == 0:
        return {
            "score": 0,
            "feedback": "You skipped this question, so the judges had nothing to score.",
            "tip": "Even an honest partial answer scores higher than silence. Say what you know and what you would test.",
        }
    n = wc(answer)
    low = answer.lower()
    pts = 2.0
    notes = []
    if n < 10:
        pts += 0
        notes.append("far too short")
    elif n < 25:
        pts += 1
        notes.append("a bit short")
    elif n <= 160:
        pts += 3
    else:
        pts += 2
        notes.append("rambling")
    specific = has_digits(answer)
    if specific:
        pts += 1.5
    example = bool(re.search(r"\b(for example|for instance|such as|e\.g\.|like when|e\.g)\b", low))
    if example:
        pts += 1
    reasoning = bool(re.search(r"\b(because|so that|therefore|which means|as a result|since)\b", low))
    if reasoning:
        pts += 1
    q_words = _content_words(question)
    overlap = len(q_words & _content_words(answer)) / max(1, len(q_words))
    shared = len(q_words & _content_words(answer))
    relevant = overlap >= 0.06 or shared >= 2
    if relevant:
        pts += 1
    hedges = count_terms(answer, HEDGES)
    if len(hedges) >= 2:
        pts -= 1
    buzz = count_terms(answer, BUZZWORDS)
    if len(buzz) >= 1:
        pts -= 1
    score = max(0, min(10, round(pts + offset)))

    if n < 10:
        feedback = "Too short to convince a panel; there is nothing for the judges to evaluate."
    elif score >= 7:
        feedback = "Specific, well reasoned and convincing for this question."
    elif shared == 0 and n >= 10:
        feedback = "The answer drifted away from what was asked. Answer the exact question first."
    elif len(hedges) >= 2:
        feedback = "Relevant, but hedging words made you sound unsure."
    else:
        feedback = "On topic, but it needs more evidence to be convincing."

    if not specific:
        tip = "Add one concrete number (users, cost, time saved) to back up your claim."
    elif not reasoning:
        tip = "Explain WHY: use 'because' or 'which means' to link your claim to a result."
    elif not example:
        tip = "Add a short real example, such as 'for example, when a student tried it...'."
    elif hedges:
        tip = "Replace 'I think / maybe' with confident statements you can back up."
    elif buzz:
        tip = "Swap buzzwords (" + ", ".join(buzz[:2]) + ") for a concrete fact."
    else:
        tip = "Good base. Now compress it into three sentences: claim, evidence, result."
    return {"score": score, "feedback": feedback, "tip": tip}


# ----------------------------------------------------------------------------
# Final report
# ----------------------------------------------------------------------------
def _avg(values, default):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else default


def _by_judge(turns):
    out = {}
    for t in turns:
        out.setdefault(t["judge"], []).append(t["score"])
    return out


def elevator_pitch(game) -> str:
    f = game["pitch"]
    name = f.get("name", "Our project")
    users = (f.get("users") or "people").strip().rstrip(".")
    problem = (f.get("problem") or "").strip()
    first_problem = re.split(r"(?<=[.!?])\s+", problem)[0] if problem else "A real problem is going unsolved."
    solution = (f.get("solution") or f.get("one_liner") or "").strip()
    first_solution = re.split(r"(?<=[.!?])\s+", solution)[0] if solution else f"{name} solves it."
    diff = (f.get("diff") or "").strip()
    biz = (f.get("biz") or "").strip()
    proof = (f.get("proof") or "").strip()
    parts = [
        f"For {users[0].lower() + users[1:] if users else 'our users'}, {first_problem[0].lower() + first_problem[1:] if first_problem else ''}".strip(),
        f"{name} fixes this. {first_solution}",
    ]
    if diff:
        parts.append(diff)
    if proof:
        parts.append(f"Proof so far: {proof}")
    else:
        parts.append("Proof so far: [add your prototype, test or survey result here].")
    if biz:
        parts.append(f"How it sustains itself: {biz}")
    else:
        parts.append("How it sustains itself: [add who pays or funds it].")
    if not game.get("analysis", {}).get("has_numbers"):
        parts.append("[Add one number that shows the size of the problem.]")
    return " ".join(p if p.endswith((".", "]", "!", "?")) else p + "." for p in parts)


def final_report(game) -> dict:
    a = game["analysis"]
    ok = {c["key"]: c["ok"] for c in a["checks"]}
    turns = game.get("turns", [])
    per_judge = _by_judge(turns)
    all_avg = _avg([t["score"] for t in turns], 5.0)

    base = {
        "problem": 3 + 3 * ok["problem"] + 2 * ok["numbers"] + 2 * ok["users"],
        "innovation": 3 + 3 * ok["diff"] + 2 * ok["solution"] + 1 * ok["tech"] + (1 if not a["buzzwords"] else 0),
        "feasibility": 3 + 3 * ok["tech"] + 3 * ok["proof"] + 1 * ok["solution"],
        "impact": 3 + 3 * ok["users"] + 2 * ok["numbers"] + 2 * ok["problem"],
        "business": 2 + 4 * ok["biz"] + 2 * ok["users"] + 2 * ok["diff"],
        "communication": a["score"] / 10,
    }
    crit_judges = {
        "problem": ["skeptic", "impact"],
        "innovation": ["skeptic"],
        "feasibility": ["tech"],
        "impact": ["impact"],
        "business": ["biz"],
        "communication": list(JUDGES.keys()),
    }
    scores = {}
    for key, _, _ in CRITERIA:
        pool = []
        for jk in crit_judges[key]:
            pool += per_judge.get(jk, [])
        performance = _avg(pool, all_avg)
        scores[key] = round(max(0.0, min(10.0, 0.5 * base[key] + 0.5 * performance)), 1)

    overall = sum(scores.values()) / len(scores) * 10
    if overall >= 80:
        verdict = "The panel would send you to the finals. Polish the small gaps and you are ready."
    elif overall >= 65:
        verdict = "A strong contender. A few sharper answers and real numbers would push you into the top group."
    elif overall >= 50:
        verdict = "A promising idea that is not yet convincing. Fix the weak spots below and pitch again."
    else:
        verdict = "The idea has potential but the pitch is not ready. Work on clarity, evidence and numbers."

    strengths, weaknesses = [], []
    for c in a["checks"]:
        if c["ok"] and len(strengths) < 3:
            strengths.append(c["label"] + " is covered in your written pitch.")
    if turns:
        best = max(turns, key=lambda t: t["score"])
        worst = min(turns, key=lambda t: t["score"])
        if best["score"] >= 6:
            strengths.append(f"Your answer to {JUDGES[best['judge']]['short']} judge scored {best['score']}/10.")
        if worst["score"] <= 5:
            weaknesses.append(f"Your answer to the {JUDGES[worst['judge']]['short']} judge scored only {worst['score']}/10: {worst['tip']}")
    for c in a["checks"]:
        if not c["ok"] and len(weaknesses) < 3:
            weaknesses.append(f"{c['label']}: {c['tip']}")
    if a["buzzwords"] and len(weaknesses) < 3:
        weaknesses.append("Buzzwords in your pitch (" + ", ".join(a["buzzwords"][:3]) + ") weaken trust.")
    strengths = (strengths or ["You showed up and defended your idea, which is half the battle."])[:3]
    weaknesses = (weaknesses or ["No major weaknesses found; push further on evidence and numbers."])[:3]

    asked = _asked(game)
    name = game["pitch"].get("name", "your project")
    prepare = []
    for jk in game.get("judges", list(JUDGES)):
        for q in BANK[jk]:
            q = q.format(name=name)
            if q not in asked and len(prepare) < 5:
                prepare.append(f"({JUDGES[jk]['short']}) {q}")
                break
    for jk in BANK:
        for q in BANK[jk]:
            q = q.format(name=name)
            if len(prepare) < 5 and not any(q in p for p in prepare) and q not in asked:
                prepare.append(f"({JUDGES[jk]['short']}) {q}")

    comments = {}
    for jk in game.get("judges", []):
        scores_j = per_judge.get(jk)
        if scores_j:
            avg = _avg(scores_j, 5)
            comments[jk] = REACTIONS[jk][band(avg)][0]
        else:
            comments[jk] = "No answers to judge yet."

    return {
        "scores": scores,
        "verdict_line": verdict,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "elevator_pitch": elevator_pitch(game),
        "prepare_questions": prepare[:5],
        "panel_comments": comments,
    }
