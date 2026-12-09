"""Judge personas, difficulty levels and scoring criteria.

Everything the 'judges' are lives here, so you can add or edit a judge in one place.
"""

JUDGES = {
    "tech": {
        "key": "tech",
        "name": "Dr. Meera Iyer",
        "role": "Technical Judge",
        "short": "Technical",
        "emoji": "🧑‍💻",
        "color": "#38bdf8",
        "focus": "architecture, feasibility, tech choices, data sources, testing, what is actually built versus only promised",
        "style": "precise and probing; keeps asking 'how exactly does it work?'",
        "criterion": "feasibility",
    },
    "biz": {
        "key": "biz",
        "name": "Rohan Shetty",
        "role": "Business & Investor",
        "short": "Investor",
        "emoji": "💼",
        "color": "#fbbf24",
        "focus": "who pays, unit economics, go-to-market, competition, defensibility, sustainability of the idea",
        "style": "direct and numbers-driven; hates vague revenue answers",
        "criterion": "business",
    },
    "impact": {
        "key": "impact",
        "name": "Ananya Gowda",
        "role": "Social Impact Judge",
        "short": "Impact",
        "emoji": "🌍",
        "color": "#34d399",
        "focus": "real users, size of the problem, inclusion (language, literacy, connectivity), ethics, measurable outcomes",
        "style": "warm but rigorous; wants evidence from real people, not assumptions",
        "criterion": "impact",
    },
    "skeptic": {
        "key": "skeptic",
        "name": "Prof. Kiran Hegde",
        "role": "Devil's Advocate",
        "short": "Skeptic",
        "emoji": "😈",
        "color": "#f472b6",
        "focus": "weak assumptions, 'why will this not fail?', existing alternatives, whether it is a real product or just a feature",
        "style": "sharp, a little sarcastic, challenges every claim",
        "criterion": "innovation",
    },
}

JUDGE_ORDER = ["tech", "biz", "impact", "skeptic"]

DIFFICULTY = {
    "Friendly": {
        "emoji": "🙂",
        "desc": "supportive but honest. Scoring is generous: a decent, relevant answer earns 6-7; only clearly weak answers go below 4.",
        "offset": 1.0,
    },
    "Tough": {
        "emoji": "😤",
        "desc": "demanding. Follow-up style questions that probe weak spots. A decent answer earns 5-6; only specific, evidenced answers earn 8 or more.",
        "offset": 0.0,
    },
    "Brutal": {
        "emoji": "🔥",
        "desc": "ruthless, like a top accelerator panel. Vague answers are punished hard. A decent answer earns 4-5; 9-10 is almost never given.",
        "offset": -1.0,
    },
}

# (key, label, short label for the radar chart)
CRITERIA = [
    ("problem", "Problem clarity", "Problem"),
    ("innovation", "Innovation", "Innovation"),
    ("feasibility", "Feasibility", "Feasibility"),
    ("impact", "Impact", "Impact"),
    ("business", "Business viability", "Business"),
    ("communication", "Communication", "Delivery"),
]

DOMAINS = [
    "Civic Tech",
    "Sustainability",
    "Education",
    "Healthcare",
    "FinTech",
    "Agriculture",
    "Smart City",
    "Safety & Security",
    "Productivity",
    "Other",
]
