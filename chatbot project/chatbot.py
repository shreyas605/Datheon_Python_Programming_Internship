#!/usr/bin/env python3
"""Rule-based interactive terminal assistant with multi-intent recognition.

Run:  python3 chatbot.py            (uses faq.json next to this file if present)
      python3 chatbot.py my_faq.json
"""
import json
import re
import sys
from pathlib import Path

EXIT_WORDS = {"bye", "exit", "quit", "goodbye", "q"}
CONFIDENCE_THRESHOLD = 1.0

# Built-in intents. Each intent: regex patterns (weight 1 each) + responses.
DEFAULT_INTENTS = {
    "greeting": {
        "patterns": [r"\b(hi|hello|hey|howdy|good (morning|afternoon|evening))\b"],
        "response": "Hello! I can help with business hours, products, pricing, "
                    "shipping and returns. What would you like to know?",
    },
    "hours": {
        "patterns": [r"\b(hours?|open|opening|close|closing|closed|schedule)\b",
                     r"\bwhen are you\b", r"\b(weekend|saturday|sunday)\b"],
        "response": "We're open Monday-Friday 9:00-18:00 and Saturday 10:00-14:00. "
                    "We're closed on Sundays and public holidays.",
    },
    "pricing": {
        "patterns": [r"\b(price|prices|pricing|cost|costs|how much|fee|plan|plans)\b"],
        "response": "Our Basic plan is $9/month, Pro is $29/month, and Enterprise "
                    "is custom. Annual billing saves 20%.",
    },
    "shipping": {
        "patterns": [r"\b(ship|shipping|delivery|deliver|track|tracking|arrive)\b"],
        "response": "Standard shipping takes 3-5 business days; express takes 1-2. "
                    "You'll get a tracking link by email once your order ships.",
    },
    "returns": {
        "patterns": [r"\b(return|returns|refund|refunds|exchange|money back)\b"],
        "response": "You can return any item within 30 days for a full refund, "
                    "as long as it's unused and in its original packaging.",
    },
    "support": {
        "patterns": [r"\b(support|help desk|contact|human|agent|email|phone|call)\b"],
        "response": "Reach our support team at support@example.com or "
                    "+1 (555) 010-0199 during business hours.",
    },
    "thanks": {
        "patterns": [r"\b(thanks|thank you|thx|cheers)\b"],
        "response": "You're welcome! Anything else I can help with?",
    },
}

FALLBACKS = [
    "Sorry, I didn't quite get that. You can ask about hours, pricing, "
    "shipping, returns or support.",
    "I'm still not sure what you mean. Try rephrasing, or type 'help' to see "
    "what I can do.",
]


def load_intents(path):
    """Load intents from a JSON dataset, falling back to built-ins.

    Accepted JSON shape:
      {"intents": [{"name": "...", "keywords": ["..."], "patterns": ["regex"],
                    "response": "..."}]}
    """
    intents = {k: dict(v) for k, v in DEFAULT_INTENTS.items()}
    if path and Path(path).is_file():
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            for item in data.get("intents", []):
                pats = list(item.get("patterns", []))
                pats += [rf"\b{re.escape(k.lower())}\b" for k in item.get("keywords", [])]
                intents[item["name"]] = {"patterns": pats, "response": item["response"]}
            print(f"[loaded {len(data.get('intents', []))} intents from {path}]")
        except (json.JSONDecodeError, KeyError, OSError) as e:
            print(f"[could not read {path}: {e}; using built-in intents]")
    return intents


def normalize(text):
    """Lowercase, strip, collapse whitespace, drop stray punctuation."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s'?-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def score_intents(text, intents):
    """Return {intent: score}: number of patterns that match the text."""
    scores = {}
    for name, spec in intents.items():
        s = sum(1 for p in spec["patterns"] if re.search(p, text))
        if s:
            scores[name] = float(s)
    return scores


class Chatbot:
    # Conversation states: greeting -> intent identification -> resolution -> exit
    def __init__(self, intents):
        self.intents = intents
        self.state = "greeting"
        self.last_intent = None
        self.misses = 0

    def respond(self, raw):
        text = normalize(raw)
        if not text:
            return "Go ahead, I'm listening."

        if text in EXIT_WORDS or any(re.fullmatch(rf"{w}\b.*", text) for w in ("bye", "goodbye")):
            self.state = "exit"
            return "Goodbye! Have a great day."

        if text in {"help", "?", "menu"}:
            return ("I can answer questions about: " +
                    ", ".join(n for n in self.intents if n not in ("greeting", "thanks")) +
                    ". You can also ask several things at once.")

        self.state = "intent_identification"
        scores = score_intents(text, self.intents)

        # Follow-up with no keywords ("what about that?") -> reuse context
        if not scores and self.last_intent and re.search(r"\b(that|it|more|again|what about)\b", text):
            scores = {self.last_intent: CONFIDENCE_THRESHOLD}

        # Multi-intent: answer every intent that clears the threshold
        matched = [n for n, s in sorted(scores.items(), key=lambda x: -x[1])
                   if s >= CONFIDENCE_THRESHOLD]

        if not matched:
            reply = FALLBACKS[min(self.misses, len(FALLBACKS) - 1)]
            self.misses += 1
            return reply

        self.misses = 0
        self.state = "resolution"
        # Drop greeting/thanks when a real question is also present
        substantive = [n for n in matched if n not in ("greeting", "thanks")]
        if substantive:
            matched = substantive
        self.last_intent = matched[0]
        return "\n".join(self.intents[n]["response"] for n in matched)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("faq.json")
    bot = Chatbot(load_intents(path))
    print("Assistant: Hi! Ask me anything (type 'bye', 'exit' or 'quit' to leave).")
    while bot.state != "exit":
        try:
            user = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nAssistant: Goodbye!")
            break
        print("Assistant:", bot.respond(user))


if __name__ == "__main__":
    main()
