from fastapi import FastAPI, UploadFile, File, HTTPException, Body, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os
import json
import shutil
import uuid
from typing import List, Optional

# Import our existing scripts
from dscribe_agent import DscribeAgent
from dr_reviewer import DrReviewer
from orchestrator import Orchestrator
import document_parser

app = FastAPI(title="Dscribe Medical AI Backend")

# Allow CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files statically
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ─────────────────────────────────────────
#  In-memory patient store (rich objects)
# ─────────────────────────────────────────
patients_db = [
    {
        "mrn": "patient_1",
        "name": "John Doe",
        "age": 62,
        "gender": "Male",
        "dob": "1962-03-15",
        "ward": "Cardiology",
        "bed": "C-204",
        "daysAdmitted": 4,
        "admissionDate": "2025-05-30",
        "attendingPhysician": "Dr. Sarah Chen",
        "status": "Pending Summary",
        "diagnoses": [
            "Non-ST elevation myocardial infarction (NSTEMI)",
            "Hypertension",
            "Type 2 Diabetes Mellitus"
        ],
        "allergies": ["Penicillin", "Sulfa drugs"],
        "medications": [
            {"name": "Aspirin", "dose": "81mg", "frequency": "Once daily", "route": "Oral", "status": "active"},
            {"name": "Metoprolol", "dose": "25mg", "frequency": "Twice daily", "route": "Oral", "status": "active"},
            {"name": "Atorvastatin", "dose": "40mg", "frequency": "Once daily at night", "route": "Oral", "status": "active"},
            {"name": "Heparin", "dose": "5000 units", "frequency": "Every 8 hours", "route": "Subcutaneous", "status": "active"},
        ],
        "treatments": [
            {"type": "Procedure", "name": "Coronary angiography", "date": "2025-05-31", "notes": "LAD 70% stenosis identified"},
            {"type": "Monitoring", "name": "Continuous cardiac monitoring", "date": "2025-05-30", "notes": ""},
            {"type": "Diet", "name": "Low-sodium cardiac diet", "date": "2025-05-30", "notes": ""},
        ],
        "missingFields": ["Discharge disposition", "Follow-up appointment date", "Weight on discharge"],
        "notes": "",
        "documents": [],
        "hasSummary": False,
        "summaryDraft": None,
        "isParsing": False,
        "futureTreatment": "",
        "dischargeAdvice": "",
    },
    {
        "mrn": "patient_2",
        "name": "Jane Smith",
        "age": 45,
        "gender": "Female",
        "dob": "1980-08-22",
        "ward": "Neurology",
        "bed": "N-108",
        "daysAdmitted": 2,
        "admissionDate": "2025-06-01",
        "attendingPhysician": "Dr. Robert Patel",
        "status": "Pending Summary",
        "diagnoses": [
            "Ischemic stroke, right MCA territory",
            "Atrial fibrillation",
            "Hyperlipidemia"
        ],
        "allergies": ["Latex"],
        "medications": [
            {"name": "Apixaban", "dose": "5mg", "frequency": "Twice daily", "route": "Oral", "status": "active"},
            {"name": "Rosuvastatin", "dose": "20mg", "frequency": "Once daily", "route": "Oral", "status": "active"},
        ],
        "treatments": [
            {"type": "Therapy", "name": "Physical therapy", "date": "2025-06-02", "notes": "Daily sessions for motor rehabilitation"},
            {"type": "Therapy", "name": "Speech therapy", "date": "2025-06-02", "notes": ""},
            {"type": "Monitoring", "name": "Continuous EEG monitoring", "date": "2025-06-01", "notes": ""},
        ],
        "missingFields": ["Family history", "Pre-admission functional status", "tPA eligibility assessment"],
        "notes": "",
        "documents": [],
        "hasSummary": False,
        "summaryDraft": None,
        "isParsing": False,
        "futureTreatment": "",
        "dischargeAdvice": "",
    }
]

def find_patient(mrn: str):
    for p in patients_db:
        if p["mrn"] == mrn:
            return p
    return None

# ─────────────────────────────────────────
#  Patient endpoints
# ─────────────────────────────────────────

@app.get("/api/patients")
async def get_patients():
    # Return summary cards (no huge doc arrays)
    cards = []
    for p in patients_db:
        cards.append({k: v for k, v in p.items() if k != "documents"})
    return {"patients": cards}

@app.get("/api/patients/{patient_id}")
async def get_patient(patient_id: str):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return p

class NewPatientRequest(BaseModel):
    name: str
    age: int
    gender: str
    dob: str
    ward: str
    bed: str
    admissionDate: str
    attendingPhysician: str
    diagnoses: List[str] = []
    allergies: List[str] = []

@app.post("/api/patients")
async def create_patient(req: NewPatientRequest):
    mrn = f"patient_{uuid.uuid4().hex[:6]}"
    new_patient = {
        "mrn": mrn,
        "name": req.name,
        "age": req.age,
        "gender": req.gender,
        "dob": req.dob,
        "ward": req.ward,
        "bed": req.bed,
        "daysAdmitted": 0,
        "admissionDate": req.admissionDate,
        "attendingPhysician": req.attendingPhysician,
        "status": "Pending Summary",
        "diagnoses": req.diagnoses,
        "allergies": req.allergies,
        "medications": [],
        "treatments": [],
        "missingFields": ["Discharge disposition", "Follow-up appointment date"],
        "notes": "",
        "documents": [],
        "hasSummary": False,
        "summaryDraft": None,
        "isParsing": False,
        "futureTreatment": "",
        "dischargeAdvice": "",
    }
    patients_db.append(new_patient)
    return new_patient

@app.delete("/api/patients/{patient_id}")
async def delete_patient(patient_id: str):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    # Mutate in-place to keep the module-level list reference intact
    patients_db[:] = [x for x in patients_db if x["mrn"] != patient_id]
    return {"message": "Patient deleted"}

class PatientNotesUpdate(BaseModel):
    notes: str

@app.patch("/api/patients/{patient_id}/notes")
async def update_notes(patient_id: str, req: PatientNotesUpdate):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    p["notes"] = req.notes
    return {"message": "Notes updated"}

# ─────────────────────────────────────────
#  Medications
# ─────────────────────────────────────────

class MedicationRequest(BaseModel):
    name: str
    dose: str
    frequency: str
    route: str
    status: str = "active"

@app.post("/api/patients/{patient_id}/medications")
async def add_medication(patient_id: str, req: MedicationRequest):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    med = req.dict()
    p["medications"].append(med)
    return med

@app.delete("/api/patients/{patient_id}/medications/{med_index}")
async def delete_medication(patient_id: str, med_index: int):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    if med_index < 0 or med_index >= len(p["medications"]):
        raise HTTPException(status_code=400, detail="Invalid medication index")
    removed = p["medications"].pop(med_index)
    return {"message": "Medication removed", "removed": removed}

# ─────────────────────────────────────────
#  Treatments
# ─────────────────────────────────────────

class TreatmentRequest(BaseModel):
    type: str
    name: str
    date: str
    notes: str = ""

@app.post("/api/patients/{patient_id}/treatments")
async def add_treatment(patient_id: str, req: TreatmentRequest):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    treatment = req.dict()
    p["treatments"].append(treatment)
    return treatment

@app.delete("/api/patients/{patient_id}/treatments/{tx_index}")
async def delete_treatment(patient_id: str, tx_index: int):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    if tx_index < 0 or tx_index >= len(p["treatments"]):
        raise HTTPException(status_code=400, detail="Invalid treatment index")
    removed = p["treatments"].pop(tx_index)
    return {"message": "Treatment removed", "removed": removed}

# ─────────────────────────────────────────
#  Missing fields
# ─────────────────────────────────────────

class MissingFieldUpdate(BaseModel):
    field: str
    value: str

@app.post("/api/patients/{patient_id}/resolve-missing")
async def resolve_missing_field(patient_id: str, req: MissingFieldUpdate):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    if req.field in p["missingFields"]:
        p["missingFields"].remove(req.field)
    return {"message": f"Field '{req.field}' resolved", "remaining": p["missingFields"]}

# ─────────────────────────────────────────
#  Document upload
# ─────────────────────────────────────────

@app.post("/api/upload/{patient_id}")
async def upload_document(
    patient_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    label: str = "Medical Record",
):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    upload_dir = os.path.join("uploads", patient_id)
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:8]}_{file.filename}"
    file_path = os.path.join(upload_dir, safe_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Normalize path separators so JSON / frontend can handle them
    normalized_path = file_path.replace("\\", "/")
    doc_entry = {
        "filename": safe_name,
        "original_name": file.filename,
        "label": label,
        "path": normalized_path,
        "url": f"/uploads/{patient_id}/{safe_name}",
        "size": os.path.getsize(file_path),
    }
    p["documents"].append(doc_entry)
    
    p["isParsing"] = True
    background_tasks.add_task(process_document_background, patient_id, normalized_path)

    return {"message": "File uploaded successfully", "document": doc_entry}

def process_document_background(patient_id: str, file_path: str):
    print(f"[Background] Starting extraction for patient {patient_id} on {file_path}")
    extracted_data = document_parser.parse_patient_document(file_path)
    
    p = find_patient(patient_id)
    if not p:
        return
        
    # Merge extracted details
    if extracted_data.get("diagnoses"):
        for diag in extracted_data["diagnoses"]:
            if diag not in p["diagnoses"]:
                p["diagnoses"].append(diag)
                
    if extracted_data.get("allergies"):
        for alg in extracted_data["allergies"]:
            if alg not in p["allergies"]:
                p["allergies"].append(alg)
                
    if extracted_data.get("medications"):
        p["medications"].extend(extracted_data["medications"])
        
    if extracted_data.get("treatments"):
        p["treatments"].extend(extracted_data["treatments"])
        
    if extracted_data.get("demographics"):
        demo = extracted_data["demographics"]
        if demo.get("age"): p["age"] = demo["age"]
        if demo.get("gender"): p["gender"] = demo["gender"]
        if demo.get("dob"): p["dob"] = demo["dob"]
        if demo.get("admissionDate"): p["admissionDate"] = demo["admissionDate"]

    if extracted_data.get("future_treatment_plan"):
        p["futureTreatment"] = extracted_data["future_treatment_plan"]

    if extracted_data.get("discharge_advice"):
        p["dischargeAdvice"] = extracted_data["discharge_advice"]
        
    # Auto-generate summary using local Ollama model
    print(f"[Background] Starting summary auto-generation for {patient_id}")
    correction_memory = []
    iter_dir = os.path.join("iteration_data", "webapp_run", patient_id)
    os.makedirs(iter_dir, exist_ok=True)

    agent = DscribeAgent(
        patient_id=patient_id,
        file_paths=[file_path],
        correction_memory=correction_memory,
        use_ollama=True,
        ollama_model="llama3:latest"
    )

    trace, draft = agent.run()

    draft_path = os.path.join(iter_dir, f"{patient_id}_draft_summary.md")
    trace_path = os.path.join(iter_dir, f"{patient_id}_step_trace.json")

    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(draft)
    with open(trace_path, "w", encoding="utf-8") as f:
        json.dump(trace, f, indent=2)

    p["status"] = "Draft Ready"
    p["hasSummary"] = True
    p["summaryDraft"] = draft
        
    p["isParsing"] = False
    print(f"\n=======================================================")
    print(f"      AGENT DISCHARGE SUMMARY FOR {patient_id}       ")
    print(f"=======================================================\n")
    print(draft)
    print(f"\n=======================================================\n")
    print(f"[Background] Extraction and summary generation finished for {patient_id}")

@app.get("/api/patients/{patient_id}/documents")
async def get_documents(patient_id: str):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"documents": p["documents"]}

@app.delete("/api/patients/{patient_id}/documents/{doc_index}")
async def delete_document(patient_id: str, doc_index: int):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    if doc_index < 0 or doc_index >= len(p["documents"]):
        raise HTTPException(status_code=400, detail="Invalid document index")
    removed = p["documents"].pop(doc_index)
    # Try to delete actual file
    try:
        if os.path.exists(removed["path"]):
            os.remove(removed["path"])
    except Exception:
        pass
    return {"message": "Document removed"}

# ─────────────────────────────────────────
#  Agent summary generation
# ─────────────────────────────────────────

class GenerateRequest(BaseModel):
    file_paths: Optional[List[str]] = None   # If omitted, auto-resolved from patient docs
    use_ollama: bool = False
    ollama_model: str = "llama3:latest"

@app.get("/api/ollama/models")
async def get_ollama_models():
    import urllib.request
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m["name"] for m in data.get("models", [])]
            return {"models": models}
    except Exception as e:
        print(f"Ollama offline or tags error: {e}")
        return {"models": [], "warning": "Ollama is not running locally"}

@app.post("/api/generate/{patient_id}")
async def generate_summary(patient_id: str, req: GenerateRequest):
    p = find_patient(patient_id)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    p["status"] = "Processing"

    # Resolve file_paths: prefer what the client sent, else fall back to patient's stored docs
    if req.file_paths:
        file_paths = req.file_paths
    else:
        file_paths = [doc["path"] for doc in p.get("documents", [])]

    # Validate paths exist; filter out stale ones
    valid_paths = [fp for fp in file_paths if os.path.exists(fp)]

    # If no valid paths at all, run simulation on a fallback dummy path
    if not valid_paths:
        print(f"[WARNING] No valid file paths found for {patient_id}. Running agent in simulation mode with default path.")
        valid_paths = [p.get("documents", [{}])[0].get("path", "patient_file.pdf") if p.get("documents") else "patient_file.pdf"]

    correction_memory = []
    iter_dir = os.path.join("iteration_data", "webapp_run", patient_id)
    os.makedirs(iter_dir, exist_ok=True)

    agent = DscribeAgent(
        patient_id=patient_id,
        file_paths=valid_paths,
        correction_memory=correction_memory,
        use_ollama=req.use_ollama,
        ollama_model=req.ollama_model
    )

    trace, draft = agent.run()

    draft_path = os.path.join(iter_dir, f"{patient_id}_draft_summary.md")
    trace_path = os.path.join(iter_dir, f"{patient_id}_step_trace.json")

    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(draft)
    with open(trace_path, "w", encoding="utf-8") as f:
        json.dump(trace, f, indent=2)

    p["status"] = "Draft Ready"
    p["hasSummary"] = True
    p["summaryDraft"] = draft

    return {"message": "Generation complete", "draft_path": draft_path, "trace_path": trace_path}

@app.get("/api/summary/{patient_id}")
async def get_summary(patient_id: str):
    p = find_patient(patient_id)
    if p and p.get("summaryDraft"):
        return {"draft": p["summaryDraft"]}

    paths_to_try = [
        os.path.join("iteration_data", "webapp_run", patient_id, f"{patient_id}_draft_summary.md"),
        os.path.join("iteration_data", "iteration_3", patient_id, f"{patient_id}_draft_summary_iter3.md"),
        os.path.join("iteration_data", "iteration_2", patient_id, f"{patient_id}_draft_summary_iter2.md"),
        os.path.join("iteration_data", "iteration_1", patient_id, f"{patient_id}_draft_summary_iter1.md")
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            return {"draft": content}

    raise HTTPException(status_code=404, detail="Summary not found")

@app.get("/api/trace/{patient_id}")
async def get_trace(patient_id: str):
    paths_to_try = [
        os.path.join("iteration_data", "webapp_run", patient_id, f"{patient_id}_step_trace.json"),
        os.path.join("iteration_data", "iteration_3", patient_id, f"{patient_id}_step_trace_iter3.json"),
        os.path.join("iteration_data", "iteration_2", patient_id, f"{patient_id}_step_trace_iter2.json"),
        os.path.join("iteration_data", "iteration_1", patient_id, f"{patient_id}_step_trace_iter1.json")
    ]

    for path in paths_to_try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = json.load(f)
            return {"trace": content}

    raise HTTPException(status_code=404, detail="Trace not found")

@app.get("/api/metrics")
async def get_metrics():
    metrics = [
        {"iteration": 1, "reward": 60, "sec_acc": 50, "edit_dist": 80},
        {"iteration": 2, "reward": 85, "sec_acc": 90, "edit_dist": 30},
        {"iteration": 3, "reward": 100, "sec_acc": 100, "edit_dist": 0}
    ]
    return {"metrics": metrics}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
