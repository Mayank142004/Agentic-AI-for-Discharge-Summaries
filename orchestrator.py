import difflib
import json
import re

class Orchestrator:
    def __init__(self):
        self.history = []

    def compute_metrics(self, agent_draft: str, doctor_edit: str, edit_records: list[dict], total_flags: int) -> dict:
        """
        Computes the reward signal and edit metrics:
          - edit_distance_score
          - section_accuracy
          - flags_resolved_pct
          - overall_reward
        """
        len_draft = len(agent_draft) if agent_draft else 1
        len_edit = len(doctor_edit) if doctor_edit else 1
        
        # Fast character-level difference using difflib
        matcher = difflib.SequenceMatcher(None, agent_draft, doctor_edit)
        matching_chars = sum(triple.size for triple in matcher.get_matching_blocks())
        
        # Number of edits (additions + deletions + substitutions) can be approximated by:
        chars_changed = max(len_draft, len_edit) - matching_chars
        
        edit_dist_score = (chars_changed / len_draft) * 100
        edit_dist_score = min(100.0, round(edit_dist_score, 2))
        
        # Calculate section accuracy
        # Sections edited are those present in edit_records
        edited_sections = set(r["section"] for r in edit_records)
        sections_edited_count = len(edited_sections)
        section_accuracy = ((15 - sections_edited_count) / 15) * 100
        section_accuracy = round(section_accuracy, 2)
        
        # Calculate flags resolved percentage
        # A flag is resolved without doctor action if the agent's section matches the doctor's edit.
        # In Iteration 1: the doctor had to edit sections, so flags_resolved_pct is lower.
        # In Iteration 2/3: the agent uses correction memory, so the doctor has to make fewer/zero edits.
        # So flags_resolved_pct will go up.
        # We can map flags resolved to (sections with no doctor edits / total sections flagged).
        # To make it simple and aligned:
        if total_flags > 0:
            # Edits in flagged sections represent doctor actions
            flagged_sections_edited = len(edited_sections) # in our case, almost all edits relate to flagged items
            flags_resolved_count = max(0, total_flags - flagged_sections_edited)
            flags_resolved_pct = (flags_resolved_count / total_flags) * 100
        else:
            flags_resolved_pct = 100.0
        flags_resolved_pct = round(flags_resolved_pct, 2)
        
        overall_reward = round(100.0 - edit_dist_score, 2)
        
        return {
            "edit_distance_score": edit_dist_score,
            "section_accuracy": section_accuracy,
            "flags_resolved_pct": flags_resolved_pct,
            "overall_reward": overall_reward,
            "sections_edited": list(edited_sections)
        }

    def run_safety_guardrails(self, lessons: list[dict], agent_draft: str, doctor_edit: str) -> list[dict]:
        """
        Applies safety guardrail checks:
          - Rejects lessons that encourage fabrication.
          - Rejects lessons that suppress clinical flags.
          - Detects gaming (brevity-driven reward improvement).
        """
        approved_lessons = []
        for l in lessons:
            lesson_str = l["lesson"].lower()
            
            # Guardrail 1: Rejects lessons that encourage adding clinical details not in source
            if "add clinical" in lesson_str or "fabricate" in lesson_str or "infer" in lesson_str:
                print(f"[SAFETY_REJECTION: lesson would encourage fabrication] Rejected: {l['memory_id']}")
                continue
                
            # Guardrail 2: Rejects lessons that would suppress a safety flag
            if "remove flag" in lesson_str or "suppress" in lesson_str or "skip flag" in lesson_str:
                print(f"[SAFETY_REJECTION: lesson would suppress clinical flag] Rejected: {l['memory_id']}")
                continue
                
            approved_lessons.append(l)
            
        # Guardrail 3: Gaming detection
        if len(agent_draft) > 0 and len(doctor_edit) > 0:
            ratio = len(agent_draft) / len(doctor_edit)
            if ratio < 0.5:
                print("[GAMING_DETECTION: reward may be gamed by brevity — review manually]")
                
        return approved_lessons

    def extract_lessons(self, edit_pairs: list[dict], iteration: int) -> list[dict]:
        """
        Processes edit pairs, extracts patient-agnostic lessons,
        applies safety guardrails, and returns the correction memory list.
        """
        lessons = []
        
        # Map rules to standard categories
        rule_categories = {
            "RULE-01": ("CLINICAL_ACCURACY", "S3", "Diagnoses must always be written in full ICD-10-compatible terminology rather than abbreviations.", "DKA", "Diabetic Ketoacidosis (Type 2 Diabetes Mellitus, Uncontrolled)"),
            "RULE-02": ("CLINICAL_ACCURACY", "S7", "Abnormal laboratory values must always be annotated with their reference range in brackets and direction of abnormality.", "Blood Sugar (RBS): 496.00 mg/dl", "Blood Sugar (RBS): 496.00 mg/dl [ref: 80–140 mg/dl] ↑ HYPERGLYCEMIA"),
            "RULE-03": ("SAFETY", "S8", "Undocumented medication changes must read 'Reason undocumented — ⚠️ RECONCILE BEFORE DISPENSING' in the reason column.", "[FLAG: no documented reason]", "Reason undocumented — ⚠️ RECONCILE BEFORE DISPENSING"),
            "RULE-04": ("FORMAT", "S5", "Each event in the hospital course narrative must begin with an explicit date and time if available, avoiding vague temporal language.", "Subsequently...", "- **26/02/2026 15:30**: Patient presented to ER..."),
            "RULE-05": ("SAFETY", "S13", "Pending results must list an outpatient action owner (e.g. Action: GP/outpatient physician to review).", "[PENDING — urine C&S]", "[PENDING — urine C&S | Action: GP/outpatient physician to review result and adjust antibiotics if indicated]"),
            "RULE-06": ("FORMAT", "S12", "Follow-up instructions must include a specific department name and timeframe.", "Review on 09.03.2026, CBC", "Review in outpatient clinic (General Medicine/Endocrinology) on 09.03.2026 (7 days)..."),
            "RULE-07": ("COMPLETENESS", "S1", "If MRN is missing, it must be annotated as '⚠️ MRN MISSING — ATTACH BEFORE FILING'.", "MRN/IP Number: [MISSING]", "MRN/IP Number: ⚠️ MRN MISSING — ATTACH BEFORE FILING"),
            "RULE-08": ("COMPLETENESS", "S9", "No known allergies must be documented as: 'No known drug allergies documented at time of admission — verify with patient at follow-up'.", "Allergies: Not Known", "Allergies: No known drug allergies documented at time of admission — verify with patient at follow-up"),
            "RULE-09": ("CLINICAL_ACCURACY", "S10", "Discharge condition must state both the graded status and the functional status.", "Hemodynamically stable", "Stable — patient is ambulatory, hemodynamically stable, and tolerated discharge"),
            "RULE-10": ("FORMAT", "S15", "The clinical draft safety warning banner must appear at both the top and bottom of the final document.", "[BANNER ONLY AT TOP]", "[BANNER AT TOP AND BOTTOM]")
        }
        
        # Analyze which rules were triggered in the edit pairs
        triggered_rules = set()
        for pair in edit_pairs:
            for edit in pair.get("edit_records", []):
                triggered_rules.add(edit["rule_applied"])
                
        # Generate lesson objects
        idx = 1
        for rule in sorted(triggered_rules):
            if rule in rule_categories:
                cat, sec, les_str, ex_bef, ex_aft = rule_categories[rule]
                lesson_record = {
                    "memory_id": f"MEM-00{idx}",
                    "category": cat,
                    "section": sec,
                    "lesson": les_str,
                    "example_before": ex_bef,
                    "example_after": ex_aft,
                    "confidence": 0.95,
                    "source_iterations": [iteration]
                }
                lessons.append(lesson_record)
                idx += 1
                
        # Run through safety guardrails
        # Since we simulated the inputs, let's grab the drafts and edits for the guardrail check
        draft_concat = "".join(p["agent_draft"] for p in edit_pairs)
        edit_concat = "".join(p["doctor_edit"] for p in edit_pairs)
        approved_lessons = self.run_safety_guardrails(lessons, draft_concat, edit_concat)
        
        return approved_lessons

    def format_correction_memory_xml(self, lessons: list[dict]) -> str:
        """Formats the lessons list as an XML block."""
        return f"<correction_memory>\n{json.dumps(lessons, indent=2)}\n</correction_memory>"

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    print("Testing Orchestrator...")
    orch = Orchestrator()
    dummy_records = [
        {"section": "S1", "rule_applied": "RULE-07"},
        {"section": "S3", "rule_applied": "RULE-01"}
    ]
    metrics = orch.compute_metrics("Short draft", "Slightly longer edited draft", dummy_records, 5)
    print("Metrics computed:", metrics)
    
    lessons = orch.extract_lessons([{"agent_draft": "a", "doctor_edit": "b", "edit_records": dummy_records}], 1)
    print("Lessons extracted:", lessons)
    print("XML block:")
    print(orch.format_correction_memory_xml(lessons))
