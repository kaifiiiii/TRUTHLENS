import joblib

# Load the trained model and vectorizer once
model = joblib.load("ml/model/logistic_model.pkl")
vectorizer = joblib.load("ml/model/tfidf_vectorizer.pkl")

def predict_claim(text: str, uncertain_band: float = 0.10):
    """
    Predicts whether a claim is Likely Real, Likely Fake, or Uncertain.

    Args:
        text: the claim/headline to classify
        uncertain_band: how far from 0.5 counts as 'uncertain' (default 0.10 -> 0.40-0.60 band)

    Returns:
        dict with verdict and confidence
    """
    text_tfidf = vectorizer.transform([text])

    probabilities = model.predict_proba(text_tfidf)[0]
    prob_fake = probabilities[0]
    prob_real = probabilities[1]

    confidence = max(prob_fake, prob_real)

    lower_bound = 0.5 - uncertain_band
    upper_bound = 0.5 + uncertain_band

    if lower_bound <= prob_real <= upper_bound:
        verdict = "Uncertain"
    elif prob_real > upper_bound:
        verdict = "Likely True"
    else:
        verdict = "Likely False"

    return {
        "verdict": verdict,
        "confidence": round(float(confidence), 4),
        "prob_real": round(float(prob_real), 4),
        "prob_fake": round(float(prob_fake), 4)
    }

if __name__ == "__main__":
    test_claims = [
        "NASA confirms water discovered on the moon",
        "Government announces plan to replace all currency with candy",
        "Local elections scheduled for next month"
    ]
    for claim in test_claims:
        result = predict_claim(claim)
        print(claim)
        print(result)
        print()
