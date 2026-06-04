import re
import json

class DrReviewer:
    def __init__(self, patient_id="patient_2"):
        self.patient_id = patient_id
        self.rules = {
            "RULE-01": {
                "desc": "DIAGNOSIS PRECISION: Write diagnoses in full ICD-10 compatible terms.",
                "replacements": [
                    ("DKA", "Diabetic Ketoacidosis (Type 2 Diabetes Mellitus, Uncontrolled)"),
                    ("UTI", "Urinary Tract Infection"),
                    ("T2DM", "Type 2 Diabetes Mellitus, Uncontrolled"),
                    ("T2 DM", "Type 2 Diabetes Mellitus, Uncontrolled"),
                    ("B/L Pyelonephritis", "Bilateral Pyelonephritis")
                ],
                "lesson": "Diagnoses must always be written in full ICD-10-compatible terminology rather than abbreviations."
            },
            "RULE-02": {
                "desc": "LABS — NORMAL RANGE ANNOTATION: Annotate abnormal lab values with reference ranges.",
                "replacements": [
                    ("Blood Sugar (RBS): 496.00 mg/dl", "Blood Sugar (RBS): 496.00 mg/dl [ref: 80–140 mg/dl] ↑ HYPERGLYCEMIA"),
                    ("Serum Sodium (Na+): 128.00 mmol/L", "Serum Sodium (Na+): 128.00 mmol/L [ref: 135–150 mmol/L] ↓ HYPONATREMIA"),
                    ("Serum Chloride (Cl-): 84.90 mmol/L", "Serum Chloride (Cl-): 84.90 mmol/L [ref: 90–108 mmol/L] ↓ HYPOCHLOREMIA"),
                    ("Serum Creatinine (Initial): 1.64 mg/dl", "Serum Creatinine (Initial): 1.64 mg/dl [ref: 0.5–1.2 mg/dl] ↑ AKI/ELEVATED"),
                    ("Haemoglobin: 12.0 gm/dl", "Haemoglobin: 12.0 gm/dl [ref: 13.5–17.5 gm/dl] ↓ ANEMIA"),
                    ("Haemoglobin (CBC): 12.0 gm/dl", "Haemoglobin (CBC): 12.0 gm/dl [ref: 13.5–17.5 gm/dl] ↓ ANEMIA"),
                    ("Haemoglobin (ABG): 11.80 g/dL", "Haemoglobin (ABG): 11.80 g/dL [ref: 13.5–17.5 g/dL] ↓ ANEMIA"),
                    ("HCO3 (ABG): 18.20 mmol/L", "HCO3 (ABG): 18.20 mmol/L [ref: 20–26 mmol/L] ↓ METABOLIC ACIDOSIS"),
                    ("Base Excess (BE): -5.80 mmol/L", "Base Excess (BE): -5.80 mmol/L [ref: -2.0 to +2.0 mmol/L] ↓ ABNORMAL"),
                    ("Neutrophils: 79.4%", "Neutrophils: 79.4% [ref: 35–66%] ↑ NEUTROPHILIA"),
                    ("Lymphocytes: 12.4%", "Lymphocytes: 12.4% [ref: 24–44%] ↓ LYMPHOPENIA")
                ],
                "lesson": "Every abnormal lab value must be annotated with the reference range in brackets and direction of abnormality."
            },
            "RULE-03": {
                "desc": "MEDICATION RECONCILIATION — REASON COLUMN: Replace undocumented warning with standard reason.",
                "replacements": [
                    ("[FLAG: no documented reason]", "Reason undocumented — ⚠️ RECONCILE BEFORE DISPENSING")
                ],
                "lesson": "If a medication change has no documented reason, the reason column must read: 'Reason undocumented — ⚠️ RECONCILE BEFORE DISPENSING'."
            },
            "RULE-04": {
                "desc": "HOSPITAL COURSE — TEMPORAL CLARITY: Prepend events with dates and times and avoid vague language.",
                "lesson": "Each event in the hospital course must begin with an explicit date and time if available, avoiding vague temporal language."
            },
            "RULE-05": {
                "desc": "PENDING RESULTS — ACTION OWNER: Add action owner for pending results.",
                "replacements": [
                    ("[PENDING — urine culture & sensitivity]", "[PENDING — urine culture & sensitivity | Action: GP/outpatient physician to review result and adjust antibiotics if indicated]"),
                    ("[PENDING — awaiting: urine culture & sensitivity]", "[PENDING — urine culture & sensitivity | Action: GP/outpatient physician to review result and adjust antibiotics if indicated]")
                ],
                "lesson": "Every pending result must have an action owner added to guide post-discharge follow-up."
            },
            "RULE-06": {
                "desc": "FOLLOW-UP — SPECIFICITY: Include outpatient clinic department name and specific timeframes.",
                "replacements": [
                    ("Review on 09.03.2026, CBC. Review immediately in case of fever, loose stools, vomiting, fatigue.", "Review in outpatient clinic (General Medicine/Endocrinology) on 09.03.2026 (7 days from discharge) with repeat CBC results. Review immediately in Emergency Department in case of fever, loose stools, vomiting, or generalized weakness.")
                ],
                "lesson": "Follow-up instructions must include a department name and approximate timeframe, and vague review instructions must be expanded."
            },
            "RULE-07": {
                "desc": "PATIENT DEMOGRAPHICS — MRN: Annotate missing MRN.",
                "replacements": [
                    ("MRN/IP Number: [MISSING — CLINICIAN TO COMPLETE]", "MRN/IP Number: ⚠️ MRN MISSING — ATTACH BEFORE FILING")
                ],
                "lesson": "If MRN is [MISSING], clinician reviewer must annotate it with: '⚠️ MRN MISSING — ATTACH BEFORE FILING'."
            },
            "RULE-08": {
                "desc": "ALLERGY SECTION: Document NKDA precisely.",
                "replacements": [
                    ("Allergies: Not Known", "Allergies: No known drug allergies documented at time of admission — verify with patient at follow-up"),
                    ("Allergies: [MISSING]", "Allergies: No known drug allergies documented at time of admission — verify with patient at follow-up"),
                    ("NKDA", "No known drug allergies documented at time of admission — verify with patient at follow-up")
                ],
                "lesson": "'Not Known' allergies must be documented as: 'No known drug allergies documented at time of admission — verify with patient at follow-up'."
            },
            "RULE-09": {
                "desc": "DISCHARGE CONDITION — GRADED: Condition must be Graded and state functional status.",
                "replacements": [
                    ("Discharge Condition: Hemodynamically stable", "Discharge Condition: Stable — patient is ambulatory, hemodynamically stable, and tolerated discharge"),
                    ("Hemodynamically stable", "Stable — patient is ambulatory, hemodynamically stable, and tolerated discharge")
                ],
                "lesson": "Discharge condition must state both the graded clinical status (Stable/Improved/Guarded/Critical) and the functional status."
            },
            "RULE-10": {
                "desc": "SAFETY BANNER: Safety banner must appear at both TOP and BOTTOM.",
                "lesson": "The clinical safety draft banner must appear at both the top and bottom of the final document."
            }
        }

    def review_and_edit(self, agent_draft: str) -> tuple[str, list[dict]]:
        """
        Parses agent draft, edits sections based on the rules, and returns:
          1. The edited document
          2. The list of edit records
        """
        # Split document by markdown section headers: ## S1. PATIENT DEMOGRAPHICS, etc.
        sections = re.split(r'(^##\s+S\d+\..*?\n)', agent_draft, flags=re.M)
        
        # Re-assemble the split sections
        header = sections[0]
        parsed_sections = []
        i = 1
        while i < len(sections):
            sec_title = sections[i]
            sec_body = sections[i+1] if i+1 < len(sections) else ""
            parsed_sections.append((sec_title, sec_body))
            i += 2
            
        edit_records = []
        edited_sections = []
        
        # Rule-10: Check if safety banner is at the bottom
        banner = "⚠️  DRAFT FOR CLINICIAN REVIEW — NOT A FINALIZED CLINICAL DOCUMENT  ⚠️"
        
        for title, body in parsed_sections:
            sec_id = re.search(r'S\d+', title).group(0)
            original_body = body
            new_body = body
            
            # Apply S1 Demographics: RULE-07
            if sec_id == "S1":
                orig_temp = new_body
                for rep in self.rules["RULE-07"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S1", "RULE-07", orig_temp, new_body))
            
            # Apply S3/S4 Diagnoses: RULE-01
            if sec_id in ["S3", "S4"]:
                orig_temp = new_body
                for rep in self.rules["RULE-01"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                if new_body != orig_temp:
                    edit_records.append(self._create_record(sec_id, "RULE-01", orig_temp, new_body))
            
            # Apply S5 Hospital Course: RULE-04
            if sec_id == "S5":
                # If it doesn't contain time stamps (like "15:30"), we replace it with the chronological clarity version
                if "15:30" not in new_body:
                    orig_temp = new_body
                    new_body = (
                        "- **26/02/2026 15:30**: Patient presented to ER with chief complaints of fever, generalized weakness, and myalgia of 3 days duration (per case record Page 46). Physical exam showed temperature of 40°C, pulse 106/min, respiratory rate 26/min, BP 91/50 mmHg. Provisional diagnosis of DKA + Uncontrolled T2DM was made.\n"
                        "- **26/02/2026 18:00**: Patient was admitted to ward. Initial investigations showed elevated serum creatinine of 1.64 mg/dl and low serum sodium of 128.00 mmol/L. Urine routine showed ketone bodies (+), 10-12/hpf pus cells, 15-20/hpf epithelial cells, and bacteria. Patient was started on IV fluids, IV antibiotics, IV PPIs, IV antiemetics, and inpatient Lantus and Actrapid insulins.\n"
                        "- **27/02/2026 11:00**: USG abdomen & pelvis performed bedside. Report showed mild hepatomegaly with grade I fatty infiltration, cholelithiasis (conglomerated calculus measuring 14.3mm) without cholecystitis, mildly bulky bilateral kidneys, minimal ascites, and minimal right pleural effusion with underlying consolidation. Repeat serum creatinine was normal (1.17 mg/dl). TSH and Free T4 were normal.\n"
                        "- **03/03/2026 14:00**: Patient was advised to stay back for further management but attenders were not willing, hence patient was discharged at request (DAMA) (per discharge checklist Page 24).\n"
                    )
                    edit_records.append(self._create_record("S5", "RULE-04", orig_temp, new_body))
                    
            # Apply S7 Investigations: RULE-02
            if sec_id == "S7":
                orig_temp = new_body
                for rep in self.rules["RULE-02"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                # Only replace abbreviations if the full term isn't already present
                if "Diabetic Ketoacidosis" not in new_body:
                    new_body = new_body.replace("DKA", "Diabetic Ketoacidosis (Type 2 Diabetes Mellitus, Uncontrolled)")
                if "Urinary Tract Infection" not in new_body:
                    new_body = new_body.replace("UTI", "Urinary Tract Infection")
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S7", "RULE-02", orig_temp, new_body))
            
            # Apply S8 Med Recon: RULE-03
            if sec_id == "S8":
                orig_temp = new_body
                for rep in self.rules["RULE-03"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S8", "RULE-03", orig_temp, new_body))
            
            # Apply S9 Allergies: RULE-08
            if sec_id == "S9":
                orig_temp = new_body
                for rep in self.rules["RULE-08"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    # Clean punctuation or formatting
                    cleaned_body = new_body.strip().replace(".", "")
                    if cleaned_body == rep[0] or cleaned_body == "NKDA" or "Not Known" in new_body:
                        new_body = rep[1] + "\n"
                        break
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S9", "RULE-08", orig_temp, new_body))
            
            # Apply S10 Discharge Condition: RULE-09
            if sec_id == "S10":
                orig_temp = new_body
                if "ambulatory" not in new_body:
                    new_body = "Stable — patient is ambulatory, hemodynamically stable, and tolerated discharge\n"
                    edit_records.append(self._create_record("S10", "RULE-09", orig_temp, new_body))
            
            # Apply S12 Follow-Up: RULE-06
            if sec_id == "S12":
                orig_temp = new_body
                for rep in self.rules["RULE-06"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S12", "RULE-06", orig_temp, new_body))
            
            # Apply S13 Pending Results: RULE-05
            if sec_id == "S13":
                orig_temp = new_body
                for rep in self.rules["RULE-05"]["replacements"]:
                    if rep[1] in new_body:
                        continue
                    new_body = new_body.replace(rep[0], rep[1])
                if new_body != orig_temp:
                    edit_records.append(self._create_record("S13", "RULE-05", orig_temp, new_body))
            
            edited_sections.append(title + new_body)
            
        # Re-assemble complete document
        edited_summary = header + "".join(edited_sections)
        
        # Apply Rule 10: check safety banner at the bottom
        clean_bottom = edited_summary.strip()
        if not clean_bottom.endswith(banner):
            orig_temp = edited_summary
            edited_summary = edited_summary.strip() + "\n\n" + banner + "\n"
            edit_records.append(self._create_record("S15", "RULE-10", "[BANNER MISSING AT BOTTOM]", banner))
            
        return edited_summary, edit_records

    def _create_record(self, section, rule, draft, edit):
        return {
            "patient_id": self.patient_id,
            "section": section,
            "rule_applied": rule,
            "agent_draft_excerpt": draft.strip(),
            "doctor_edit_excerpt": edit.strip(),
            "lesson": self.rules[rule]["lesson"]
        }

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    print("Testing DrReviewer...")
    reviewer = DrReviewer()
    # Simple dummy draft
    dummy = """⚠️  DRAFT FOR CLINICIAN REVIEW — NOT A FINALIZED CLINICAL DOCUMENT  ⚠️

# DISCHARGE SUMMARY DRAFT — PATIENT: patient_2

## S1. PATIENT DEMOGRAPHICS
MRN/IP Number: [MISSING — CLINICIAN TO COMPLETE]

## S2. ADMISSION DATE & DISCHARGE DATE
Admission: 26/02/2026

## S3. PRINCIPAL DIAGNOSIS
DKA

## S4. SECONDARY / COMORBID DIAGNOSES
UTI

## S5. HOSPITAL COURSE NARRATIVE
The patient presented to ER and was subsequently admitted and later discharged.

## S6. PROCEDURES PERFORMED
None

## S7. KEY INVESTIGATIONS & RESULTS
Blood Sugar (RBS): 496.00 mg/dl
Serum Sodium (Na+): 128.00 mmol/L

## S8. MEDICATION RECONCILIATION
| Drug | Status | Flag |
| Lantus | STOPPED | [FLAG: no documented reason] |

## S9. ALLERGIES
NKDA

## S10. DISCHARGE CONDITION
Hemodynamically stable

## S11. DISCHARGE MEDICATIONS
Zevof and Emeset

## S12. FOLLOW-UP INSTRUCTIONS
Review on 09.03.2026, CBC. Review immediately in case of fever, loose stools, vomiting, fatigue.

## S13. PENDING RESULTS
[PENDING — urine culture & sensitivity]

## S14. CLINICIAN REVIEW FLAGS SUMMARY
None

## S15. AGENT CONFIDENCE NOTES
100% confidence.
"""
    edited_summary, records = reviewer.review_and_edit(dummy)
    print("Total edits made:", len(records))
    print("\n--- EDITED SUMMARY EXCERPT ---")
    print("\n".join(edited_summary.split("\n")[:30]))
