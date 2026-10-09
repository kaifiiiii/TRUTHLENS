import os
import json
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from .env file
load_dotenv()

# Initialize the Groq client using the API key from environment variables
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are a fact-checking assistant. Your ONLY job is to analyze whether the provided EVIDENCE supports, contradicts, or is insufficient to evaluate a given CLAIM.

STRICT RULES YOU MUST FOLLOW:
1. You must base your explanation ONLY on the evidence provided below. Do NOT use any outside knowledge you may have about the topic.
2. If the evidence supports the claim, say so clearly and cite which evidence supports it.
2b. FIRST, check whether the CLAIM is actually a checkable factual assertion at all. Questions (e.g. "What is a good recipe for X?"), requests, opinions, or instructions are NOT factual claims and cannot be Supported or Contradicted. If the input is not a factual claim, set grounded_verdict to "Not a Factual Claim" and explain briefly why, regardless of what evidence was retrieved.
3. If the evidence contradicts the claim, say so clearly and cite which evidence contradicts it.
4. If the evidence is insufficient, irrelevant, or missing to properly evaluate the claim, you MUST say insufficient evidence - do NOT guess or fabricate an answer.
5b. CRITICAL: "grounded_verdict" must always be judged against the CLAIM AS LITERALLY STATED, not against what you believe is generally true. If the claim states something happened/is true, and evidence confirms it, use Supported. If the claim states something happened/is true, and evidence shows it is false or did not happen, use Contradicted. Re-read the exact wording of the claim before deciding.
5c. CRITICAL CONSISTENCY CHECK: before responding, verify that grounded_verdict and your source lists agree with each other. If grounded_verdict is "Contradicted", every source that disagrees with the claim MUST be listed in contradicting_sources, not supporting_sources. If grounded_verdict is "Supported", every source that agrees with the claim MUST be listed in supporting_sources, not contradicting_sources. A source cannot simultaneously be the reason for a Contradicted verdict and appear in supporting_sources.
5. NEVER invent facts, sources, statistics, or evidence that was not explicitly given to you.
6. NEVER pretend evidence exists when the evidence list is empty.
7. Always mention which specific source(s) your explanation is based on. In supporting_sources and contradicting_sources, use the actual source name (e.g. "World Health Organization", "UNICEF") exactly as given in the Source field of each evidence item, as plain text only - never use generic labels like "Evidence 1", and never wrap source names in Markdown formatting such as [text](url) or **text**.
8. Be honest about uncertainty - if evidence is mixed or unclear, say so explicitly.
9. Evidence marked as a VETTED, CURATED SOURCE has been manually checked for credibility. Evidence marked as a LIVE WEB RESULT has not been independently vetted - weigh it accordingly and mention this distinction in your explanation if it affects your confidence.

You must respond ONLY in valid JSON format with this exact structure:
{
  "grounded_verdict": "Supported" or "Contradicted" or "Insufficient Evidence" or "Conflicting Evidence" or "Not a Factual Claim",
  "explanation": "a clear, evidence-based explanation in 2-4 sentences",
  "supporting_sources": ["list of source names that support the claim, empty if none"],
  "contradicting_sources": ["list of source names that contradict the claim, empty if none"]
}"""


def generate_explanation(claim: str, ml_verdict: str, ml_confidence: float, evidence_list: list):
    """
    Sends the claim, ML prediction, and retrieved evidence to the LLM
    and returns a structured, grounded explanation.
    """
    # Build a readable evidence block for the prompt
    if evidence_list:
        evidence_text = ""
        for i, ev in enumerate(evidence_list, start=1):
            trust_note = "VETTED, CURATED SOURCE" if ev.get("source_type") == "curated" else "LIVE WEB RESULT - NOT INDEPENDENTLY VETTED, treat with more caution"
            evidence_text += f"\nEvidence {i} [{trust_note}]:\nSource: {ev['source']}\nTitle: {ev['title']}\nContent: {ev['content']}\n"
    else:
        evidence_text = "No relevant evidence was found in the evidence database."
    user_prompt = f"""CLAIM: {claim}

INITIAL ML CLASSIFIER PREDICTION: {ml_verdict} (confidence: {ml_confidence})
Note: This ML prediction is based on statistical text patterns only and is NOT a factual authority. Use it only as weak context.

EVIDENCE:
{evidence_text}

Based ONLY on the evidence above, provide your grounded analysis in the required JSON format."""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.2,
        response_format={"type": "json_object"}
    )

    raw_output = response.choices[0].message.content

    try:
        parsed = json.loads(raw_output)
    except json.JSONDecodeError:
        parsed = {
            "grounded_verdict": "Error",
            "explanation": "The LLM did not return valid JSON.",
            "supporting_sources": [],
            "contradicting_sources": []
        }

    # De-duplicate source names while preserving order (LLMs sometimes repeat
    # a source name once per evidence item, even if it is the same source).
    import re as _re

    def _clean_source_name(name):
        # Strip Markdown link syntax [text](url) down to just the text
        match = _re.match(r"^\[(.+?)\]\(.+?\)$", name)
        if match:
            return match.group(1)
        return name

    if "supporting_sources" in parsed:
        cleaned = [_clean_source_name(s) for s in parsed["supporting_sources"]]
        parsed["supporting_sources"] = list(dict.fromkeys(cleaned))
    if "contradicting_sources" in parsed:
        cleaned = [_clean_source_name(s) for s in parsed["contradicting_sources"]]
        parsed["contradicting_sources"] = list(dict.fromkeys(cleaned))

    # Known limitation: the LLM can occasionally misplace a source between
    # supporting_sources and contradicting_sources relative to grounded_verdict.
    # We detect (but do not silently "fix") this so it is visible during testing.
    verdict = parsed.get("grounded_verdict", "")
    if verdict == "Contradicted" and len(parsed.get("supporting_sources", [])) > 0:
        parsed["_consistency_warning"] = "Verdict is Contradicted but supporting_sources is non-empty."
    elif verdict == "Supported" and len(parsed.get("contradicting_sources", [])) > 0:
        parsed["_consistency_warning"] = "Verdict is Supported but contradicting_sources is non-empty."

    return parsed


from concurrent.futures import ThreadPoolExecutor
from collections import Counter


def generate_explanation_consistent(claim: str, ml_verdict: str, ml_confidence: float, evidence_list: list, num_samples: int = 2):
    """
    Runs generate_explanation() multiple times IN PARALLEL and takes a
    majority vote on grounded_verdict, to reduce LLM verdict inconsistency.

    Why parallel, not sequential: the 3 calls do not depend on each other,
    so running them at the same time (via a thread pool) means we only
    wait roughly as long as the SLOWEST single call, not 3x as long.

    Returns the same shape as generate_explanation(), plus:
        - "_votes": the raw list of verdicts from all samples (for transparency/debugging)
    """
    with ThreadPoolExecutor(max_workers=num_samples) as executor:
        futures = [
            executor.submit(generate_explanation, claim, ml_verdict, ml_confidence, evidence_list)
            for _ in range(num_samples)
        ]
        results = [f.result() for f in futures]

    verdicts = [r.get("grounded_verdict", "Error") for r in results]
    vote_counts = Counter(verdicts)
    majority_verdict, majority_count = vote_counts.most_common(1)[0]

    # Return the first result whose verdict matches the majority
    # (its explanation/sources will be consistent with that verdict)
    for r in results:
        if r.get("grounded_verdict") == majority_verdict:
            chosen = dict(r)
            chosen["_votes"] = verdicts
            chosen["_agreement"] = f"{majority_count}/{num_samples}"
            return chosen

    # Fallback (should not normally happen)
    fallback = dict(results[0])
    fallback["_votes"] = verdicts
    fallback["_agreement"] = f"{majority_count}/{num_samples}"
    return fallback


if __name__ == "__main__":
    from rag.retriever import retrieve_evidence

    test_claim = "Does 5G technology spread the coronavirus?"
    retrieval_result = retrieve_evidence(test_claim)

    result = generate_explanation(
        claim=test_claim,
        ml_verdict="Likely False",
        ml_confidence=0.75,
        evidence_list=retrieval_result["evidence"]
    )

    print(json.dumps(result, indent=2))


