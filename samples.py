"""Sample pitches for a quick demo. All numbers here are fictional examples."""

SAMPLES = {
    "RTI Buddy (strong draft)": {
        "name": "RTI Buddy",
        "domain": "Civic Tech",
        "one_liner": "A chatbot that turns a citizen's complaint into a ready-to-file RTI application and tracks it until they get an answer.",
        "problem": (
            "Many citizens give up on the Right to Information process because they do not know which "
            "department to write to, how to word the request, or when the 30-day deadline ends. "
            "In our survey of 40 college students, 34 had never filed an RTI because it felt too complicated."
        ),
        "solution": (
            "The user describes their problem in Kannada or English. The chatbot finds the right department, "
            "drafts the RTI application in the official format, explains where to pay the fee, sets a 30-day "
            "reminder, and drafts the first appeal if there is no reply."
        ),
        "users": "Students, senior citizens and small shop owners in Bengaluru facing delays in government services",
        "diff": (
            "Existing RTI portals only file what you have already written. We help you decide what to ask, "
            "to whom, and what to do next, in your own language."
        ),
        "biz": "Free for citizens. NGOs and legal-aid clinics pay a small yearly fee for a dashboard that tracks all their cases.",
        "tech": "Python, Streamlit, an LLM API, and a retrieval layer over department lists and RTI templates",
        "proof": "Working prototype for 3 departments; tested with 12 students, and 10 got a correct draft in under 2 minutes.",
    },
    "GreenBin (rough draft)": {
        "name": "GreenBin",
        "domain": "Sustainability",
        "one_liner": "An innovative AI-powered app for waste management.",
        "problem": "Waste is a big problem and people do not know how to segregate it.",
        "solution": "Our app uses AI to help everyone manage waste in a revolutionary way and make the world cleaner.",
        "users": "Everyone",
        "diff": "It is a unique solution with cutting-edge technology.",
        "biz": "Maybe ads or something later.",
        "tech": "AI",
        "proof": "",
    },
}
