from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.predict import predict_claim
from rag.retriever import retrieve_evidence
from rag.merge import get_combined_evidence
from llm.explain import generate_explanation_consistent
from video.transcript import get_transcript
from video.claim_extractor import extract_claims

app = FastAPI(title="Misinformation Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class VerifyRequest(BaseModel):
    claim: str = Field(..., min_length=1, max_length=2000)


class VerifyResponse(BaseModel):
    claim: str
    ml_verdict: str
    ml_confidence: float
    evidence: list
    has_relevant_evidence: bool
    grounded_verdict: str
    explanation: str
    supporting_sources: list
    contradicting_sources: list


class VerifyVideoRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=500)


class ClaimResult(BaseModel):
    claim: str
    ml_verdict: str
    ml_confidence: float
    evidence: list
    has_relevant_evidence: bool
    grounded_verdict: str
    explanation: str
    supporting_sources: list
    contradicting_sources: list
    curated_count: int
    live_count: int


class VerifyVideoResponse(BaseModel):
    video_id: str
    transcript_char_count: int
    claims_found: int
    results: List[ClaimResult]


@app.get("/health")
def health():
    return {"message": "Misinformation Detection API is running."}


@app.post("/verify", response_model=VerifyResponse)
def verify_claim(request: VerifyRequest):
    claim = request.claim.strip()

    if not claim:
        raise HTTPException(status_code=400, detail="Claim cannot be empty.")

    try:
        ml_result = predict_claim(claim)
        retrieval_result = get_combined_evidence(claim)
        llm_result = generate_explanation_consistent(
            claim=claim,
            ml_verdict=ml_result["verdict"],
            ml_confidence=ml_result["confidence"],
            evidence_list=retrieval_result["evidence"]
        )

        return VerifyResponse(
            claim=claim,
            ml_verdict=ml_result["verdict"],
            ml_confidence=ml_result["confidence"],
            evidence=retrieval_result["evidence"],
            has_relevant_evidence=retrieval_result["has_relevant_evidence"],
            grounded_verdict=llm_result["grounded_verdict"],
            explanation=llm_result["explanation"],
            supporting_sources=llm_result["supporting_sources"],
            contradicting_sources=llm_result["contradicting_sources"]
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@app.post("/verify-video", response_model=VerifyVideoResponse)
def verify_video(request: VerifyVideoRequest):
    url = request.url.strip()

    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty.")

    transcript_result = get_transcript(url)

    if not transcript_result["success"]:
        raise HTTPException(status_code=400, detail=transcript_result["error"])

    transcript = transcript_result["transcript"]
    video_id = transcript_result["video_id"]

    claims_result = extract_claims(transcript)

    if not claims_result["success"]:
        raise HTTPException(status_code=500, detail="Claim extraction failed: " + str(claims_result["error"]))

    claims = claims_result["claims"]

    results = []

    for claim in claims:
        try:
            ml_result = predict_claim(claim)
            combined = get_combined_evidence(claim)
            llm_result = generate_explanation_consistent(
                claim=claim,
                ml_verdict=ml_result["verdict"],
                ml_confidence=ml_result["confidence"],
                evidence_list=combined["evidence"]
            )

            results.append(ClaimResult(
                claim=claim,
                ml_verdict=ml_result["verdict"],
                ml_confidence=ml_result["confidence"],
                evidence=combined["evidence"],
                has_relevant_evidence=combined["has_relevant_evidence"],
                grounded_verdict=llm_result["grounded_verdict"],
                explanation=llm_result["explanation"],
                supporting_sources=llm_result["supporting_sources"],
                contradicting_sources=llm_result["contradicting_sources"],
                curated_count=combined["curated_count"],
                live_count=combined["live_count"]
            ))
        except Exception as e:
            # One claim failing should not take down the whole video result
            results.append(ClaimResult(
                claim=claim,
                ml_verdict="Error",
                ml_confidence=0.0,
                evidence=[],
                has_relevant_evidence=False,
                grounded_verdict="Error",
                explanation="This claim could not be processed: " + str(e),
                supporting_sources=[],
                contradicting_sources=[],
                curated_count=0,
                live_count=0
            ))

    return VerifyVideoResponse(
        video_id=video_id,
        transcript_char_count=len(transcript),
        claims_found=len(claims),
        results=results
    )

from fastapi.staticfiles import StaticFiles

_FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app.mount("/", StaticFiles(directory=_FRONTEND_DIR, html=True), name="frontend")
