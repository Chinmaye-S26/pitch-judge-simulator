"""Pitch Judge Simulator - main Streamlit app.

Run:  streamlit run app.py
"""
import re
import time
from datetime import datetime

import pandas as pd
import streamlit as st

import brain
import storage
import ui
from analyzer import analyze, assemble_pitch, wc
from config import default_provider, env_key
from judges import CRITERIA, DIFFICULTY, DOMAINS, JUDGES, JUDGE_ORDER
from llm import PROVIDER_LABELS, test_connection
from offline import SKIPPED
from samples import SAMPLES

st.set_page_config(page_title="Pitch Judge Simulator", page_icon="🎤", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

ss = st.session_state
FIELDS = ["name", "domain", "one_liner", "problem", "solution", "users", "diff", "biz", "tech", "proof"]
PAGES = ["🎤 Pitch Room", "📈 My Progress", "🧠 How it works"]


# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
def init_state():
    ss.setdefault("stage", "setup")
    ss.setdefault("game", None)
    ss.setdefault("fields", {})
    if "ai_provider" not in ss:
        ss["ai_provider"] = default_provider()


def llm_config() -> dict:
    provider = ss.get("ai_provider", "offline")
    key = (ss.get(f"ai_key_{provider}", "") or "").strip() if provider != "offline" else ""
    model = (ss.get(f"ai_model_{provider}", "") or "").strip() if provider != "offline" else ""
    if provider != "offline" and not key:
        provider = "offline"
    return {"provider": provider, "key": key, "model": model}


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text or "pitch").strip("-").lower() or "pitch"


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
def sidebar() -> str:
    with st.sidebar:
        st.markdown("## 🎤 Pitch Judge")
        page = st.radio("Navigate", PAGES, label_visibility="collapsed", key="page")
        st.divider()
        with st.expander("⚙️ AI engine", expanded=(default_provider() == "offline" and llm_config()["provider"] == "offline")):
            provider = st.selectbox(
                "Engine",
                list(PROVIDER_LABELS),
                format_func=lambda p: PROVIDER_LABELS[p],
                key="ai_provider",
                help="Offline demo needs no key and no internet. Gemini and Groq have free keys.",
            )
            if provider != "offline":
                kkey = f"ai_key_{provider}"
                if kkey not in ss:
                    ss[kkey] = env_key(provider)
                st.text_input("API key", type="password", key=kkey, help="Stays in your browser session. Not saved to disk.")
                st.text_input("Model (optional)", key=f"ai_model_{provider}", placeholder="auto-detect", help="Leave empty to pick the best available model automatically.")
                if st.button("🔌 Test connection", key="test_conn", width="stretch"):
                    with st.spinner("Contacting the AI…"):
                        ok, msg = test_connection(provider, ss.get(kkey, ""), ss.get(f"ai_model_{provider}", ""))
                    (st.success if ok else st.error)(msg)
        cfg = llm_config()
        if cfg["provider"] == "offline":
            st.markdown('<span class="pill warn">🟡 Offline demo engine</span>', unsafe_allow_html=True)
            st.caption("Add a free Gemini key above for real AI judges.")
        else:
            st.markdown(f'<span class="pill good">🟢 Live AI · {PROVIDER_LABELS[cfg["provider"]].split(" (")[0]}</span>', unsafe_allow_html=True)
        ss.setdefault("voice", False)
        st.toggle("🔊 Judges speak the questions", key="voice", help="Uses your browser's text-to-speech. Works best in Chrome.")
        st.divider()
        st.caption("Tip: load a sample pitch first to see the whole flow in 2 minutes.")
    return page


# ----------------------------------------------------------------------------
# Stage 1: setup
# ----------------------------------------------------------------------------
def load_sample(name: str):
    for k, v in SAMPLES[name].items():
        ss["f_" + k] = v


def clear_fields():
    for k in FIELDS:
        ss["f_" + k] = DOMAINS[0] if k == "domain" else ""


def render_setup():
    for k, v in ss["fields"].items():
        ss.setdefault("f_" + k, v)
    ss.setdefault("f_domain", DOMAINS[0])
    for k, v in ss.get("settings", {}).items():
        ss.setdefault(k, v)
    for k in JUDGE_ORDER:
        ss.setdefault(f"s_j_{k}", True)
    ss.setdefault("s_diff", "Tough")
    ss.setdefault("s_nq", 5)
    ss.setdefault("s_time", 60)
    ss.setdefault("s_coach", True)

    ui.stepper(1)
    st.markdown("### Tell the judges about your idea")
    c1, c2, c3 = st.columns([2, 2, 1])
    names = list(SAMPLES)
    c1.button(f"📄 Load sample: {names[0]}", on_click=load_sample, args=(names[0],), width="stretch")
    c2.button(f"📄 Load sample: {names[1]}", on_click=load_sample, args=(names[1],), width="stretch")
    c3.button("🧹 Clear", on_click=clear_fields, width="stretch")

    left, right = st.columns([3, 2], gap="large")
    with left:
        a, b = st.columns([3, 2])
        a.text_input("Project name *", key="f_name", placeholder="e.g. RTI Buddy", max_chars=60)
        b.selectbox("Domain", DOMAINS, key="f_domain")
        st.text_input("One-line pitch", key="f_one_liner", placeholder="What it is, for whom, in one sentence", max_chars=220)
        st.text_area("Problem *", key="f_problem", height=100, max_chars=900,
                     placeholder="Who suffers? How often? What does it cost them? Add a number if you can.")
        st.text_area("Solution *", key="f_solution", height=100, max_chars=900,
                     placeholder="What does your product do, in plain words?")
        a, b = st.columns(2)
        a.text_area("Target users", key="f_users", height=80, max_chars=400, placeholder="One specific group, not 'everyone'")
        b.text_area("What makes it different?", key="f_diff", height=80, max_chars=500, placeholder="What do people use today, and why are you better?")
        a, b = st.columns(2)
        a.text_area("Business model / sustainability", key="f_biz", height=80, max_chars=500, placeholder="Who pays, or how does it sustain itself?")
        b.text_area("Tech stack / how it works", key="f_tech", height=80, max_chars=400, placeholder="Tools, data sources, AI models")
        st.text_area("Proof / traction", key="f_proof", height=70, max_chars=500, placeholder="Prototype, user tests, survey, pilot, numbers")

    with right:
        ui.show('<div class="card"><h4>🎛️ Panel settings</h4><div class="muted">Pick who judges you and how hard they are.</div></div>')
        st.markdown("**Judging panel**")
        jc = st.columns(2)
        sel = []
        for i, k in enumerate(JUDGE_ORDER):
            with jc[i % 2]:
                if st.checkbox(f"{JUDGES[k]['emoji']} {JUDGES[k]['short']}", key=f"s_j_{k}"):
                    sel.append(k)
        st.segmented_control("Difficulty", list(DIFFICULTY), format_func=lambda d: f"{DIFFICULTY[d]['emoji']} {d}", key="s_diff")
        st.segmented_control("Number of questions", [3, 5, 7], key="s_nq")
        st.segmented_control("Time per answer", [30, 60, 90, 120], format_func=lambda s: f"{s}s", key="s_time")
        st.toggle("Live coaching (scores + tips after each answer)", key="s_coach", help="Turn OFF for Exam mode: scores stay hidden until the end.")
        if sel:
            ui.judge_strip(sel)
        else:
            st.warning("Pick at least one judge. All four will be used.")
        ui.show('<div class="card"><h4>💡 How to get a high score</h4><div class="muted">'
                'Name one specific user group, include at least one number, say what people use today, '
                'and avoid buzzwords like "revolutionary" or "AI-powered".</div></div>')

    if st.button("🔍  Run pitch check", type="primary", width="stretch"):
        fields = {k: (ss.get("f_" + k) or "").strip() for k in FIELDS}
        errors = []
        if not fields["name"]:
            errors.append("Project name is required.")
        if wc(fields["problem"]) < 5:
            errors.append("Describe the problem in at least a few words.")
        if wc(fields["solution"]) < 5:
            errors.append("Describe your solution in at least a few words.")
        if errors:
            for e in errors:
                st.error(e)
            return
        judges = [k for k in JUDGE_ORDER if ss.get(f"s_j_{k}")] or list(JUDGE_ORDER)
        ss["settings"] = {k: ss.get(k) for k in ["s_diff", "s_nq", "s_time", "s_coach"] + [f"s_j_{j}" for j in JUDGE_ORDER]}
        ss["fields"] = fields
        ss["game"] = {
            "pitch": fields,
            "pitch_text": assemble_pitch(fields),
            "analysis": analyze(fields),
            "judges": judges,
            "difficulty": ss.get("s_diff") or "Tough",
            "n_questions": ss.get("s_nq") or 5,
            "time_limit": ss.get("s_time") or 60,
            "coaching": bool(ss.get("s_coach", True)),
            "turns": [],
            "pending": None,
            "hints": {},
            "spoken": [],
            "report": None,
            "saved": False,
            "warnings": [],
            "llm": llm_config(),
        }
        ss["stage"] = "preflight"
        st.rerun()


# ----------------------------------------------------------------------------
# Stage 2: pitch check (instant, local)
# ----------------------------------------------------------------------------
def fmt_time(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


def render_preflight():
    g = ss["game"]
    a = g["analysis"]
    ui.stepper(2)
    st.markdown(f"### Pitch check: {g['pitch']['name']}")
    c1, c2 = st.columns([1, 2], gap="large")
    with c1:
        pill = "good" if a["score"] >= 70 else ("warn" if a["score"] >= 45 else "bad")
        ui.show(f'<div class="card" style="text-align:center">{ui.ring(a["score"], 100, 170, "pitch strength")}'
                f'<div style="margin-top:6px"><span class="pill {pill}">{ui.esc(a["label"])}</span></div>'
                f'<div class="muted" style="margin-top:8px">Instant check, done on your computer. No AI used.</div></div>')
    with c2:
        s1, s2, s3, s4 = st.columns(4)
        s1.markdown(ui.H(ui.stat(a["words"], "words")), unsafe_allow_html=True)
        s2.markdown(ui.H(ui.stat(fmt_time(a["speak_seconds"]), "speak time")), unsafe_allow_html=True)
        s3.markdown(ui.H(ui.stat(len(a["buzzwords"]), "buzzwords")), unsafe_allow_html=True)
        s4.markdown(ui.H(ui.stat("Yes" if a["has_numbers"] else "No", "numbers")), unsafe_allow_html=True)
        st.markdown("**What the judges will notice first**")
        for f in a["flags"][:6]:
            icon = {"warn": "⚠️ ", "ok": "✅ ", "info": "ℹ️ "}[f["level"]]
            ui.show(f'<div class="flag {f["level"] if f["level"] != "warn" else ""}">{icon}{ui.esc(f["text"])}</div>')

    st.markdown("**Checklist**")
    cols = st.columns(2)
    for i, c in enumerate(a["checks"]):
        ok = c["ok"]
        with cols[i % 2]:
            ui.show(f'<div class="check {"ok" if ok else "bad"}"><div class="ic">{"✅" if ok else "⚠️"}</div>'
                    f'<div><div class="t">{ui.esc(c["label"])}</div><div class="s">{"Covered" if ok else ui.esc(c["tip"])}</div></div></div>')

    b1, b2 = st.columns([1, 2])
    if b1.button("✏️ Edit my pitch", width="stretch"):
        ss["stage"] = "setup"
        st.rerun()
    if b2.button("🎤  Enter the judging room", type="primary", width="stretch"):
        with st.spinner("The judges are reading your pitch…"):
            g["llm"] = llm_config()
            g.update({"turns": [], "hints": {}, "spoken": [], "warnings": [], "report": None, "saved": False})
            q = brain.first_question(g)
            g["pending"] = {**q, "asked_at": time.time()}
        ss["stage"] = "room"
        st.rerun()


# ----------------------------------------------------------------------------
# Stage 3: judging room
# ----------------------------------------------------------------------------
def finish_game():
    g = ss["game"]
    with st.spinner("The panel is writing the final verdict…"):
        g["report"] = brain.final_report(g)
    g["pending"] = None
    scores = g["report"]["scores"]
    g["overall"] = int(round(sum(scores.values()) / len(scores) * 10))
    if not g["saved"]:
        answered = [t["score"] for t in g["turns"]]
        storage.save_session({
            "ts": datetime.now().isoformat(timespec="seconds"),
            "project": g["pitch"]["name"],
            "domain": g["pitch"].get("domain", ""),
            "overall": g["overall"],
            "scores": scores,
            "difficulty": g["difficulty"],
            "questions": len(g["turns"]),
            "avg_answer": round(sum(answered) / len(answered), 1) if answered else 0,
            "pitch_strength": g["analysis"]["score"],
            "engine": brain.mode_label(g),
        })
        g["saved"] = True
    ss["stage"] = "report"


def submit_answer(answer: str):
    g = ss["game"]
    p = g["pending"]
    elapsed = time.time() - p["asked_at"]
    with st.spinner("The judges are conferring…"):
        res = brain.evaluate_and_ask(g, p, answer, elapsed)
    g["turns"].append({
        "judge": p["judge"], "question": p["question"], "answer": answer, "seconds": round(elapsed),
        "reaction": res["reaction"], "score": res["score"], "feedback": res["feedback"], "tip": res["tip"],
        "over_time": elapsed > g["time_limit"],
    })
    if len(g["turns"]) >= g["n_questions"]:
        finish_game()
    else:
        g["pending"] = {"judge": res["next_judge"], "question": res["next_question"], "asked_at": time.time()}
    st.rerun()


def show_warnings(g):
    if g.get("warnings"):
        st.warning("\n\n".join(g["warnings"][-2:]))


def render_room():
    g = ss["game"]
    p = g["pending"]
    idx, n = len(g["turns"]), g["n_questions"]
    ui.stepper(3)
    ui.judge_strip(g["judges"], active=p["judge"])

    m1, m2 = st.columns(2)
    with m1:
        ui.meter(f"Question {idx + 1} of {n}", idx, n, f"{idx} answered")
    with m2:
        if g["coaching"] and g["turns"]:
            avg = sum(t["score"] for t in g["turns"]) / len(g["turns"])
            ui.meter("Panel confidence", avg, 10, f"{avg:.1f} / 10")
        else:
            ui.meter("Panel confidence", 0, 10, "hidden in Exam mode" if not g["coaching"] else "starts after your first answer")
    show_warnings(g)

    with st.expander("📄 Your pitch (for reference)"):
        st.text(g["pitch_text"])

    history = []
    for t in g["turns"]:
        history.append(ui.judge_bubble(t["judge"], t["question"]))
        history.append(ui.me_bubble(t["answer"], t["seconds"]))
        history.append(ui.reaction_block(t["judge"], t, g["coaching"]))
    history.append(ui.judge_bubble(p["judge"], p["question"]))
    ui.show("".join(history))

    remaining = g["time_limit"] - (time.time() - p["asked_at"])
    first_view = idx not in g["spoken"]
    ui.timer_and_voice(remaining, g["time_limit"], p["question"], bool(ss.get("voice")), uid=str(idx), autoplay=bool(ss.get("voice")) and first_view)
    if first_view:
        g["spoken"].append(idx)

    if idx in g["hints"]:
        st.info(f"💡 **Hint:** {g['hints'][idx]}")

    b1, b2, b3 = st.columns(3)
    if b1.button("💡 Hint", key=f"hint_{idx}", disabled=idx in g["hints"], width="stretch"):
        with st.spinner("Your coach is thinking…"):
            g["hints"][idx] = brain.hint(g, p)
        st.rerun()
    if b2.button("⏭️ Skip question", key=f"skip_{idx}", width="stretch"):
        submit_answer(SKIPPED)
    if b3.button("🏁 End and get verdict", key=f"end_{idx}", width="stretch"):
        if not g["turns"]:
            st.warning("Answer at least one question first.")
        else:
            finish_game()
            st.rerun()

    answer = st.chat_input("Type your answer, as if you were speaking to the judges…")
    if answer and answer.strip():
        submit_answer(answer.strip())


# ----------------------------------------------------------------------------
# Stage 4: final verdict
# ----------------------------------------------------------------------------
def verdict_title(overall: int):
    if overall >= 80:
        return "🏆 Finals-ready"
    if overall >= 65:
        return "🔥 Strong contender"
    if overall >= 50:
        return "🛠️ Promising, needs polish"
    return "🌱 Needs more practice"


def build_markdown(g) -> str:
    r = g["report"]
    lines = [f"# Pitch Judge report: {g['pitch']['name']}", "",
             f"- Overall score: **{g['overall']}/100** ({verdict_title(g['overall'])})",
             f"- Difficulty: {g['difficulty']} | Questions answered: {len(g['turns'])} | Engine: {brain.mode_label(g)}",
             f"- Pitch strength (local check): {g['analysis']['score']}/100", "",
             f"> {r['verdict_line']}", "", "## Scores", ""]
    for key, label, _ in CRITERIA:
        lines.append(f"- {label}: {r['scores'][key]}/10")
    lines += ["", "## Strengths", ""] + [f"- {s}" for s in r["strengths"]]
    lines += ["", "## Weaknesses to fix", ""] + [f"- {s}" for s in r["weaknesses"]]
    lines += ["", "## Improved 60-second pitch", "", r["elevator_pitch"], "", "## Questions to prepare for", ""]
    lines += [f"- {q}" for q in r["prepare_questions"]]
    lines += ["", "## Q&A transcript", ""]
    for i, t in enumerate(g["turns"], 1):
        j = JUDGES[t["judge"]]
        lines += [f"**Q{i} ({j['name']}, {j['short']}):** {t['question']}", "", f"**Your answer ({t['seconds']}s):** {t['answer']}", "",
                  f"Score: {t['score']}/10. {t['feedback']} Tip: {t['tip']}", ""]
    return "\n".join(lines)


def render_report():
    g = ss["game"]
    r = g["report"]
    overall = g["overall"]
    ui.stepper(5)
    show_warnings(g)
    ui.show(f'<div class="verdict" style="display:flex;gap:24px;align-items:center;flex-wrap:wrap">'
            f'<div>{ui.ring(overall, 100, 160, "overall")}</div>'
            f'<div style="flex:1;min-width:240px"><span class="pill">{ui.esc(g["pitch"]["name"])}</span>'
            f'<span class="pill">{DIFFICULTY[g["difficulty"]]["emoji"]} {ui.esc(g["difficulty"])}</span>'
            f'<span class="pill">{ui.esc(brain.mode_label(g))}</span>'
            f'<h2>{verdict_title(overall)}</h2><p>{ui.esc(r["verdict_line"])}</p></div></div>')

    c1, c2 = st.columns([1, 1], gap="large")
    with c1:
        ui.show(f'<div class="card"><h4>📊 Score breakdown</h4>{ui.radar(r["scores"])}</div>')
    with c2:
        rows = []
        for key, label, _ in CRITERIA:
            v = r["scores"][key]
            rows.append(f'<div style="margin-bottom:11px"><div class="meter-row"><span>{label}</span><b style="color:#fff">{v:.1f}/10</b></div>'
                        f'<div class="meter"><i style="width:{v * 10:.0f}%"></i></div></div>')
        ui.show('<div class="card"><h4>🎯 By criterion</h4>' + "".join(rows) + "</div>")

    pc = r.get("panel_comments", {})
    if pc:
        cells = "".join(f'<div style="flex:1 1 46%;min-width:260px">{ui.judge_bubble(k, v).replace("max-width", "max-width")}</div>' for k, v in pc.items() if k in JUDGES and v)
        ui.show('<div class="card"><h4>🗣️ Panel comments</h4><div style="display:flex;flex-wrap:wrap;gap:0 14px">' + cells + "</div></div>")

    c1, c2 = st.columns(2, gap="large")
    with c1:
        ui.show('<div class="card"><h4>💪 Strengths</h4>' + "".join(f'<div class="li g">{ui.esc(s)}</div>' for s in r["strengths"]) + "</div>")
    with c2:
        ui.show('<div class="card"><h4>🔧 Fix these first</h4>' + "".join(f'<div class="li w">{ui.esc(s)}</div>' for s in r["weaknesses"]) + "</div>")

    ep = r["elevator_pitch"]
    ui.show(f'<div class="card"><h4>✨ Your improved 60-second pitch</h4><div class="pitchbox">{ui.esc(ep)}</div>'
            f'<div class="muted" style="margin-top:8px">{wc(ep)} words, about {fmt_time(int(wc(ep) / 130 * 60))} to say aloud. '
            f'Fill any [brackets] with your real facts.</div></div>')
    ui.show('<div class="card"><h4>🎯 Prepare for these questions next</h4>'
            + "".join(f'<div class="li q">{ui.esc(q)}</div>' for q in r["prepare_questions"]) + "</div>")

    st.markdown("#### 🧾 Question-by-question review")
    for i, t in enumerate(g["turns"], 1):
        j = JUDGES[t["judge"]]
        flag = " ⏰ over time" if t.get("over_time") else ""
        with st.expander(f"Q{i} · {j['emoji']} {j['short']} · {t['score']}/10{flag}"):
            ui.show(ui.judge_bubble(t["judge"], t["question"]) + ui.me_bubble(t["answer"], t["seconds"]) + ui.reaction_block(t["judge"], t, True))

    a1, a2, a3 = st.columns(3)
    a1.download_button("⬇️ Download report (.md)", data=build_markdown(g), file_name=f"pitch-report-{slug(g['pitch']['name'])}.md",
                       mime="text/markdown", width="stretch")
    if a2.button("🔁 Improve pitch and try again", type="primary", width="stretch"):
        ss["stage"] = "setup"
        st.rerun()
    if a3.button("🆕 Start a new pitch", width="stretch"):
        clear_fields()
        ss["fields"] = {}
        ss["game"] = None
        ss["stage"] = "setup"
        st.rerun()


# ----------------------------------------------------------------------------
# Progress page
# ----------------------------------------------------------------------------
def render_progress():
    ui.hero()
    st.markdown("### 📈 Your progress")
    sessions = storage.load_sessions()
    if not sessions:
        ui.show('<div class="card"><h4>No practice sessions yet</h4><div class="muted">Finish one pitch in the Pitch Room and your score history will appear here.</div></div>')
        return
    scores = [s["overall"] for s in sessions]
    first, last, best = scores[0], scores[-1], max(scores)
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(ui.H(ui.stat(len(sessions), "practice runs")), unsafe_allow_html=True)
    c2.markdown(ui.H(ui.stat(best, "best score")), unsafe_allow_html=True)
    c3.markdown(ui.H(ui.stat(last, "latest score")), unsafe_allow_html=True)
    delta = last - first
    c4.markdown(ui.H(ui.stat(f"{delta:+d}", "change since first")), unsafe_allow_html=True)

    st.markdown("**Overall score over time**")
    st.line_chart(pd.DataFrame({"Overall score": scores}, index=[f"#{i + 1}" for i in range(len(scores))]), height=250)

    avgs = {label: sum(s["scores"].get(key, 0) for s in sessions) / len(sessions) for key, label, _ in CRITERIA}
    weakest = min(avgs, key=avgs.get)
    st.markdown("**Average by criterion**")
    st.bar_chart(pd.DataFrame({"Score (out of 10)": avgs}), height=250)
    ui.show(f'<div class="flag info">Your weakest area across all runs is <b>{ui.esc(weakest)}</b>. Practise that one next.</div>')

    table = pd.DataFrame([{"When": s["ts"].replace("T", " "), "Project": s["project"], "Score": s["overall"], "Difficulty": s["difficulty"],
                           "Questions": s["questions"], "Engine": s.get("engine", "")} for s in reversed(sessions)])
    st.dataframe(table, hide_index=True, width="stretch")
    with st.expander("Danger zone"):
        if st.checkbox("Yes, delete my whole history"):
            if st.button("🗑️ Delete history"):
                storage.clear_sessions()
                st.rerun()


# ----------------------------------------------------------------------------
# About page (also useful when explaining the project to your teacher)
# ----------------------------------------------------------------------------
def render_about():
    ui.hero()
    st.markdown("### 🧠 How it works")
    ui.show("""<div class="panel">
    <div class="jcard on" style="--c:#7c5cff"><div class="av">1</div><div><div class="nm">Pitch form</div><div class="rl">10 structured fields</div></div></div>
    <div class="jcard on" style="--c:#22d3ee"><div class="av">2</div><div><div class="nm">Pitch check</div><div class="rl">Rule-based, instant</div></div></div>
    <div class="jcard on" style="--c:#fbbf24"><div class="av">3</div><div><div class="nm">Judge engine</div><div class="rl">LLM personas + JSON</div></div></div>
    <div class="jcard on" style="--c:#34d399"><div class="av">4</div><div><div class="nm">Live scoring</div><div class="rl">Rubric + coaching</div></div></div>
    <div class="jcard on" style="--c:#f472b6"><div class="av">5</div><div><div class="nm">Verdict</div><div class="rl">Radar, rewrite, history</div></div></div></div>""")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        ui.show("""<div class="card"><h4>🧩 AI concepts used</h4>
        <div class="li g"><b>Persona prompting:</b> each judge has a name, focus area and speaking style.</div>
        <div class="li g"><b>Structured output:</b> the model must reply in JSON, which is parsed and validated.</div>
        <div class="li g"><b>Conversation memory:</b> the full transcript is sent every turn, so questions never repeat.</div>
        <div class="li g"><b>Rubric-based scoring:</b> relevance, specificity, honesty, structure and conviction, with difficulty calibration.</div>
        <div class="li g"><b>Prompt-injection guard:</b> the student's text is treated as data, never as instructions.</div>
        <div class="li g"><b>Graceful fallback:</b> if the AI fails, an offline rule-based engine takes over so the demo never breaks.</div></div>""")
    with c2:
        ui.show("""<div class="card"><h4>🛠️ Tech stack</h4>
        <div class="li q"><b>Python + Streamlit</b> for the app and UI</div>
        <div class="li q"><b>Google Gemini / Groq / Claude</b> through plain REST calls (swappable)</div>
        <div class="li q"><b>Offline engine:</b> question banks plus keyword, length and specificity signals</div>
        <div class="li q"><b>Local analyzer:</b> regex and rule checks for buzzwords, hedging, numbers and missing sections</div>
        <div class="li q"><b>SVG, HTML and CSS</b> for the radar chart, score ring and judge chat</div>
        <div class="li q"><b>JSON file</b> to store your progress history</div></div>
        <div class="card"><h4>🚧 Limitations and future scope</h4>
        <div class="li w">Scores come from an AI and are coaching guidance, not a prediction of real results.</div>
        <div class="li w">Voice input (speech-to-text) and video presence analysis could be added next.</div>
        <div class="li w">Judge personas could be trained per hackathon theme with past winning pitches.</div></div>""")


# ----------------------------------------------------------------------------
# Router
# ----------------------------------------------------------------------------
init_state()
page = sidebar()

if page == PAGES[1]:
    render_progress()
elif page == PAGES[2]:
    render_about()
else:
    ui.hero()
    stage = ss["stage"]
    if stage in ("preflight", "room", "report") and not ss.get("game"):
        ss["stage"] = stage = "setup"
    {"setup": render_setup, "preflight": render_preflight, "room": render_room, "report": render_report}[stage]()
