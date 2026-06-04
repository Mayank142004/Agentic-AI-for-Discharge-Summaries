import uuid
from datetime import datetime
from clinical_parser import ClinicalRecordParser

# In-memory store for flags
_flags_store = []

def reset_flags():
    global _flags_store
    _flags_store = []

def get_all_flags():
    return _flags_store

# 1. read_pdf
def read_pdf(file_path: str, page_num: int = None, max_retries: int = 3) -> str:
    """
    Extracts text from the PDF.
    If page_num is provided (1-indexed), returns text of that specific page.
    Otherwise, returns the entire concatenated document.
    """
    try:
        parser = ClinicalRecordParser(pdf_path=file_path)
        if page_num is not None:
            return parser.get_page_text(page_num, max_retries=max_retries)
        
        # Concatenate all pages
        all_pages = []
        # Get total pages from the underlying pdf if possible, else default to 71
        total_pages = 71
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                total_pages = len(pdf.pages)
        except Exception:
            pass
            
        for i in range(1, total_pages + 1):
            text = parser.get_page_text(i, max_retries=max_retries)
            all_pages.append(f"=== PAGE {i} ===\n{text}")
        return "\n\n".join(all_pages)
    except Exception as e:
        return f"[READ_FAILURE: {file_path}: {str(e)}]"

# 2. check_drug_interactions
KNOWN_INTERACTIONS = {
    frozenset(["metformin", "meropenem"]): {
        "severity": "minor",
        "description": "Meropenem may reduce metformin renal clearance; monitor renal function."
    },
    frozenset(["tramadol", "insulin"]): {
        "severity": "moderate",
        "description": "Tramadol may mask hypoglycemic symptoms; monitor GRBS closely."
    },
    frozenset(["lantus", "h.actrapid"]): {
        "severity": "minor",
        "description": "Concurrent basal-bolus insulin: risk of hypoglycemia; strict GRBS monitoring required."
    },
    frozenset(["lantus", "actrapid"]): {
        "severity": "minor",
        "description": "Concurrent basal-bolus insulin: risk of hypoglycemia; strict GRBS monitoring required."
    },
    frozenset(["levofloxacin", "ondansetron"]): {
        "severity": "major",
        "description": "Concurrent use of Levofloxacin (Zevof) and Ondansetron (Emeset) may increase the risk of QTc prolongation and serious cardiac arrhythmias (Torsades de Pointes). Monitor ECG and electrolytes closely."
    },
    frozenset(["zevof", "emeset"]): {
        "severity": "major",
        "description": "Concurrent use of Levofloxacin (Zevof) and Ondansetron (Emeset) may increase the risk of QTc prolongation and serious cardiac arrhythmias (Torsades de Pointes). Monitor ECG and electrolytes closely."
    }
}

def check_drug_interactions(drug_list: list[str]) -> dict:
    interactions = []
    warnings = []
    
    # Normalize drug names to lowercase and strip whitespaces/dosage forms
    normalized_drugs = []
    for d in drug_list:
        d_clean = d.lower().strip()
        # Extract base drug name from common formulations
        for word in d_clean.split():
            # strip punctuation
            w_clean = "".join(c for c in word if c.isalnum())
            if w_clean in ["tab", "inj", "caps", "syp", "tablet", "injection", "capsule", "mg", "ml", "mcg"]:
                continue
            if w_clean:
                normalized_drugs.append((w_clean, d))
                
    # Search for pairwise interactions
    for i in range(len(normalized_drugs)):
        for j in range(i + 1, len(normalized_drugs)):
            d1_normalized, d1_original = normalized_drugs[i]
            d2_normalized, d2_original = normalized_drugs[j]
            
            # Check exact or partial matches in keys
            for key in KNOWN_INTERACTIONS:
                key_list = list(key)
                # Check if both drugs match the key items (either as substrings or exact matches)
                match0 = (d1_normalized == key_list[0] or key_list[0] in d1_normalized) and \
                         (d2_normalized == key_list[1] or key_list[1] in d2_normalized)
                match1 = (d2_normalized == key_list[0] or key_list[0] in d2_normalized) and \
                         (d1_normalized == key_list[1] or key_list[1] in d1_normalized)
                         
                if match0 or match1:
                    rec = KNOWN_INTERACTIONS[key]
                    # Avoid duplicate records in list
                    dup = False
                    for existing in interactions:
                        if set(existing["drugs"]) == {d1_original, d2_original}:
                            dup = True
                            break
                    if not dup:
                        interactions.append({
                            "drugs": [d1_original, d2_original],
                            "severity": rec["severity"],
                            "description": rec["description"]
                        })
                        if rec["severity"] == "major":
                            warnings.append(f"⚠️ MAJOR INTERACTION: {d1_original} + {d2_original} ({rec['description']})")
                            
    return {"interactions": interactions, "warnings": warnings}

# 3. flag_for_clinician_review
def flag_for_clinician_review(reason: str, section: str, detail: str) -> dict:
    global _flags_store
    record = {
        "flag_id": f"FLAG-{str(uuid.uuid4())[:8].upper()}",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "reason": reason,
        "section": section,
        "detail": detail,
        "status": "open"
    }
    _flags_store.append(record)
    return record

# 4. validate_summary_completeness
REQUIRED_SECTIONS_UNDERSCORE = [
    "S1_PATIENT_DEMOGRAPHICS", "S2_ADMISSION_DISCHARGE_DATES",
    "S3_PRINCIPAL_DIAGNOSIS", "S4_SECONDARY_DIAGNOSES",
    "S5_HOSPITAL_COURSE", "S6_PROCEDURES", "S7_INVESTIGATIONS",
    "S8_MEDICATION_RECONCILIATION", "S9_ALLERGIES",
    "S10_DISCHARGE_CONDITION", "S11_DISCHARGE_MEDICATIONS",
    "S12_FOLLOW_UP", "S13_PENDING_RESULTS",
    "S14_CLINICIAN_FLAGS", "S15_CONFIDENCE_NOTES"
]

REQUIRED_SECTIONS_DOTS = [
    "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "S10", "S11", "S12", "S13", "S14", "S15"
]

def validate_summary_completeness(draft: dict) -> dict:
    """
    Checks if all 15 required sections are present and non-empty.
    Accepts keys starting with S1..S15 or exact underscore names.
    """
    missing_sections = []
    flagged_sections = []
    
    # We will check if draft contains keys for each section S1 to S15
    for idx, (sec_u, sec_d) in enumerate(zip(REQUIRED_SECTIONS_UNDERSCORE, REQUIRED_SECTIONS_DOTS)):
        # Try to find a matching key in the draft
        found_key = None
        for key in draft:
            key_clean = key.strip().replace(".", "").replace(" ", "_").upper()
            if key_clean == sec_u or key_clean.startswith(sec_d + "_") or key_clean == sec_d:
                found_key = key
                break
        
        if not found_key:
            missing_sections.append(sec_u)
        else:
            val = str(draft[found_key]).strip()
            if not val or val in ("", "[MISSING]", "[MISSING — CLINICIAN TO COMPLETE]", "[MISSING — iteration cap reached]"):
                # If it contains MISSING, we count it as empty/missing
                missing_sections.append(sec_u)
            if "[CONFLICT" in val:
                flagged_sections.append(sec_u)
                
    return {
        "complete": len(missing_sections) == 0,
        "missing_sections": missing_sections,
        "flagged_sections": flagged_sections
    }

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    print("Testing check_drug_interactions...")
    rep = check_drug_interactions(["TAB. RACIPER 40M", "TAB. EMESET 4mg", "TAB. ZEVOF 500mg"])
    print("Interactions:", rep)
    
    print("\nTesting validate_summary_completeness...")
    test_draft = {
        "S1_PATIENT_DEMOGRAPHICS": "Name: John Doe",
        "S2_ADMISSION_DISCHARGE_DATES": "26/02 to 03/03",
        "S3_PRINCIPAL_DIAGNOSIS": "DKA",
        "S4_SECONDARY_DIAGNOSES": "UTI",
        "S5_HOSPITAL_COURSE": "Admitted and treated.",
        "S6_PROCEDURES": "IV line",
        "S7_INVESTIGATIONS": "Labs done",
        "S8_MEDICATION_RECONCILIATION": "Table here",
        "S9_ALLERGIES": "NKDA",
        "S10_DISCHARGE_CONDITION": "Stable",
        "S11_DISCHARGE_MEDICATIONS": "Raciper",
        "S12_FOLLOW_UP": "Review in 7 days",
        "S13_PENDING_RESULTS": "Urine culture",
        "S14_CLINICIAN_FLAGS": "None",
        "S15_CONFIDENCE_NOTES": "100% confidence"
    }
    print("Completeness report:", validate_summary_completeness(test_draft))
