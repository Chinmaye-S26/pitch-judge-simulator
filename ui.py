"""Look & feel: CSS theme plus small HTML builders (bubbles, stepper, radar chart, timer...).

NOTE: Streamlit's markdown breaks HTML blocks at blank lines, so every builder
returns ONE line of HTML (see `H`). All user text goes through `esc`.
"""
import html
import json
import math
import re

import streamlit as st
import streamlit.components.v1 as components

from judges import CRITERIA, JUDGES


def H(s: str) -> str:
    """Collapse a multi-line HTML string into a single line."""
    return re.sub(r">\s+<", "><", re.sub(r"\s*\n\s*", " ", s)).strip()


def esc(text) -> str:
    t = html.escape(str(text or ""), quote=True)
    return t.replace("$", "&#36;").replace("\n", "<br>")


def show(markup: str) -> None:
    st.markdown(H(markup), unsafe_allow_html=True)


CSS = """
<style>
:root{--bg:#0b1020;--panel:#131a2e;--panel2:#1a2340;--line:rgba(148,163,196,.18);--text:#e8ecf8;--muted:#94a3c4;
--primary:#7c5cff;--accent:#22d3ee;--good:#34d399;--warn:#fbbf24;--bad:#f87171;}
.stApp{background:radial-gradient(1100px 560px at 8% -8%,rgba(124,92,255,.20),transparent 60%),
radial-gradient(900px 480px at 100% 0%,rgba(34,211,238,.12),transparent 55%),var(--bg);}
#MainMenu,footer{visibility:hidden;}
.stAppDeployButton,[data-testid="stAppDeployButton"]{display:none;}
.block-container{padding-top:1.2rem;max-width:1180px;}
h1,h2,h3{letter-spacing:-.01em;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f1530,#0b1020);border-right:1px solid var(--line);}

.hero{position:relative;overflow:hidden;padding:26px 30px;border-radius:22px;margin-bottom:14px;
background:linear-gradient(135deg,rgba(124,92,255,.35),rgba(34,211,238,.18));border:1px solid rgba(124,92,255,.45);}
.hero:after{content:"";position:absolute;right:-60px;top:-60px;width:220px;height:220px;border-radius:50%;
background:radial-gradient(circle,rgba(34,211,238,.35),transparent 70%);}
.hero .badge{display:inline-block;font-size:.72rem;font-weight:700;letter-spacing:.14em;padding:4px 10px;border-radius:999px;
background:rgba(255,255,255,.12);color:#dbe4ff;margin-bottom:8px;}
.hero h1{margin:0;font-size:2.15rem;line-height:1.15;color:#fff;}
.hero p{margin:.5rem 0 0;color:#cfd8f5;font-size:1.02rem;max-width:720px;}

.stepper{display:flex;gap:8px;margin:6px 0 18px;flex-wrap:wrap;}
.step{flex:1;min-width:130px;padding:9px 12px;border-radius:12px;background:var(--panel);border:1px solid var(--line);
color:var(--muted);font-size:.86rem;display:flex;align-items:center;gap:8px;}
.step b{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;
background:rgba(148,163,196,.18);color:#cbd5f5;font-size:.76rem;}
.step.done{color:#bdeedb;border-color:rgba(52,211,153,.35);}
.step.done b{background:var(--good);color:#06281c;}
.step.on{color:#fff;border-color:var(--primary);background:linear-gradient(135deg,rgba(124,92,255,.35),rgba(124,92,255,.12));
box-shadow:0 0 0 1px rgba(124,92,255,.4),0 8px 24px rgba(124,92,255,.18);}
.step.on b{background:var(--primary);color:#fff;}

.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:18px 20px;margin-bottom:12px;}
.card h4{margin:0 0 8px;font-size:1rem;color:#fff;}
.muted{color:var(--muted);font-size:.9rem;}
.pill{display:inline-block;padding:3px 10px;border-radius:999px;font-size:.78rem;font-weight:600;
background:rgba(124,92,255,.2);color:#d9d0ff;border:1px solid rgba(124,92,255,.4);margin-right:6px;}
.pill.good{background:rgba(52,211,153,.15);color:#a7f3d0;border-color:rgba(52,211,153,.4);}
.pill.warn{background:rgba(251,191,36,.14);color:#fde68a;border-color:rgba(251,191,36,.4);}
.pill.bad{background:rgba(248,113,113,.14);color:#fecaca;border-color:rgba(248,113,113,.4);}

.stat{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px 10px;text-align:center;min-height:86px;}
.stat .n{font-size:1.7rem;font-weight:800;color:#fff;line-height:1.1;}
.stat .l{font-size:.7rem;color:var(--muted);margin-top:4px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap;}

.check{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border-radius:12px;background:var(--panel);
border:1px solid var(--line);margin-bottom:8px;}
.check .ic{font-size:1.05rem;line-height:1.3;}
.check .t{font-weight:600;color:#fff;font-size:.93rem;}
.check .s{color:var(--muted);font-size:.83rem;margin-top:2px;}
.check.ok{border-color:rgba(52,211,153,.35);}
.check.bad{border-color:rgba(251,191,36,.4);}

.flag{padding:9px 12px;border-radius:10px;margin-bottom:6px;font-size:.88rem;border-left:3px solid var(--warn);background:rgba(251,191,36,.07);color:#f3e6bd;}
.flag.ok{border-color:var(--good);background:rgba(52,211,153,.08);color:#c6f3df;}
.flag.info{border-color:var(--accent);background:rgba(34,211,238,.07);color:#c6eef6;}

.panel{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px;}
.jcard{flex:1;min-width:150px;padding:10px 12px;border-radius:14px;background:var(--panel);border:1px solid var(--line);
display:flex;gap:10px;align-items:center;opacity:.62;transition:all .2s;}
.jcard .av{width:38px;height:38px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.25rem;
background:color-mix(in srgb,var(--c) 22%,transparent);border:1px solid var(--c);}
.jcard .nm{font-weight:700;font-size:.88rem;color:#fff;line-height:1.2;}
.jcard .rl{font-size:.74rem;color:var(--muted);}
.jcard.on{opacity:1;border-color:var(--c);box-shadow:0 0 0 1px var(--c),0 8px 28px color-mix(in srgb,var(--c) 28%,transparent);}

.meter{height:10px;border-radius:999px;background:rgba(148,163,196,.18);overflow:hidden;}
.meter>i{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#f87171,#fbbf24,#34d399);}
.meter-row{display:flex;justify-content:space-between;font-size:.8rem;color:var(--muted);margin-bottom:5px;}

.row{display:flex;gap:10px;margin:10px 0;align-items:flex-start;}
.row.you{justify-content:flex-end;}
.avatar{flex:none;width:40px;height:40px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.3rem;
background:color-mix(in srgb,var(--c) 22%,transparent);border:1px solid var(--c);}
.bubble{max-width:78%;padding:12px 15px;border-radius:16px;line-height:1.5;font-size:.97rem;}
.bubble.judge{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--c);border-top-left-radius:4px;}
.bubble.judge .who{font-size:.78rem;font-weight:700;color:var(--c);margin-bottom:3px;letter-spacing:.02em;}
.bubble.judge .who span{color:var(--muted);font-weight:500;}
.bubble.me{background:linear-gradient(135deg,#6d4dff,#4f7cff);color:#fff;border-top-right-radius:4px;}
.bubble.me .who{font-size:.74rem;opacity:.8;margin-bottom:3px;font-weight:600;}
.bubble.react{background:transparent;border:1px dashed var(--line);border-left:4px solid var(--c);font-style:italic;color:#d6def7;}
.coach{margin:2px 0 10px 50px;padding:10px 14px;border-radius:12px;background:rgba(34,211,238,.07);border:1px solid rgba(34,211,238,.25);
font-size:.88rem;color:#d4f4fa;}
.coach b{color:#fff;}
.chip{display:inline-block;font-weight:800;padding:2px 10px;border-radius:999px;font-size:.82rem;margin-right:8px;}
.chip.good{background:rgba(52,211,153,.18);color:#6ee7b7;}
.chip.mid{background:rgba(251,191,36,.18);color:#fcd34d;}
.chip.bad{background:rgba(248,113,113,.18);color:#fca5a5;}

.verdict{padding:22px 26px;border-radius:20px;margin-bottom:14px;border:1px solid var(--line);
background:linear-gradient(135deg,rgba(124,92,255,.28),rgba(34,211,238,.12));}
.verdict h2{margin:0;font-size:1.6rem;color:#fff;}
.verdict p{margin:.35rem 0 0;color:#d5dcf7;}
.pitchbox{background:#0e1530;border:1px solid var(--line);border-left:4px solid var(--primary);border-radius:12px;padding:14px 16px;
color:#e8ecf8;line-height:1.6;}
.li{padding:8px 12px;border-radius:10px;margin-bottom:6px;background:var(--panel);border:1px solid var(--line);font-size:.92rem;}
.li.g{border-left:3px solid var(--good);} .li.w{border-left:3px solid var(--warn);} .li.q{border-left:3px solid var(--accent);}

[data-testid="stBaseButton-primary"]{background:linear-gradient(135deg,#7c5cff,#4f7cff);border:0;font-weight:700;box-shadow:0 8px 20px rgba(124,92,255,.28);}
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.12);}
@media (max-width:700px){.bubble{max-width:92%}.hero h1{font-size:1.6rem}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Builders
# ----------------------------------------------------------------------------
def hero() -> None:
    show(
        """<div class="hero"><span class="badge">🎤 AI PITCH PRACTICE</span>
        <h1>Pitch Judge Simulator</h1>
        <p>Pitch your idea. Face a panel of AI judges. Get scored, coached and ready for the real stage.</p></div>"""
    )


def stepper(active: int) -> None:
    names = ["Your pitch", "Pitch check", "Judging room", "Final verdict"]
    items = []
    for i, n in enumerate(names, 1):
        cls = "done" if i < active else ("on" if i == active else "")
        mark = "✓" if i < active else str(i)
        items.append(f'<div class="step {cls}"><b>{mark}</b>{n}</div>')
    show('<div class="stepper">' + "".join(items) + "</div>")


def judge_strip(keys, active=None) -> None:
    cards = []
    for k in keys:
        j = JUDGES[k]
        on = " on" if k == active else ""
        cards.append(
            f'<div class="jcard{on}" style="--c:{j["color"]}"><div class="av">{j["emoji"]}</div>'
            f'<div><div class="nm">{esc(j["name"])}</div><div class="rl">{esc(j["role"])}</div></div></div>'
        )
    show('<div class="panel">' + "".join(cards) + "</div>")


def meter(label: str, value: float, maximum: float, right: str = "") -> None:
    pct = 0 if maximum <= 0 else max(0, min(100, value / maximum * 100))
    show(f'<div class="meter-row"><span>{esc(label)}</span><span>{esc(right)}</span></div><div class="meter"><i style="width:{pct:.0f}%"></i></div>')


def score_class(score: float) -> str:
    return "good" if score >= 7 else ("mid" if score >= 4 else "bad")


def judge_bubble(judge_key: str, text: str) -> str:
    j = JUDGES[judge_key]
    return (
        f'<div class="row" style="--c:{j["color"]}"><div class="avatar">{j["emoji"]}</div>'
        f'<div class="bubble judge"><div class="who">{esc(j["name"])} <span>· {esc(j["role"])}</span></div>{esc(text)}</div></div>'
    )


def me_bubble(text: str, seconds=None) -> str:
    extra = f" · {int(seconds)}s" if seconds is not None else ""
    return f'<div class="row you"><div class="bubble me"><div class="who">You{extra}</div>{esc(text)}</div></div>'


def reaction_block(judge_key: str, turn: dict, coaching: bool) -> str:
    j = JUDGES[judge_key]
    out = (
        f'<div class="row" style="--c:{j["color"]}"><div class="avatar">{j["emoji"]}</div>'
        f'<div class="bubble react">{esc(turn["reaction"])}</div></div>'
    )
    if coaching:
        out += (
            f'<div class="coach"><span class="chip {score_class(turn["score"])}">{turn["score"]}/10</span>'
            f'{esc(turn["feedback"])}<br><b>Coach tip:</b> {esc(turn["tip"])}</div>'
        )
    else:
        out += '<div class="coach"><span class="chip mid">Answer recorded</span>Scores are hidden in Exam mode. See them in the final verdict.</div>'
    return out


def stat(n, label: str) -> str:
    return f'<div class="stat"><div class="n">{esc(n)}</div><div class="l">{esc(label)}</div></div>'


def ring(score: float, maximum: float = 100, size: int = 150, label: str = "") -> str:
    r = size / 2 - 12
    circ = 2 * math.pi * r
    frac = max(0.0, min(1.0, score / maximum))
    color = "#34d399" if frac >= 0.7 else ("#fbbf24" if frac >= 0.45 else "#f87171")
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="rgba(148,163,196,.2)" stroke-width="12"/>'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round" '
        f'stroke-dasharray="{circ * frac:.1f} {circ:.1f}" transform="rotate(-90 {size/2} {size/2})"/>'
        f'<text x="50%" y="48%" text-anchor="middle" fill="#fff" font-size="{size*0.25:.0f}" font-weight="800" dominant-baseline="middle">{int(round(score))}</text>'
        f'<text x="50%" y="66%" text-anchor="middle" fill="#94a3c4" font-size="{size*0.085:.0f}">{esc(label)}</text></svg>'
    )


def radar(scores: dict) -> str:
    """Hexagon radar chart as inline SVG (no chart library needed)."""
    w, h, cx, cy, R = 440, 360, 220, 182, 120
    n = len(CRITERIA)

    def pt(i, frac):
        a = -math.pi / 2 + i * 2 * math.pi / n
        return cx + R * frac * math.cos(a), cy + R * frac * math.sin(a)

    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:480px">']
    for ring_v in (2, 4, 6, 8, 10):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, ring_v / 10) for i in range(n)))
        out.append(f'<polygon points="{pts}" fill="none" stroke="rgba(148,163,196,.22)" stroke-width="1"/>')
    for i in range(n):
        x, y = pt(i, 1)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="rgba(148,163,196,.2)"/>')
    data = [pt(i, max(0, min(10, scores.get(k, 0))) / 10) for i, (k, _, _) in enumerate(CRITERIA)]
    out.append(
        '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in data)
        + '" fill="rgba(124,92,255,.38)" stroke="#a78bfa" stroke-width="2.5" stroke-linejoin="round"/>'
    )
    for x, y in data:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#22d3ee" stroke="#0b1020" stroke-width="2"/>')
    for i, (k, _, short) in enumerate(CRITERIA):
        x, y = pt(i, 1.2)
        anchor = "middle" if abs(x - cx) < 8 else ("start" if x > cx else "end")
        out.append(f'<text x="{x:.1f}" y="{y - 2:.1f}" text-anchor="{anchor}" fill="#cbd5f5" font-size="13" font-weight="600">{esc(short)}</text>')
        out.append(f'<text x="{x:.1f}" y="{y + 14:.1f}" text-anchor="{anchor}" fill="#22d3ee" font-size="13" font-weight="800">{scores.get(k, 0):.1f}</text>')
    out.append("</svg>")
    return "".join(out)


def timer_and_voice(seconds_left: float, total: int, question_text: str, speak: bool, uid: str, autoplay: bool = False) -> None:
    """Client-side countdown bar + optional 'judge speaks' button (browser speech)."""
    js_text = json.dumps(question_text).replace("</", "<\\/")
    remaining = max(0, int(seconds_left))
    auto_js = "setTimeout(speak,400);" if autoplay else ""
    voice_btn = '<button id="sp" title="Hear the question">🔊 Hear question</button>' if speak else ""
    markup = f"""
<style>
body{{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;color:#cbd5f5;}}
.wrap{{display:flex;align-items:center;gap:12px;padding:6px 2px;}}
.bar{{flex:1;height:10px;border-radius:999px;background:rgba(148,163,196,.2);overflow:hidden;}}
.bar i{{display:block;height:100%;width:100%;border-radius:999px;background:#34d399;transition:width 1s linear,background .4s;}}
#t{{font-weight:800;min-width:96px;text-align:right;font-variant-numeric:tabular-nums;font-size:14px;}}
button{{background:#1a2340;color:#e8ecf8;border:1px solid rgba(148,163,196,.35);border-radius:999px;padding:5px 12px;cursor:pointer;font-size:13px;}}
button:hover{{border-color:#7c5cff;}}
</style>
<div class="wrap" data-q="{uid}"><span style="font-size:13px">⏱ Answer time</span><div class="bar"><i id="b"></i></div><span id="t"></span>{voice_btn}</div>
<script>
(function(){{
  var total={int(total)}, left={remaining}, b=document.getElementById('b'), t=document.getElementById('t');
  function paint(){{
    var m=Math.floor(left/60), s=left%60;
    t.textContent = left>0 ? (m+':'+String(s).padStart(2,'0')+' left') : "Time's up!";
    b.style.width=Math.max(0,left/total*100)+'%';
    b.style.background = left>total*0.5 ? '#34d399' : (left>total*0.2 ? '#fbbf24' : '#f87171');
    t.style.color = left>total*0.2 ? '#cbd5f5' : '#fca5a5';
  }}
  paint();
  var iv=setInterval(function(){{ if(left>0){{left--; paint();}} else {{clearInterval(iv);}} }},1000);
  var TEXT={js_text};
  function speak(){{
    try{{
      var u=new SpeechSynthesisUtterance(TEXT); u.lang='en-IN'; u.rate=1.0;
      var v=(speechSynthesis.getVoices()||[]).filter(function(x){{return x.lang==='en-IN';}})[0]; if(v) u.voice=v;
      speechSynthesis.cancel(); speechSynthesis.speak(u);
    }}catch(e){{}}
  }}
  var sp=document.getElementById('sp'); if(sp){{ sp.onclick=speak; {auto_js} }}
}})();
</script>"""
    if hasattr(st, "iframe"):
        st.iframe(markup.strip(), height=46)
    else:  # older Streamlit versions
        components.html(markup, height=46)
