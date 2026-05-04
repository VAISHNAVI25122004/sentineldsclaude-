import os
import uuid
import time
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv() # Load .env variables

from backend.detector.pii_detector import PIIDetector
from backend.detector.entity_types import PIIEntityType
from backend.models.schemas import DetectRequest, DetectResponse, PIIEntityResponse
from backend.pipeline.csv_processor import CSVProcessor
from backend.pipeline.transformer import PIITransformer
from backend.policy.policy_loader import PolicyLoader
from backend.policy.policy_engine import PolicyEngine
from backend.audit.audit_storage import AuditStorage
from backend.audit.audit_logger import AuditLogger
from backend.audit.audit_models import AuditQueryFilters
from fastapi.responses import Response

from backend.gateway.llm_client import LLMClient, LLMProvider
from backend.gateway.prompt_sanitizer import PromptSanitizer
from backend.gateway.response_scanner import ResponseScanner
from backend.gateway.llm_gateway import LLMGateway

detector = PIIDetector()
transformer = PIITransformer()

policy_loader = PolicyLoader()
default_policy = policy_loader.load_from_yaml("backend/policy/default_policy.yaml")
policy_engine = PolicyEngine(default_policy)

csv_processor = CSVProcessor(detector=detector, transformer=transformer, policy_engine=policy_engine)

os.makedirs("uploads", exist_ok=True)
job_reports = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the spacy model once on startup
    detector.load_model()
    
    # Initialize audit logging
    storage = AuditStorage()
    logger = AuditLogger(storage)
    logger.log_system_start("default")
    
    # Initialize LLM Gateway
    provider = os.getenv("LLM_PROVIDER", "mock")
    api_key = os.getenv("OPENAI_API_KEY")
    
    llm_client = LLMClient(provider=LLMProvider(provider), api_key=api_key)
    sanitizer = PromptSanitizer(detector, transformer, policy_engine)
    scanner = ResponseScanner(detector)
    
    gateway = LLMGateway(sanitizer, scanner, llm_client, logger, policy_engine)
    
    app.state.audit_storage = storage
    app.state.audit_logger = logger
    app.state.llm_gateway = gateway
    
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

@app.post("/api/v1/csv/scan")
async def scan_csv(file: UploadFile = File(...)):
    temp_path = f"uploads/{uuid.uuid4()}_{file.filename}"
    with open(temp_path, "wb") as f:
        f.write(await file.read())
        
    try:
        report = csv_processor.scan_only(temp_path)
        # Log audit entry
        app.state.audit_logger.log_csv_scan(file.filename, report)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
    return report

@app.post("/api/v1/csv/process")
async def process_csv(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    input_path = f"uploads/{job_id}_input_{file.filename}"
    output_path = f"uploads/{job_id}_output_{file.filename}"
    
    with open(input_path, "wb") as f:
        f.write(await file.read())
        
    try:
        report = csv_processor.process(input_path, output_path)
        job_reports[job_id] = report
        
        background_tasks.add_task(os.remove, input_path)
        
        response = FileResponse(output_path, media_type="text/csv", filename=f"clean_{file.filename}")
        response.headers["X-Job-ID"] = job_id
        response.headers["X-Processing-Report"] = report.model_dump_json()
        
        # Log audit entry
        app.state.audit_logger.log_csv_process(file.filename, report)
        
        return response
    except Exception as e:
        if os.path.exists(input_path):
            os.remove(input_path)
        raise e

@app.get("/api/v1/csv/report/{job_id}")
async def get_csv_report(job_id: str):
    if job_id not in job_reports:
        raise HTTPException(status_code=404, detail="Report not found")
    return job_reports[job_id]

@app.get("/api/v1/policy")
async def get_policy():
    return policy_engine.policy

@app.post("/api/v1/policy/validate")
async def validate_policy(policy_data: dict):
    try:
        policy = policy_loader.load_from_dict(policy_data)
        result = policy_loader.validate(policy)
        return result
    except Exception as e:
        return {"is_valid": False, "errors": [str(e)], "warnings": []}

@app.post("/api/v1/policy/evaluate")
async def evaluate_policy(scan_report_data: dict):
    from backend.pipeline.csv_processor import ScanReport
    report = ScanReport(**scan_report_data)
    eval_res = policy_engine.evaluate_dataset_risk(report)
    return eval_res

@app.get("/api/v1/audit/recent")
async def get_recent_audit(limit: int = 50):
    return app.state.audit_storage.get_recent(limit)

@app.get("/api/v1/audit/summary")
async def get_audit_summary(days: int = 7):
    return app.state.audit_storage.get_summary(days)

@app.get("/api/v1/audit/export")
async def export_audit():
    csv_content = app.state.audit_storage.export_to_csv_string()
    filename = f"audit_log_{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.post("/api/v1/audit/query")
async def query_audit(filters: AuditQueryFilters):
    return app.state.audit_storage.query(filters)

@app.post("/api/v1/gateway/chat")
async def gateway_chat(request: dict):
    prompt = request.get("prompt")
    system_prompt = request.get("system_prompt")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    return app.state.llm_gateway.process(prompt, system_prompt)

@app.post("/api/v1/gateway/scan-only")
async def gateway_scan_only(request: dict):
    prompt = request.get("prompt")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    return app.state.llm_gateway.sanitizer.sanitize(prompt)

@app.get("/api/v1/gateway/status")
async def gateway_status():
    gateway = app.state.llm_gateway
    return {
        "provider": gateway.llm_client.provider.value,
        "model": gateway.llm_client.model,
        "is_configured": gateway.llm_client.provider == LLMProvider.MOCK or bool(gateway.llm_client.api_key),
        "mock_mode": gateway.llm_client.provider == LLMProvider.MOCK
    }

from datetime import datetime
