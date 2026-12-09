"""Local, rule-based replies for the patient health information assistant."""


DISCLAIMER = (
    "I can share general information about this educational screening app, but I cannot "
    "diagnose a condition or recommend treatment. Please discuss health concerns with a "
    "qualified healthcare professional."
)


def build_assistant_reply(message):
    """Return a bounded informational response without storing or interpreting health data."""
    text = " ".join(message.casefold().split())

    urgent_phrases = (
        "severe chest pain",
        "crushing chest pain",
        "difficulty breathing",
        "can't breathe",
        "cannot breathe",
        "shortness of breath right now",
        "face drooping",
        "stroke symptoms",
    )
    if any(phrase in text for phrase in urgent_phrases):
        return (
            "If you may be experiencing a medical emergency, contact your local emergency "
            "services now. Do not rely on this screening app for urgent care."
        )

    if any(term in text for term in ("diagnose", "diagnosis", "cure", "treatment", "medicine", "medication")):
        return (
            "I can't diagnose conditions or advise on medicines or treatment. A High Risk or "
            "Low Risk result is only an educational screening estimate; please discuss it "
            "with a qualified healthcare professional."
        )

    if any(term in text for term in ("confidence", "model score", "high risk", "low risk", "result")):
        return (
            "The result is a model classification based on the measurements entered, not a "
            "diagnosis. Its score is the model's confidence in its selected class, not a "
            "clinically calibrated disease probability. Please review it with a healthcare professional."
        )

    symptom_intent = any(term in text for term in ('symptom', 'symptoms', 'sign', 'signs', 'feel', 'feeling'))

    if symptom_intent and "diabetes" in text:
        return (
            "Common diabetes symptoms can include frequent urination, increased thirst, unusual hunger, "
            "unexplained tiredness, blurred vision, slow-healing wounds and unintended weight loss. "
            "Some people have no noticeable symptoms. A clinician or blood test can confirm diabetes; "
            "this app cannot diagnose it. " + DISCLAIMER
        )

    if symptom_intent and any(term in text for term in ('heart', 'cardiac')):
        return (
            "Common heart-disease warning symptoms can include chest discomfort or pressure, shortness of "
            "breath, unusual fatigue, dizziness and pain or discomfort in the arm, back, neck or jaw. "
            "Severe or sudden symptoms can be an emergency. The app cannot diagnose a heart condition; "
            "seek urgent help if symptoms are severe or new. " + DISCLAIMER
        )

    if symptom_intent and "kidney" in text:
        return (
            "Possible kidney-disease symptoms can include swelling in the legs or face, fatigue, changes in "
            "urination, nausea, poor appetite, foamy urine or itching. Some kidney disease has few early symptoms. "
            "Laboratory tests and a clinician are needed for diagnosis. " + DISCLAIMER
        )

    if symptom_intent and any(term in text for term in ('breast cancer', 'breast')):
        return (
            "Possible breast-cancer signs can include a new lump, persistent breast or armpit pain, skin "
            "dimpling or redness, nipple discharge or a nipple change. Symptoms do not confirm cancer. "
            "A qualified clinician should evaluate persistent or new changes. " + DISCLAIMER
        )

    if "diabetes" in text:
        return (
            "The diabetes screening uses glucose, BMI, age, diastolic blood pressure and "
            "pregnancies. Enter measurements from a reliable report where possible. This model "
            "uses a limited public dataset and is for education, not diagnosis."
        )

    if any(term in text for term in ("heart", "cardiac")):
        return (
            "The heart disease screening uses seven selected measurements. "
            "The result is not a diagnosis."
        )

    if "kidney" in text:
        return (
            "The Kidney Disease screening uses age, blood pressure, kidney laboratory "
            "analysis software. They cannot be replaced with age, weight or BMI. This educational "
            "model is not a diagnosis."
        )

    if any(term in text for term in ("breast cancer", "breast-cancer", "biopsy")):
        return (
            "The breast cancer screening uses selected cell-nucleus measurements from a "
            "biopsy-image analysis report. They cannot be estimated from symptoms or ordinary "
            "body measurements. Please discuss biopsy findings with a healthcare professional."
        )

    if any(term in text for term in ("privacy", "private", "stored", "save", "history")):
        return (
            "This assistant does not save chat messages in the app or add them to your prediction "
            "history. Messages are sent to this app to generate a reply, so avoid entering your "
            "name, contact details or other sensitive information."
        )

    if any(term in text for term in ("hello", "hi", "help", "start")):
        return (
            "Hello! I can explain the four screenings, required measurements, model scores and "
            "how chat privacy works. Which topic would you like to know about?"
        )

    return (
        "I can answer general questions about the diabetes, heart disease, kidney disease and "
        "breast cancer screenings, required measurements, result scores or chat privacy. "
        "I can't provide a diagnosis or treatment advice. " + DISCLAIMER
    )
