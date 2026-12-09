"""Pitch Check: a fast, local (no AI needed) analysis of the written pitch.

It looks for the things real judges look for: a clear problem, named users,
a differentiator, a business model, proof, and hard numbers - and it flags
buzzwords and hedging. Runs instantly and never fails.
"""
import re

BUZZWORDS = [
    "revolutionary", "revolutionize", "disruptive", "cutting-edge", "cutting edge",
    "game-changer", "game changer", "synergy", "next-gen", "next generation",
    "world-class", "best-in-class", "seamless", "holistic", "paradigm",
    "state-of-the-art", "innovative solution", "ai-powered", "unique solution",
    "one-stop", "all-in-one", "leverage", "ecosystem", "end-to-end",
]

HEDGES = [
    "maybe", "i think", "i guess", "kind of", "sort of", "probably", "hopefully",
    "might be", "i feel", "not sure", "basically", "somewhat", "perhaps",
]

PROOF_WORDS = [
    "prototype", "pilot", "tested", "survey", "interview", "interviews", "users",
    "demo", "beta", "deployed", "built", "working", "validated", "feedback",
]


def wc(text: str) -> int:
    return len(re.findall(r"[\w'’]+", text or ""))


def count_terms(text: str, terms) -> list:
    low = (text or "").lower()
    found = []
    for term in terms:
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", low):
            found.append(term)
    return found


def has_digits(text: str) -> bool:
    return bool(re.search(r"\d", text or ""))


def assemble_pitch(f: dict) -> str:
    """Turn the form fields into one pitch text that the judges (AI) read."""
    parts = []
    head = f.get("name", "").strip()
    if f.get("one_liner", "").strip():
        head += " - " + f["one_liner"].strip()
    parts.append(head)
    for label, key in [
        ("Domain", "domain"),
        ("Problem", "problem"),
        ("Solution", "solution"),
        ("Target users", "users"),
        ("What makes it different", "diff"),
        ("Business model / sustainability", "biz"),
        ("Tech / how it works", "tech"),
        ("Proof / traction", "proof"),
    ]:
        value = (f.get(key) or "").strip()
        if value:
            parts.append(f"{label}: {value}")
    return "\n".join(parts)


def analyze(f: dict) -> dict:
    text = assemble_pitch(f)
    total_words = wc(text)
    users = (f.get("users") or "").lower()

    checks = [
        {
            "key": "problem",
            "label": "Clear problem statement",
            "ok": wc(f.get("problem")) >= 10,
            "tip": "Say who suffers, how often, and what it costs them - in 2 sentences.",
        },
        {
            "key": "solution",
            "label": "Specific solution",
            "ok": wc(f.get("solution")) >= 10,
            "tip": "Explain what your product does in plain words a stranger would understand.",
        },
        {
            "key": "users",
            "label": "Specific target users",
            "ok": wc(f.get("users")) >= 3 and not re.search(r"\b(everyone|everybody|all people|anyone)\b", users),
            "tip": "Name one specific group (e.g. 'first-year hostel students in Bengaluru'), not 'everyone'.",
        },
        {
            "key": "diff",
            "label": "Differentiator vs. alternatives",
            "ok": wc(f.get("diff")) >= 8 and not re.search(r"\b(unique|innovative|cutting-edge)\b", (f.get("diff") or "").lower()) or wc(f.get("diff")) >= 14,
            "tip": "Say what people use today and exactly why you are better - not just 'it is unique'.",
        },
        {
            "key": "biz",
            "label": "Business model / sustainability",
            "ok": wc(f.get("biz")) >= 6 and not re.search(r"\b(maybe|something|later)\b", (f.get("biz") or "").lower()),
            "tip": "Say who pays, how much, or how the project sustains itself.",
        },
        {
            "key": "tech",
            "label": "Tech stack / how it works",
            "ok": wc(f.get("tech")) >= 3,
            "tip": "Name the actual tools and the data your project depends on.",
        },
        {
            "key": "proof",
            "label": "Proof or traction",
            "ok": bool((f.get("proof") or "").strip())
            and (has_digits(f.get("proof")) or bool(count_terms(f.get("proof"), PROOF_WORDS))),
            "tip": "Add a prototype, a test with real users, a survey result, or a pilot.",
        },
        {
            "key": "numbers",
            "label": "Hard numbers in problem/solution",
            "ok": has_digits((f.get("problem") or "") + " " + (f.get("solution") or "") + " " + (f.get("proof") or "")),
            "tip": "Add one number: how many people, how much money, how many minutes lost.",
        },
    ]

    buzz = count_terms(text, BUZZWORDS)
    hedges = count_terms(text, HEDGES)
    sentences = [s for s in re.split(r"[.!?\n]+", text) if wc(s) > 0]
    avg_sentence = round(sum(wc(s) for s in sentences) / max(1, len(sentences)), 1)

    score = 9 * sum(1 for c in checks if c["ok"])  # max 72
    if 90 <= total_words <= 300:
        score += 14
    elif 50 <= total_words < 90 or 300 < total_words <= 450:
        score += 8
    else:
        score += 3
    one_liner_words = wc(f.get("one_liner"))
    if 3 <= one_liner_words <= 25:
        score += 6
    if avg_sentence <= 26:
        score += 8
    score -= min(10, 3 * len(buzz))
    score -= min(6, 2 * len(hedges))
    score = max(0, min(100, int(score)))

    if score >= 80:
        label = "Judge-ready"
    elif score >= 60:
        label = "Solid draft"
    elif score >= 40:
        label = "Needs sharpening"
    else:
        label = "Too thin"

    flags = []
    for c in checks:
        if not c["ok"]:
            flags.append({"level": "warn", "text": f"{c['label']}: {c['tip']}"})
    if buzz:
        flags.append({
            "level": "warn",
            "text": "Buzzwords spotted (" + ", ".join(buzz[:5]) + "). Judges hear these all day - replace each with a concrete fact.",
        })
    if hedges:
        flags.append({
            "level": "warn",
            "text": "Hedging words (" + ", ".join(hedges[:4]) + ") make you sound unsure. Speak with conviction.",
        })
    if total_words > 300:
        flags.append({"level": "info", "text": "Your pitch is long. Aim for 120-250 words so it fits a 60-90 second pitch."})
    if total_words < 50:
        flags.append({"level": "info", "text": "Your pitch is very short. Judges need a bit more detail to ask good questions."})
    if not flags:
        flags.append({"level": "ok", "text": "No major red flags. The panel will go straight to the hard questions."})

    return {
        "checks": checks,
        "score": score,
        "label": label,
        "words": total_words,
        "speak_seconds": int(round(total_words / 130 * 60)),
        "buzzwords": buzz,
        "hedges": hedges,
        "has_numbers": next(c["ok"] for c in checks if c["key"] == "numbers"),
        "avg_sentence": avg_sentence,
        "flags": flags,
        "gaps": [c["key"] for c in checks if not c["ok"]],
    }
