import re


def detect_intent(message):
    text = re.sub(r"\s+", " ", message.strip().lower())

    greetings = {
        "hi", "hello", "hey", "hii",
        "good morning", "good afternoon",
        "good evening"
    }
    if text.strip("!?. ") in greetings:
        return "greeting"

    courtesies = {
        "thanks",
        "thank you",
        "thanks so much",
        "thank you very much",
    }
    if text.strip("!?. ") in courtesies:
        return "courtesy"

    booking_words = [
        "book appointment",
        "book an appointment",
        "schedule appointment",
        "make an appointment",
        "appointment booking"
    ]
    if any(word in text for word in booking_words):
        return "appointment"

    insurance_words = [
        "insurance", "coverage", "ohip",
        "health plan", "medical benefits"
    ]
    if any(word in text for word in insurance_words):
        return "insurance"

    return "general"
