from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import time

from backend.detector.pii_detector import PIIDetector
from backend.detector.entity_types import PIIEntityType
from backend.models.schemas import DetectRequest, DetectResponse, PIIEntityResponse

detector = PIIDetector()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the spacy model once on startup
    detector.load_model()
    yield

app = FastAPI(title="Sentinel-DS API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": detector.nlp is not None,
        "version": "1.0.0"
    }

@app.get("/api/v1/entity-types")
async def get_entity_types():
    return [
        {
            "type": entity.name,
            "sensitivity_level": entity.sensitivity_level
        }
        for entity in PIIEntityType
    ]

@app.post("/api/v1/detect", response_model=DetectResponse)
async def detect_pii(request: DetectRequest):
    if not request.text or request.text.strip() == "":
        raise HTTPException(status_code=422, detail="Text cannot be empty")

    result = detector.detect(request.text)

    response_entities = []
    for ent in result.entities:
        val = ent.value if request.include_values else "[REDACTED]"
        response_entities.append(PIIEntityResponse(
            entity_type=ent.entity_type,
            value=val,
            confidence=ent.confidence,
            detection_source=ent.detection_source
        ))

    return DetectResponse(
        entity_count=len(response_entities),
        risk_score=result.risk_score,
        risk_level=result.risk_level,
        entities=response_entities
    )
