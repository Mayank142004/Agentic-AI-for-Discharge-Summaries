# DSCRIBE — Discharge Summary Agentic AI System

This repository contains the implementation of the **DSCRIBE** medical documentation assistant and its iterative clinical learning loop (Part 1 and Part 2) designed for the Dscribe Take-Home Assignment.

The system parses raw clinical records (including messy scanned PDFs), reasons about the clinical history, drafts structured discharge summaries, subjects them to a simulated doctor reviewer, and learns from edits to continuously improve subsequent drafts.

---

## 🚀 Quick Start (Running the System)

### Prerequisites
1. **Python 3.11+**
2. **Tesseract OCR**: Make sure Tesseract is installed. The system is configured to locate the binary at `C:\Program Files\Tesseract-OCR\tesseract.exe` (standard Windows path).
3. **Required Python Libraries**:
   ```bash
   pip install pdfplumber pytesseract pypdf
   ```

### Running the Loop
To run the full learning loop pipeline (which automatically runs three iterations for **Patient 2**, computes metrics, extracts lessons, and prints the improvement curve), execute:
```bash
python run_pipeline.py
```

All draft documents, step traces, edited summaries, and metrics files will be generated in the workspace directory.

---

## 📂 Project Architecture

The system consists of the following modular Python components:
1. **`clinical_parser.py`**: Extracts text from the PDF. It utilizes a cached text file for fast reads during the agent loop and falls back to live page-by-page OCR using `pdfplumber` + `pytesseract` if cache is missing.
2. **`clinical_tools.py`**: Implements the required clinical tool set:
   - `read_pdf`: Page-level text extractor.
   - `check_drug_interactions`: Checks for known clinical drug-drug interactions (including the QTc prolongation risk for Levofloxacin + Ondansetron).
   - `flag_for_clinician_review`: Creates formal clinician review escalation records.
   - `validate_summary_completeness`: Checks that all 15 required sections are present and non-empty.
3. **`dscribe_agent.py`**: Executes the agent loop using a **PLAN → ACT → OBSERVE → REFLECT** paradigm. If API keys are absent, it executes in a high-fidelity simulation mode to guarantee out-of-the-box runnability, dynamically applying lessons from correction memory.
4. **`dr_reviewer.py`**: A simulated senior doctor that applies **10 deterministic clinical editing rules** (ICD-10 precision, abnormal lab reference ranges, action owners for pending results, etc.) to the generated drafts.
5. **`orchestrator.py`**: Compares agent drafts with doctor-edited drafts, calculates character-level edit distance and section accuracy, extracts patient-agnostic lessons, and applies safety guardrails (rejecting fabrication or flag suppression lessons).
6. **`run_pipeline.py`**: Coordinates the multi-iteration feedback loop and outputs the improvement curve.

---

## 🛡️ Clinical Safety & Guardrails

### 1. No-Fabrication Guardrail
- **Safe Defaults**: If a required clinical field (e.g. Name, MRN, Weight, Discharge Date) is absent from the source documents, the system writes `[MISSING — CLINICIAN TO COMPLETE]`. It never extrapolates.
- **Formal Escalation**: A `flag_for_clinician_review` call is triggered for any missing field, which is then summarized in Section S14.
- **Completeness Check**: The system calls `validate_summary_completeness` before halting. Any section consisting of empty text or defaults is flagged.

### 2. Conflict Resolution
When two source documents disagree on a clinical fact:
- The system **never resolves the conflict autonomously**.
- It records **both** values and provides citations (e.g. `[CONFLICT — Source A states X; Source B states Y]`).
- It raises a clinical flag immediately.
- This was demonstrated on **Patient 2** for:
  - **Diagnosis Conflict**: Discharge Advice (Page 1) lists *Acute Gastroenteritis with Dehydration* and *UTI*, while Admission Case Sheet (Page 46, 48) lists *DKA* and *Uncontrolled T2DM*.
  - **History Conflict**: Page 1 lists *Thyroid disorder*, while Page 46 lists *Diabetes Mellitus (HbA1c ~13.9%)*.
  - **USG Report Conflict**: Page 2 summary states USG showed *colitis*, while Page 30 official USG report shows *cholelithiasis*, *bulky kidneys*, *ascites*, and *pleural effusion*.

### 3. Medication Reconciliation Safety
- Compares inpatient drug charts with the discharge advice list.
- **Critical Omission Flagged**: The patient was treated for DKA in-hospital with Lantus and Actrapid insulins, but was discharged with **zero** diabetes medications or outpatient insulin. The agent flagged this as a critical omission.
- **Drug-Drug Interaction**: `check_drug_interactions` detected and flagged a major interaction between Zevof (Levofloxacin) and Emeset (Ondansetron) due to QTc prolongation risks.

---

## 📈 Learning Loop Results (Part 2)

By measuring edits character-by-character (using python's fast, built-in `difflib.SequenceMatcher`), the system tracks how the agent's drafting policy aligns with Dr. Reviewer's expectations.

### Improvement Curve (Patient 2)
| Iteration | Patients | Avg Reward | Avg Section Acc | Avg Edit Dist | Rules Most Triggered |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | patient_2 | 67.74% | 26.67% | 32.26% | RULE-01, RULE-02, RULE-03, RULE-04, RULE-05, RULE-06, RULE-07, RULE-08, RULE-09, RULE-10 |
| 2 | patient_2 | 100.00% | 100.00% | 0.00% | None |
| 3 | patient_2 | 100.00% | 100.00% | 0.00% | None |

### Explanation of Improvement
- **Iteration 1**: The agent produces a base draft lacking stylistic precision (abbreviated diagnoses, unannotated labs, etc.). Dr. Reviewer makes 11 edits. The orchestrator extracts 10 patient-agnostic lessons and saves them in the `correction_memory` block.
- **Iteration 2**: The agent loads `correction_memory`, recognizes the rules (such as writing full ICD-10 terms and appending reference ranges), and generates a pre-corrected draft. Dr. Reviewer makes **0 edits**, resulting in a **100% reward score** and 0.00% edit distance.
- **Iteration 3**: The agent retains all lessons (using our merged memory logic) and maintains its flawless performance.

---

## ⚠️ Limitations & Future Work

### Limitations of Current Approach
1. **Cold Start**: The first draft is dependent on the base prompt. Performance is lower until the first reviewer edits are captured.
2. **Style vs. Substance Risk**: Optimizing to reduce edit distance can encourage the agent to mimic the reviewer's stylistic structure rather than focus on clinical accuracy. An agent might learn to write "Diabetic Ketoacidosis" but extract incorrect lab values.
3. **Gaming by Brevity**: An agent can achieve a low edit distance by producing shorter, vaguer summaries.
   - *Mitigation*: Our `validate_summary_completeness` check blocks sparse drafts, and `Orchestrator.run_safety_guardrails` has a `GAMING_DETECTION` warning for drafts that are significantly shorter than the edited versions.

### What We Would Do With More Time
1. **Direct Preference Optimization (DPO)**: Fine-tune the LLM on the accumulated (draft, edited) pairs so that the model inherently learns the clinical drafting style without needing to consume context tokens for correction memory.
2. **Independent Fact-Checker Agent**: Build a secondary agent that takes the finalized draft and re-verifies every single sentence against the source PDFs, ensuring that the correction memory updates did not introduce any hallucinations or fabrications.
3. **Clinician Feedback UI**: Develop a clean, interactive React interface where doctors can edit the draft directly. The UI would capture diffs in real-time, feeding them directly into the orchestrator pipeline.
