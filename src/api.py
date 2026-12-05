import os
import sys
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from predict import load_detector, inspect_url

app = FastAPI(
    title="SENTINEL AI — Phishing Detection API",
    version="1.0.0",
    description="Real-time URL, email, SMS, and HTML phishing detection powered by PyTorch PhishingNeuralNet.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = os.getenv("SENTINEL_API_KEY", "sentinel-dev-key-2026")
_bundle = None


def get_bundle():
    global _bundle
    if _bundle is None:
        _bundle = load_detector()
    return _bundle


class ScanRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok", "model": "PhishingNeuralNet"}


@app.post("/predict")
def predict(req: ScanRequest, x_api_key: str = Header(default=None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")

    target = req.text.strip()
    if not target:
        raise HTTPException(status_code=400, detail="Field 'text' must not be empty")

    res = inspect_url(target, get_bundle())
    prob = res["phishing_probability"]
    tier = "PHISHING" if prob >= 60 else ("SUSPICIOUS" if prob >= 35 else "SAFE")
    return {
        "verdict": tier,
        "prediction": res["prediction"],
        "label": res["label"],
        "confidence": res["confidence"],
        "phishing_probability": prob,
        "extracted_features": res["extracted_features"],
    }
