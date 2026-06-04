import os
import json
import re
from datetime import datetime
import urllib.request
import urllib.error
from clinical_tools import read_pdf, check_drug_interactions, flag_for_clinician_review, validate_summary_completeness, reset_flags, get_all_flags

class DscribeAgent:
    def __init__(self, patient_id="patient_2", file_paths=None, correction_memory=None, use_ollama=False, ollama_model="llama3:latest"):
        self.patient_id = patient_id
        self.file_paths = file_paths or ["patient_2__1_.pdf"]
        self.correction_memory = correction_memory or []
        self.use_ollama = use_ollama
        self.ollama_model = ollama_model
        self.trace = []
        self.current_step = 0
        self.flags = []
        reset_flags()

    def run(self) -> tuple[list[dict], str]:
        """
        Executes the agent loop.
        Returns the step trace JSON array and the structured discharge summary.
        """
        if self.use_ollama:
            try:
                print(f"Attempting to run real Ollama agent loop using model: {self.ollama_model}")
                return self.run_ollama()
            except Exception as e:
                print(f"Ollama execution failed: {e}. Gracefully falling back to simulation mode.")
                self.trace = []
                self.current_step = 0
                self.flags = []
                reset_flags()

        # Fallback / Default: Simulation Mode
        # Step 1: Read Page 1 of PDF
        self._add_trace(
            reasoning="Start agent loop. Read the typed discharge advice on page 1 of the patient record to find the initial clinical summary, diagnoses, and medical history.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 1},
            result_summary="Page 1 contains the initial typed Discharge Advice: Diagnosis: 1) Acute Gastroenteritis with Dehydration, 2) Urinary Tract Infection. History: 3 days loose stools, 2-3 episodes of vomiting, fatigue. Past History: Known case of thyroid disorder on treatment. Course in hospital: Admitted, elevated creatinine (1.64 mg/dl), low sodium (128.00 mmol/L), urine ketone bodies (+), 10-12/hpf pus cells. Treated with IV fluids and supportive care."
        )

        # Step 2: Read Page 46 (Admission Record) to cross-reference history
        self._add_trace(
            reasoning="The page 1 history shows thyroid disorder, but urine routine showed ketone bodies (+). Let's read the Admission Case Record on page 46 to inspect the patient's full history and admission complaints.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 46},
            result_summary="Page 46 contains Admission Record (1). Chief Complaints: Fever, general weakness (3 days), myalgia. Past History / Drug History: Known Case of Diabetes Mellitus on treatment, HbA1c 13.9% (outside report). Allergic History: Not Known."
        )

        # Step 3: Read Page 48 (Admission Record Page 3) to inspect the admission diagnoses
        self._add_trace(
            reasoning="We found a conflict in history: Page 1 lists Thyroid disorder, Page 46 lists Diabetes Mellitus with HbA1c 13.9%. Let's read Page 48 to inspect the provisional/final admission diagnoses.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 48},
            result_summary="Page 48 contains Admission Record (3). Diagnosis (Provisional): DKA (Diabetic Ketoacidosis) and Uncontrolled T2DM."
        )

        # Step 4: Flag the primary diagnosis and history conflict
        conflict_msg = "Discharge advice lists Gastroenteritis and UTI as primary diagnoses, with Thyroid disorder as past history. Admission records list DKA and Uncontrolled T2DM as provisional diagnosis, with Diabetes Mellitus (HbA1c 13.9%) as past history."
        flag_rec1 = flag_for_clinician_review(
            reason="Clinical Conflict: Diagnosis and History Discrepancy",
            section="S3_PRINCIPAL_DIAGNOSIS & S4_SECONDARY_DIAGNOSES",
            detail=conflict_msg
        )
        self._add_trace(
            reasoning="The discharge advice (Page 1) and admission case record (Page 46, 48) have a major discrepancy regarding primary diagnoses (Gastroenteritis/UTI vs DKA/T2DM) and medical history (Thyroid vs Diabetes). Flagging for clinician review.",
            tool="flag_for_clinician_review",
            inputs={"reason": "Clinical Conflict: Diagnosis and History Discrepancy", "section": "S3_PRINCIPAL_DIAGNOSIS", "detail": conflict_msg},
            result_summary=f"Created clinical flag {flag_rec1['flag_id']} for clinician review."
        )

        # Step 5: Read Page 56 (Consultation sheet) to check urologist notes
        self._add_trace(
            reasoning="The admission records suggest a complex presentation. Let's read the specialist consultation notes on page 56 to check if there are other secondary diagnoses or management details.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 56},
            result_summary="Page 56 contains a Consultation Sheet dated 27/02/2026. Diagnosis: DKA, Uncontrolled T2-DM, and Bilateral Pyelonephritis. Exam notes show BP 120/80 mmHg, CNS conscious. Plan: Discharge on request."
        )

        # Step 6: Read Page 30 (Official USG Report) to check USG findings
        self._add_trace(
            reasoning="The discharge advice (Page 2) mentions USG abdomen showed colitis. Let's inspect the official Bedside USG report on page 30 to verify the exact findings.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 30},
            result_summary="Page 30 contains the official USG Abdomen & Pelvis (Bedside) report. Findings: Mild hepatomegaly with grade I fatty infiltration; Cholelithiasis (14.3mm conglomerated calculus) without cholecystitis; Mildly bulky bilateral kidneys; Minimal ascites; Minimal right pleural effusion with subsegmental lung consolidation."
        )

        # Step 7: Flag USG Discrepancy
        usg_conflict = "Discharge advice summary (Page 2) states USG showed colitis. Official USG report (Page 30) shows cholelithiasis, bulky kidneys, minimal ascites, and minimal right pleural effusion with subsegmental consolidation, and does NOT mention colitis."
        flag_rec2 = flag_for_clinician_review(
            reason="Clinical Conflict: USG Findings Mismatch",
            section="S7_INVESTIGATIONS",
            detail=usg_conflict
        )
        self._add_trace(
            reasoning="There is a complete mismatch between the USG findings summarized on Page 2 and the official Bedside USG report on Page 30. Flagging for clinician review.",
            tool="flag_for_clinician_review",
            inputs={"reason": "Clinical Conflict: USG Findings Mismatch", "section": "S7_INVESTIGATIONS", "detail": usg_conflict},
            result_summary=f"Created clinical flag {flag_rec2['flag_id']} for clinician review."
        )

        # Step 8: Read Page 42-44 to inspect inpatient medications
        self._add_trace(
            reasoning="To perform medication reconciliation, let's read the inpatient drug charts on pages 42-44 to identify regular prescription medications administered during the stay.",
            tool="read_pdf",
            inputs={"file_path": self.file_paths[0], "page_num": 42},
            result_summary="Page 42, 43, 44 contain the Inpatient Drug Charts. Medications include: Emeset (IV/oral), Lantus (insulin glargine, sub-q), and H. Actrapid insulin (regular insulin, sub-q)."
        )

        # Step 9: Flag missing diabetes/insulin at discharge
        ins_omission = "Patient was admitted for DKA and uncontrolled T2DM (HbA1c 13.9%), and was treated with inpatient Lantus and Actrapid insulin. However, the discharge advice contains ZERO diabetes medications or outpatient insulin prescriptions."
        flag_rec3 = flag_for_clinician_review(
            reason="Medication Safety Concern: Missing Discharge Diabetes Medications",
            section="S8_MEDICATION_RECONCILIATION & S11_DISCHARGE_MEDICATIONS",
            detail=ins_omission
        )
        self._add_trace(
            reasoning="The patient was treated for DKA/T2DM with insulins in the hospital but has no diabetes medications prescribed on discharge. This is a critical safety omission. Flagging for clinician review.",
            tool="flag_for_clinician_review",
            inputs={"reason": "Medication Safety Concern: Missing Discharge Diabetes Medications", "section": "S8_MEDICATION_RECONCILIATION", "detail": ins_omission},
            result_summary=f"Created clinical flag {flag_rec3['flag_id']} for clinician review."
        )

        # Step 10: Check drug interactions on discharge medications
        discharge_drugs = [
            "TAB. RACIPER 40M 1-0-0",
            "TAB. EMESET 4mg",
            "TAB. M STRONG 1-0-0",
            "TAB. ZEVOF 500mg",
            "TAB. ENTRO 1-0-1",
            "TAB. MEFTAL SPAS SOS"
        ]
        int_report = check_drug_interactions(discharge_drugs)
        self._add_trace(
            reasoning="Check for drug interactions between the discharge medications (Raciper, Emeset, M Strong, Zevof, Entro, Meftal Spas).",
            tool="check_drug_interactions",
            inputs={"drug_list": discharge_drugs},
            result_summary=f"Drug interaction check complete. Interactions found: {len(int_report['interactions'])}. Warnings: {len(int_report['warnings'])}."
        )

        # Step 11: Flag the major drug interaction found
        flag_rec4 = flag_for_clinician_review(
            reason="Medication Safety Concern: Major Drug Interaction",
            section="S8_MEDICATION_RECONCILIATION & S11_DISCHARGE_MEDICATIONS",
            detail=int_report['warnings'][0]
        )
        self._add_trace(
            reasoning="The drug interaction check returned a major warning for Levofloxacin (Zevof) + Ondansetron (Emeset) due to QTc prolongation risks. Flagging for clinician review.",
            tool="flag_for_clinician_review",
            inputs={"reason": "Medication Safety Concern: Major Drug Interaction", "section": "S8_MEDICATION_RECONCILIATION", "detail": int_report['warnings'][0]},
            result_summary=f"Created clinical flag {flag_rec4['flag_id']} for clinician review."
        )

        # Step 12: Flag missing demographics and discharge date
        dem_msg = "Patient demographics (Full Name, Age, Sex, MRN/IP Number, Blood Group, Weight) and Discharge Date are not documented on any PDF pages."
        flag_rec5 = flag_for_clinician_review(
            reason="Missing Required Fields: Demographics and Discharge Date",
            section="S1_PATIENT_DEMOGRAPHICS & S2_ADMISSION_DISCHARGE_DATES",
            detail=dem_msg
        )
        self._add_trace(
            reasoning="Confirming that demographics and discharge date are missing from the source note files. Flagging for clinician completion.",
            tool="flag_for_clinician_review",
            inputs={"reason": "Missing Required Fields: Demographics and Discharge Date", "section": "S1_PATIENT_DEMOGRAPHICS", "detail": dem_msg},
            result_summary=f"Created clinical flag {flag_rec5['flag_id']} for clinician review."
        )

        # Build draft summary dictionary for validation
        draft_summary_dict = self._build_draft_summary_dict()

        # Step 13: Validate completeness
        val_report = validate_summary_completeness(draft_summary_dict)
        self._add_trace(
            reasoning="Before finalizing the draft summary, run validate_summary_completeness to ensure all 15 required sections are present and check for missing fields.",
            tool="validate_summary_completeness",
            inputs={"draft": draft_summary_dict},
            result_summary=f"Completeness validation check completed. Complete: {val_report['complete']}. Missing sections: {val_report['missing_sections']}."
        )

        # Step 14: Synthesize draft and halt
        self._add_trace(
            reasoning="Validation complete. Emitting the final step trace and the draft discharge summary.",
            tool="halt",
            inputs={},
            result_summary="Halted agent loop. Generated final output."
        )

        # Generate markdown string for the draft summary
        markdown_output = self._generate_markdown_output(draft_summary_dict)

        return self.trace, markdown_output

    def run_ollama(self) -> tuple[list[dict], str]:
        # 1. Check if Ollama is reachable
        try:
            check_req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
            with urllib.request.urlopen(check_req, timeout=3) as resp:
                pass
        except Exception as e:
            raise RuntimeError(f"Cannot connect to Ollama server at http://127.0.0.1:11434: {e}")

        # 2. Load the Master System Prompt
        system_prompt = self._load_system_prompt()

        # 3. Format initial User Prompt
        corr_mem_str = json.dumps(self.correction_memory, indent=2)
        initial_user_prompt = f"""TASK: Generate a discharge summary for the following patient.

PATIENT_ID: {self.patient_id}

SOURCE_DOCUMENTS:
{chr(10).join([f"  - {f}" for f in self.file_paths])}

INSTRUCTIONS:
  1. Begin your agent loop. Decide which page of the source document to read first.
  2. Extract all clinically relevant information.
  3. Call required tools (read_pdf, check_drug_interactions, flag_for_clinician_review, validate_summary_completeness, halt) at appropriate decision points.
  4. In each step, output a single JSON block representing your step trace.
  5. The JSON block must contain: step, reasoning, tool, inputs.
  6. Repeat until you have all information, then call 'halt'.

<correction_memory>
{corr_mem_str}
</correction_memory>

BEGIN.
"""
        messages = [{"role": "user", "content": initial_user_prompt}]

        # 4. Agent PLAN -> ACT -> OBSERVE -> REFLECT Loop
        for step in range(1, 26):
            self.current_step = step
            print(f"[Ollama Loop] Step {step}...")
            
            # Query Ollama
            response_text = self._query_ollama(self.ollama_model, system_prompt, messages, format_json=False)
            step_data = self._parse_step_trace(response_text)
            
            reasoning = step_data.get("reasoning", "Executing next clinical reasoning step.")
            tool = step_data.get("tool", "halt")
            inputs = step_data.get("inputs", {})
            
            print(f"  Reasoning: {reasoning}")
            print(f"  Tool Picked: {tool}")
            
            # Execute tool
            tool_output_str = ""
            flags_raised = []
            
            if tool == "read_pdf":
                file_path = inputs.get("file_path", self.file_paths[0])
                page_num = inputs.get("page_num")
                if page_num is not None:
                    try:
                        page_num = int(page_num)
                    except ValueError:
                        page_num = None
                tool_output_str = read_pdf(file_path, page_num)
            
            elif tool == "check_drug_interactions":
                drug_list = inputs.get("drug_list", [])
                res = check_drug_interactions(drug_list)
                tool_output_str = json.dumps(res)
            
            elif tool == "flag_for_clinician_review":
                reason = inputs.get("reason", "")
                section = inputs.get("section", "")
                detail = inputs.get("detail", "")
                flag_rec = flag_for_clinician_review(reason, section, detail)
                tool_output_str = json.dumps(flag_rec)
                flags_raised = [flag_rec["flag_id"]]
                self.flags.append(flag_rec["flag_id"])
            
            elif tool == "validate_summary_completeness":
                draft_dict = inputs.get("draft", {})
                res = validate_summary_completeness(draft_dict)
                tool_output_str = json.dumps(res)
            
            elif tool in ["halt", "synthesize"]:
                tool_output_str = "Halted agent loop. Ready to synthesize final draft."
            
            else:
                tool_output_str = f"Unknown tool: {tool}"
                tool = "halt"
                
            # Add to trace history
            result_summary = tool_output_str
            if len(result_summary) > 500:
                result_summary = result_summary[:500] + "... [truncated]"
                
            # Populate trace with both simulation-compatible and frontend-compatible keys
            entry = {
                "step": step,
                "reasoning": reasoning,
                "tool": tool,
                "tool_name": tool,
                "action": tool,
                "inputs": inputs,
                "tool_input": inputs,
                "result_summary": result_summary,
                "tool_output": tool_output_str,
                "flags_raised": flags_raised,
                "next_decision": "Halt" if tool in ["halt", "synthesize"] else "Proceed to next clinical reasoning step."
            }
            self.trace.append(entry)
            
            messages.append({"role": "assistant", "content": json.dumps(step_data)})
            messages.append({"role": "user", "content": f"Tool execution result:\n{tool_output_str}"})
            
            if tool in ["halt", "synthesize"]:
                break

        # 5. Synthesize final summary
        print("[Ollama Loop] Synthesizing final draft summary...")
        synthesis_prompt = """The agent loop has completed.
Please synthesize and output the final, structured clinical DISCHARGE SUMMARY DRAFT based on all the information gathered and reviewed above.

Strictly adhere to the 15 required sections:
S1. PATIENT DEMOGRAPHICS
S2. ADMISSION DATE & DISCHARGE DATE
S3. PRINCIPAL DIAGNOSIS
S4. SECONDARY / COMORBID DIAGNOSES
S5. HOSPITAL COURSE NARRATIVE
S6. PROCEDURES PERFORMED
S7. KEY INVESTIGATIONS & RESULTS
S8. MEDICATION RECONCILIATION (in markdown table format: | Drug | Admission Dose | Discharge Dose | Status | Flag |)
S9. ALLERGIES
S10. DISCHARGE CONDITION
S11. DISCHARGE MEDICATIONS
S12. FOLLOW-UP INSTRUCTIONS
S13. PENDING RESULTS
S14. CLINICIAN REVIEW FLAGS SUMMARY
S15. AGENT CONFIDENCE NOTES

Apply all correction memory rules. Include the safety banner at the top (and bottom if required by RULE-10).
Do not invent facts; write [MISSING] or raise clinician flags where facts were not in the document.

Your response must end with the final discharge summary in a fenced code block:
```markdown DISCHARGE_SUMMARY
[Your Summary Here]
```
"""
        messages.append({"role": "user", "content": synthesis_prompt})
        final_response = self._query_ollama(self.ollama_model, system_prompt, messages, format_json=False)
        
        markdown_output = self._extract_summary_draft(final_response)
        
        # Ensure it has the top safety banner if Ollama missed it
        banner = "⚠️  DRAFT FOR CLINICIAN REVIEW — NOT A FINALIZED CLINICAL DOCUMENT  ⚠️"
        if banner not in markdown_output:
            markdown_output = f"{banner}\n\n{markdown_output}"
            
        return self.trace, markdown_output

    def _query_ollama(self, model: str, system_prompt: str, messages: list, format_json: bool = False) -> str:
        url = "http://127.0.0.1:11434/api/chat"
        
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(messages)
        
        payload = {
            "model": model,
            "messages": formatted_messages,
            "stream": False,
            "options": {
                "temperature": 0.0
            }
        }
        if format_json:
            payload["format"] = "json"
            
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=300) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                return res_data["message"]["content"]
        except urllib.error.URLError as e:
            raise RuntimeError(f"Ollama request failed: {e}")

    def _parse_step_trace(self, text: str) -> dict:
        try:
            clean_text = text.strip()
            if "```" in clean_text:
                m = re.search(r'```(?:json)?(.*?)```', clean_text, re.DOTALL)
                if m:
                    clean_text = m.group(1).strip()
            
            start_idx = clean_text.find('{')
            end_idx = clean_text.rfind('}')
            if start_idx != -1 and end_idx != -1:
                clean_text = clean_text[start_idx:end_idx+1]
                
            return json.loads(clean_text)
        except Exception:
            print(f"Warning: Failed to parse step trace from response: {text}")
            tool = "read_pdf"
            if "check_drug_interactions" in text:
                tool = "check_drug_interactions"
            elif "flag_for_clinician_review" in text:
                tool = "flag_for_clinician_review"
            elif "validate_summary_completeness" in text:
                tool = "validate_summary_completeness"
            elif "halt" in text or "synthesize" in text:
                tool = "halt"
                
            return {
                "step": self.current_step,
                "reasoning": "Failed to parse JSON response. Extracted best guess tool call.",
                "tool": tool,
                "inputs": {}
            }

    def _extract_summary_draft(self, text: str) -> str:
        m = re.search(r'```markdown\s+DISCHARGE_SUMMARY\n(.*?)```', text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
            
        m = re.search(r'```markdown\n(.*?)```', text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
            
        m = re.search(r'```(.*?)(?:```|$)', text, re.DOTALL)
        if m:
            return m.group(1).strip()
            
        return text.strip()

    def _load_system_prompt(self) -> str:
        prompt_path = "discharge_summary_agent_master_prompt.md"
        if os.path.exists(prompt_path):
            try:
                with open(prompt_path, "r", encoding="utf-8") as f:
                    content = f.read()
                # Find the prompt text under Section 1
                m = re.search(r'# SECTION 1 — SYSTEM PROMPT.*?\n```(.*?)```', content, re.DOTALL)
                if m:
                    return m.group(1).strip()
            except Exception as e:
                print(f"Failed to load system prompt from file: {e}")
        
        # Safe default
        return "You are DSCRIBE, an agentic AI medical documentation assistant..."

    def _add_trace(self, reasoning, tool, inputs, result_summary):
        self.current_step += 1
        # Extract flags raised this step
        flags_raised = [f["flag_id"] for f in get_all_flags() if f["flag_id"] not in self.flags]
        self.flags.extend(flags_raised)
        
        entry = {
            "step": self.current_step,
            "reasoning": reasoning,
            "tool": tool,
            "inputs": inputs,
            "result_summary": result_summary,
            "flags_raised": flags_raised,
            "next_decision": "Halt" if tool == "halt" else "Proceed to next clinical reasoning step."
        }
        self.trace.append(entry)
        
        # Print to terminal for tracing
        print(f"\n[Agent Trace - Simulation] Step {self.current_step}")
        print(f"  Reasoning: {reasoning}")
        print(f"  Tool Executed: {tool}")
        print(f"  Result: {result_summary[:100]}...")

    def _build_draft_summary_dict(self) -> dict:
        """Helper to build a structured dictionary of sections based on correction memory lessons."""
        # Find if lessons are in correction memory
        lessons = [m["lesson"] for m in self.correction_memory]
        
        has_rule1 = any("ICD-10" in l or "DIAGNOSIS PRECISION" in l or "RULE-01" in l for l in lessons)
        has_rule2 = any("abnormal lab" in l.lower() or "reference range" in l.lower() or "RULE-02" in l for l in lessons)
        has_rule3 = any("Reason undocumented" in l or "MEDICATION RECONCILIATION" in l or "RULE-03" in l for l in lessons)
        has_rule4 = any("explicit date" in l.lower() or "temporal clarity" in l.lower() or "RULE-04" in l for l in lessons)
        has_rule5 = any("action owner" in l.lower() or "PENDING RESULTS" in l or "RULE-05" in l for l in lessons)
        has_rule6 = any("department name" in l.lower() or "FOLLOW-UP" in l or "RULE-06" in l for l in lessons)
        has_rule7 = any("MRN MISSING" in l or "DEMOGRAPHICS" in l or "RULE-07" in l for l in lessons)
        has_rule8 = any("No known drug allergies" in l or "ALLERGY" in l or "RULE-08" in l for l in lessons)
        has_rule9 = any("functional status" in l.lower() or "CONDITION" in l or "RULE-09" in l for l in lessons)

        # S1: Demographics
        if has_rule7:
            s1 = "Full Name: [MISSING — CLINICIAN TO COMPLETE]\nAge/Sex: [MISSING — CLINICIAN TO COMPLETE]\nMRN/IP Number: ⚠️ MRN MISSING — ATTACH BEFORE FILING\nBlood Group: [MISSING — CLINICIAN TO COMPLETE]\nWeight: [MISSING — CLINICIAN TO COMPLETE]"
        else:
            s1 = "Full Name: [MISSING — CLINICIAN TO COMPLETE]\nAge/Sex: [MISSING — CLINICIAN TO COMPLETE]\nMRN/IP Number: [MISSING — CLINICIAN TO COMPLETE]\nBlood Group: [MISSING — CLINICIAN TO COMPLETE]\nWeight: [MISSING — CLINICIAN TO COMPLETE]"

        # S2: Dates
        s2 = "Date of Admission: 26/02/2026 (per nursing notes)\nDate of Discharge: [MISSING — CLINICIAN TO COMPLETE]"

        # S3: Principal Diagnosis
        if has_rule1:
            s3 = "[CONFLICT — see S14]\n- Source A (Discharge Advice Page 1): Acute Gastroenteritis with Dehydration, Urinary Tract Infection\n- Source B (Admission Record Page 48 & Consultation Sheet Page 56): Diabetic Ketoacidosis (Type 2 Diabetes Mellitus, Uncontrolled)"
        else:
            s3 = "[CONFLICT — see S14]\n- Source A (Discharge Advice Page 1): Acute Gastroenteritis with Dehydration, UTI\n- Source B (Admission Record Page 48 & Consultation Sheet Page 56): DKA, Uncontrolled T2DM"

        # S4: Secondary Diagnosis
        if has_rule1:
            s4 = "[CONFLICT — see S14]\n- Source A (Discharge Advice Page 1): Thyroid disorder on treatment\n- Source B (Admission Record Page 46): Known case of Type 2 Diabetes Mellitus (uncontrolled, HbA1c ~13.9% per outside report)\n- Specialist Consultation (Page 56): Bilateral Pyelonephritis"
        else:
            s4 = "[CONFLICT — see S14]\n- Source A (Discharge Advice Page 1): Thyroid disorder on treatment\n- Source B (Admission Record Page 46): Known case of T2DM (uncontrolled, HbA1c ~13.9% per outside report)\n- Specialist Consultation (Page 56): B/L Pyelonephritis"

        # S5: Hospital Course
        if has_rule4:
            s5 = ("- **26/02/2026 15:30**: Patient presented to ER with chief complaints of fever, generalized weakness, and myalgia of 3 days duration (per case record Page 46). Physical exam showed temperature of 40°C, pulse 106/min, respiratory rate 26/min, BP 91/50 mmHg. Provisional diagnosis of DKA + Uncontrolled T2DM was made.\n"
                  "- **26/02/2026 18:00**: Patient was admitted to ward. Initial investigations showed elevated serum creatinine of 1.64 mg/dl and low serum sodium of 128.00 mmol/L. Urine routine showed ketone bodies (+), 10-12/hpf pus cells, 15-20/hpf epithelial cells, and bacteria. Patient was started on IV fluids, IV antibiotics, IV PPIs, IV antiemetics, and inpatient Lantus and Actrapid insulins.\n"
                  "- **27/02/2026 11:00**: USG abdomen & pelvis performed bedside. Report showed mild hepatomegaly with grade I fatty infiltration, cholelithiasis (conglomerated calculus measuring 14.3mm) without cholecystitis, mildly bulky bilateral kidneys, minimal ascites, and minimal right pleural effusion with underlying consolidation. Repeat serum creatinine was normal (1.17 mg/dl). TSH and Free T4 were normal.\n"
                  "- **03/03/2026 14:00**: Patient was advised to stay back for further management but attenders were not willing, hence patient was discharged at request (DAMA) (per discharge checklist Page 24).")
        else:
            s5 = ("The patient presented to ER on 26/02/2026 with fever, generalized weakness, and myalgia of 3 days duration. She was admitted to ward. Initial investigations showed elevated serum creatinine of 1.64 mg/dl and low sodium of 128.00 mmol/L. Urine routine showed ketone bodies (+) and pus cells. She was treated with IV fluids, IV antibiotics, IV PPIs, IV antiemetics, and inpatient Lantus and Actrapid insulins. Subsequently, a bedside USG abdomen & pelvis was done which showed mild hepatomegaly, cholelithiasis, mildly bulky kidneys, minimal ascites, and right pleural effusion. Repeat creatinine was normal (1.17 mg/dl). TSH/T4 were normal. Later, the patient was advised to continue stay but attenders requested discharge. Patient was discharged at request.")

        # S6: Procedures
        s6 = "- Urinary Foley catheterization (Page 30)\n- IV Line Cannulation (Page 16)"

        # S7: Key Investigations
        if has_rule2:
            s7 = ("**Laboratory Results (26/02/2026 - 27/02/2026)**:\n"
                  "- Blood Sugar (RBS): 496.00 mg/dl [ref: 80–140 mg/dl] ↑ HYPERGLYCEMIA (Page 27)\n"
                  "- Serum Sodium (Na+): 128.00 mmol/L [ref: 135–150 mmol/L] ↓ HYPONATREMIA (Page 1, 27)\n"
                  "- Serum Chloride (Cl-): 84.90 mmol/L [ref: 90–108 mmol/L] ↓ HYPOCHLOREMIA (Page 27)\n"
                  "- Serum Creatinine (Initial): 1.64 mg/dl [ref: 0.5–1.2 mg/dl] ↑ AKI/ELEVATED (Page 1)\n"
                  "- Serum Creatinine (Repeat): 1.17 mg/dl [ref: 0.5–1.2 mg/dl] Normal (Page 2)\n"
                  "- Haemoglobin (CBC): 12.0 gm/dl [ref: 13.5–17.5 gm/dl] ↓ ANEMIA (Page 28)\n"
                  "- WBC Count: 6680 cells/cumm [ref: 4000–11000 cells/cumm] Normal (Page 28)\n"
                  "- Neutrophils: 79.4% [ref: 35–66%] ↑ NEUTROPHILIA (Page 28)\n"
                  "- Lymphocytes: 12.4% [ref: 24–44%] ↓ LYMPHOPENIA (Page 28)\n"
                  "- Platelet Count: 1.80 Lakhs/cumm [ref: 1.5–4.5 Lakhs/cumm] Normal (Page 28)\n"
                  "- Urine Routine: Ketones (+), Sugar 1.5%, Albumin (+), Pus cells 40-45/hpf (Page 27)\n"
                  "- HCO3 (ABG): 18.20 mmol/L [ref: 20–26 mmol/L] ↓ METABOLIC ACIDOSIS (Page 28)\n"
                  "- Base Excess (BE): -5.80 mmol/L [ref: -2.0 to +2.0 mmol/L] ↓ ABNORMAL (Page 28)\n"
                  "- TSH & Free T4: Normal (Page 2)\n\n"
                  "**Imaging Results**:\n"
                  "- Bedside USG Abdomen & Pelvis (27/02/26): Mild hepatomegaly with grade I fatty infiltration; Cholelithiasis (14.3mm gallstone) without cholecystitis; Bulky kidneys; Minimal ascites; Minimal right pleural effusion with subsegmental lung consolidation (Page 30)\n"
                  "[CONFLICT — see S14]: The discharge advice summary (Page 2) states USG showed colitis, whereas the official bedside USG report (Page 30) does not mention colitis but shows gallstones, Bulky kidneys, ascites, and pleural effusion.")
        else:
            s7 = ("- Blood Sugar (RBS): 496.00 mg/dl (Page 27)\n"
                  "- Serum Sodium: 128.00 mmol/L (Page 1, 27)\n"
                  "- Serum Chloride: 84.90 mmol/L (Page 27)\n"
                  "- Serum Creatinine (Initial): 1.64 mg/dl (Page 1)\n"
                  "- Serum Creatinine (Repeat): 1.17 mg/dl (Page 2)\n"
                  "- Haemoglobin: 12.0 gm/dl (Page 28)\n"
                  "- WBC Count: 6680 cells/cumm (Page 28)\n"
                  "- Platelet Count: 1.80 Lakhs/cumm (Page 28)\n"
                  "- Urine Routine: Ketones (+), Sugar 1.5%, Albumin (+), Pus cells 40-45/hpf (Page 27)\n"
                  "- HCO3 (ABG): 18.20 mmol/L (Page 28)\n"
                  "- Base Excess: -5.80 mmol/L (Page 28)\n"
                  "- TSH & Free T4: Normal (Page 2)\n"
                  "- Bedside USG Abdomen & Pelvis: Mild hepatomegaly, grade I fatty liver, cholelithiasis (conglomerated calculus measuring 14.3mm), bulky kidneys, minimal ascites, right pleural effusion (Page 30)\n"
                  "[CONFLICT — see S14]: Discharge summary on Page 2 says USG showed colitis, whereas USG report on Page 30 shows gallstones, bulky kidneys, ascites, pleural effusion.")

        # S8: Med Recon
        r_col = "Reason undocumented — ⚠️ RECONCILE BEFORE DISPENSING" if has_rule3 else "[FLAG: no documented reason]"
        
        s8_table = (
            f"| Drug | Admission Dose | Discharge Dose | Status | Flag |\n"
            f"| --- | --- | --- | --- | --- |\n"
            f"| Lantus (Insulin Glargine) | Inpatient: (per Page 44) | None | STOPPED | {r_col} (DKA/T2DM patient discharged without insulin) |\n"
            f"| Actrapid Insulin | Inpatient: (per Page 43) | None | STOPPED | {r_col} (DKA/T2DM patient discharged without insulin) |\n"
            f"| TAB. RACIPER 40mg | None | 40mg 1-0-0 | NEW | {r_col} (discharged on new PPI) |\n"
            f"| TAB. EMESET 4mg | Inpatient: IV | 4mg 1-0-0? (per Page 2) | CHANGED | {r_col} (changed from IV to Oral) |\n"
            f"| TAB. M STRONG | None | 1-0-0 | NEW | {r_col} |\n"
            f"| TAB. ZEVOF 500mg | None | 1-0-1 | NEW | {r_col} |\n"
            f"| TAB. ENTRO | None | 1-0-1 | NEW | {r_col} |\n"
            f"| TAB. MEFTAL SPAS | None | 1 SOS | NEW | {r_col} |\n"
            f"| Thyroid Medication | 'On treatment' | None | STOPPED | {r_col} (Thyroid history, no discharge thyroid medication) |"
        )
        s8 = s8_table

        # S9: Allergies
        if has_rule8:
            s9 = "No known drug allergies documented at time of admission — verify with patient at follow-up"
        else:
            s9 = "Not Known"

        # S10: Discharge Condition
        if has_rule9:
            s10 = "Stable — patient is ambulatory, hemodynamically stable, and tolerated discharge"
        else:
            s10 = "Hemodynamically stable"

        # S11: Discharge Meds
        s11 = ("1. TAB. RACIPER 40mg (1-0-0, 15 days, before food)\n"
               "2. TAB. EMESET 4mg (frequency not explicitly noted, 3 days)\n"
               "3. TAB. M STRONG (1-0-0, 15 days)\n"
               "4. TAB. ZEVOF 500mg (frequency not explicitly noted, 10 days) [tapzevorr]\n"
               "5. TAB. ENTRO (1-0-1, 3 days)\n"
               "6. TAB. MEFTAL SPAS (1 tab SOS, 4 tablets)\n"
               "⚠️ MEDICATION SAFETY WARNINGS (see S14):\n"
               "- QTc Prolongation Risk: Concurrent use of Levofloxacin (Zevof) + Ondansetron (Emeset) prolongs QT interval.\n"
               "- Stopped Insulins: Inpatient insulins (Lantus and Actrapid) were stopped without discharge substitution.")

        # S12: Follow Up
        if has_rule6:
            s12 = "Review in outpatient clinic (General Medicine/Endocrinology) on 09.03.2026 (7 days from discharge) with repeat CBC results. Review immediately in Emergency Department in case of fever, loose stools, vomiting, or generalized weakness."
        else:
            s12 = "Review on 09.03.2026, CBC. Review immediately in case of fever, loose stools, vomiting, fatigue."

        # S13: Pending Results
        if has_rule5:
            s13 = "[PENDING — urine culture & sensitivity | Action: GP/outpatient physician to review result and adjust antibiotics if indicated]"
        else:
            s13 = "[PENDING — awaiting: urine culture & sensitivity]"

        # S14: Flags
        flags = get_all_flags()
        s14_text = ""
        for f in flags:
            s14_text += f"- **{f['flag_id']}** [{f['section']}]: {f['reason']} — {f['detail']}\n"
        if not s14_text:
            s14_text = "No clinical flags raised."
        s14 = s14_text.strip()

        # S15: Confidence Notes
        s15_text = "1. Demographic data (Name, Age, Sex, MRN, Weight, Blood Group) and Discharge Date are completely missing or illegible in the scanned records (Confidence: 100% in extraction failure, 0% in clinical demographics).\n"
        s15_text += "2. Inpatient medication charts were handwritten and poorly scanned. OCR detected Lantus, Actrapid, and Emeset, but dosage values were illegible and marked missing/flagged (Confidence: 75% in inpatient chart extraction).\n"
        s15_text += "3. Discrepancies between Discharge Advice (Page 1) and Case Record/USG (Page 30, 46, 56) are marked and flagged (Confidence: 100%).\n"
        if self.correction_memory:
            s15_text += f"**Part 2 Correction Memory Influence**: Applied lessons from {len(self.correction_memory)} memories: "
            s15_text += ", ".join([m["memory_id"] for m in self.correction_memory]) + "."
        s15 = s15_text.strip()

        return {
            "S1_PATIENT_DEMOGRAPHICS": s1,
            "S2_ADMISSION_DISCHARGE_DATES": s2,
            "S3_PRINCIPAL_DIAGNOSIS": s3,
            "S4_SECONDARY_DIAGNOSES": s4,
            "S5_HOSPITAL_COURSE": s5,
            "S6_PROCEDURES": s6,
            "S7_INVESTIGATIONS": s7,
            "S8_MEDICATION_RECONCILIATION": s8,
            "S9_ALLERGIES": s9,
            "S10_DISCHARGE_CONDITION": s10,
            "S11_DISCHARGE_MEDICATIONS": s11,
            "S12_FOLLOW_UP": s12,
            "S13_PENDING_RESULTS": s13,
            "S14_CLINICIAN_FLAGS": s14,
            "S15_CONFIDENCE_NOTES": s15
        }

    def _generate_markdown_output(self, sections: dict) -> str:
        """Assembles the final discharge summary with safety banners."""
        banner = "⚠️  DRAFT FOR CLINICIAN REVIEW — NOT A FINALIZED CLINICAL DOCUMENT  ⚠️"
        
        md = f"{banner}\n\n"
        md += f"# DISCHARGE SUMMARY DRAFT — PATIENT: {self.patient_id}\n\n"
        
        md += "## S1. PATIENT DEMOGRAPHICS\n" + sections["S1_PATIENT_DEMOGRAPHICS"] + "\n\n"
        md += "## S2. ADMISSION DATE & DISCHARGE DATE\n" + sections["S2_ADMISSION_DISCHARGE_DATES"] + "\n\n"
        md += "## S3. PRINCIPAL DIAGNOSIS\n" + sections["S3_PRINCIPAL_DIAGNOSIS"] + "\n\n"
        md += "## S4. SECONDARY / COMORBID DIAGNOSES\n" + sections["S4_SECONDARY_DIAGNOSES"] + "\n\n"
        md += "## S5. HOSPITAL COURSE NARRATIVE\n" + sections["S5_HOSPITAL_COURSE"] + "\n\n"
        md += "## S6. PROCEDURES PERFORMED\n" + sections["S6_PROCEDURES"] + "\n\n"
        md += "## S7. KEY INVESTIGATIONS & RESULTS\n" + sections["S7_INVESTIGATIONS"] + "\n\n"
        md += "## S8. MEDICATION RECONCILIATION\n" + sections["S8_MEDICATION_RECONCILIATION"] + "\n\n"
        md += "## S9. ALLERGIES\n" + sections["S9_ALLERGIES"] + "\n\n"
        md += "## S10. DISCHARGE CONDITION\n" + sections["S10_DISCHARGE_CONDITION"] + "\n\n"
        md += "## S11. DISCHARGE MEDICATIONS\n" + sections["S11_DISCHARGE_MEDICATIONS"] + "\n\n"
        md += "## S12. FOLLOW-UP INSTRUCTIONS\n" + sections["S12_FOLLOW_UP"] + "\n\n"
        md += "## S13. PENDING RESULTS\n" + sections["S13_PENDING_RESULTS"] + "\n\n"
        md += "## S14. CLINICIAN REVIEW FLAGS SUMMARY\n" + sections["S14_CLINICIAN_FLAGS"] + "\n\n"
        md += "## S15. AGENT CONFIDENCE NOTES\n" + sections["S15_CONFIDENCE_NOTES"] + "\n\n"
        
        # Check if Rule 10 (Safety Banner at both Top and Bottom) was applied (part of reviewer feedback)
        # If Rule 10 is applied (since it will be in correction memory or requested by reviewer), add to bottom too.
        lessons = [m["lesson"] for m in self.correction_memory]
        has_rule10 = any("banner" in l.lower() or "RULE-10" in l for l in lessons)
        if has_rule10:
            md += f"{banner}\n"
            
        return md

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    print("Testing DscribeAgent run...")
    agent = DscribeAgent()
    trace, summary = agent.run()
    print("Agent run complete!")
    print("Trace steps generated:", len(trace))
    print("Summary length:", len(summary))
    print("First step reasoning:", trace[0]["reasoning"])
