import json
from dotenv import load_dotenv
import os
from groq import Groq

load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

CLAIM_EXTRACTION_PROMPT = """You are a claim extraction assistant. Your job is to read a video transcript and identify distinct, factual, checkable claims made in it.

RULES:
1. Only extract statements that assert a specific fact that could be checked against evidence (numbers, events, scientific claims, historical facts, statements about what happened or what is true).
2. Do NOT extract opinions, subjective statements, jokes, greetings, or rhetorical questions.
3. Rewrite each claim as a clear, standalone, complete sentence (it may be phrased differently or fragmented in the original transcript).
4. Extract at most 8 claims. If there are more candidates, pick the most significant / most check-worthy ones.
5. If the transcript contains no checkable factual claims, return an empty list.
6. Do not add any claim that was not actually stated or clearly implied in the transcript.

Respond ONLY in valid JSON with this exact structure:
{
  "claims": ["claim 1 text", "claim 2 text"]
}"""


def extract_claims(transcript: str, max_chars: int = 12000):
    """
    Given a transcript, asks the LLM to extract a short list of
    distinct, checkable factual claims.

    max_chars: transcripts are truncated to this length before sending,
    to keep within the model's context window and keep costs predictable.

    Returns a dict:
        - success: bool
        - claims: list of strings
        - error: str or None
    """
    if not transcript or not transcript.strip():
        return {"success": False, "claims": [], "error": "Transcript is empty."}

    truncated = transcript[:max_chars]

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": CLAIM_EXTRACTION_PROMPT},
                {"role": "user", "content": "TRANSCRIPT:\n\n" + truncated}
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )

        raw_output = response.choices[0].message.content
        parsed = json.loads(raw_output)
        claims = parsed.get("claims", [])

        return {"success": True, "claims": claims, "error": None}

    except json.JSONDecodeError:
        return {"success": False, "claims": [], "error": "LLM did not return valid JSON."}
    except Exception as e:
        return {"success": False, "claims": [], "error": "Unexpected error: " + str(e)}


if __name__ == "__main__":
    sample_transcript = (
        "Thanks everyone for joining today. So let's talk about the economy. "
        "Unemployment fell to 4.1 percent last quarter, which is the lowest it's been in three years. "
        "I personally think that's a great sign for the country. "
        "Also, NASA confirmed there is water on the moon, which is honestly amazing if you think about it. "
        "Anyway, thanks for watching, see you next time!"
    )

    result = extract_claims(sample_transcript)

    if result["success"]:
        print("Extracted claims:")
        for i, claim in enumerate(result["claims"], start=1):
            print(f"{i}. {claim}")
    else:
        print("Failed:", result["error"])