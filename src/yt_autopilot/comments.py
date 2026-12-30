"""Comment watcher: classify new comments and draft/send safe Hindi replies.

Approval mode (default): replies are drafted and stored, never sent.
Auto mode: safe replies are sent; abuse/spam is held for review.
"""
from __future__ import annotations

import re
from typing import Any

TELEGRAM = "https://harunga-cricket-huddle.lovable.app"
ABUSE = ("gali", "bc", "mc", "chutiya", "madarchod", "bhenchod", "randi",
         "harami", "kutta", "subscribe karo mera", "sub4sub", "free followers")
TEAM_WORDS = ("team", "playing 11", "playing xi", "fantasy", "captain",
              "prediction", "predict", "kaun jeetega", "win")
THANKS = ("nice", "good", "great", "superb", "badhiya", "mast", "awesome",
          "love", "best", "dhanyavaad", "thanks", "thank")
QUESTION = ("?", "kab", "kahan", "kyu", "kyun", "kaise", "when", "where", "why")


def classify(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ABUSE):
        return "abuse_or_spam"
    if any(w in t for w in TEAM_WORDS):
        return "team_or_prediction"
    if any(w in t for w in THANKS):
        return "praise"
    if any(w in t for w in QUESTION):
        return "question"
    return "general"


def draft_reply(text: str, author: str = "") -> dict[str, Any]:
    kind = classify(text)
    name = f" {author.split()[0]}" if author else ""
    if kind == "abuse_or_spam":
        return {"kind": kind, "action": "hold_for_review", "reply": ""}
    if kind == "team_or_prediction":
        reply = (f"Dhanyavaad{name} bhai! Final team aur final update toss ke baad "
                 f"yahan milega: {TELEGRAM} — channel ko subscribe karke bell on kar lo, "
                 f"agli video mein pura breakdown dunga.")
    elif kind == "praise":
        reply = (f"Bahut dhanyavaad{name} bhai! Aise hi support karte raho, "
                 f"agli cricket video jald aa rahi hai.")
    elif kind == "question":
        reply = (f"Achha sawal hai{name} bhai! Iska pura jawab agli video mein "
                 f"numbers ke saath dunga. Final update ke liye: {TELEGRAM}")
    else:
        reply = (f"Dhanyavaad{name} bhai comment ke liye! Apni raay aise hi "
                 f"batate raho, agli video mein milte hain.")
    return {"kind": kind, "action": "reply", "reply": reply}
