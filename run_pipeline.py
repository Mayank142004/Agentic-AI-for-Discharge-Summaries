import os
import json
import sys
from dscribe_agent import DscribeAgent
from dr_reviewer import DrReviewer
from orchestrator import Orchestrator

# Enforce UTF-8 console output for Windows systems
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

def run_pipeline(patient_id="patient_2", n_iterations=3):
    print("=" * 60)
    print(f"STARTING LEARNING LOOP PIPELINE FOR {patient_id.upper()}")
    print("=" * 60)

    correction_memory = []
    reviewer = DrReviewer(patient_id=patient_id)
    orch = Orchestrator()
    
    curve_data = []

    for iteration in range(1, n_iterations + 1):
        print(f"\n[ITERATION {iteration}]")
        print("-" * 30)

        # Create separate directory for the iteration and patient
        iter_dir = os.path.join("iteration_data", f"iteration_{iteration}", patient_id)
        os.makedirs(iter_dir, exist_ok=True)

        # 1. Run DSCRIBE Agent to generate draft and trace
        print("Running DSCRIBE Agent...")
        agent = DscribeAgent(
            patient_id=patient_id,
            file_paths=["patient_2__1_.pdf"],
            correction_memory=correction_memory
        )
        trace, draft = agent.run()
        
        # Save draft and trace files in the iteration folder
        draft_path = os.path.join(iter_dir, f"{patient_id}_draft_summary_iter{iteration}.md")
        trace_path = os.path.join(iter_dir, f"{patient_id}_step_trace_iter{iteration}.json")
        
        with open(draft_path, "w", encoding="utf-8") as f:
            f.write(draft)
        with open(trace_path, "w", encoding="utf-8") as f:
            json.dump(trace, f, indent=2)
            
        print(f"  - Generated draft: {draft_path} ({len(draft)} chars)")
        print(f"  - Generated step trace: {trace_path} ({len(trace)} steps)")

        # 2. Run Simulated Doctor Reviewer
        print("Running DR_REVIEWER...")
        edited_summary, edit_records = reviewer.review_and_edit(draft)
        
        # Save edited summary and edit records in the iteration folder
        edited_path = os.path.join(iter_dir, f"{patient_id}_edited_summary_iter{iteration}.md")
        records_path = os.path.join(iter_dir, f"{patient_id}_edit_records_iter{iteration}.json")
        
        with open(edited_path, "w", encoding="utf-8") as f:
            f.write(edited_summary)
        with open(records_path, "w", encoding="utf-8") as f:
            json.dump(edit_records, f, indent=2)
            
        print(f"  - Generated edited summary: {edited_path} ({len(edited_summary)} chars)")
        print(f"  - Generated edit records: {records_path} ({len(edit_records)} edits)")

        # 3. Run Orchestrator to compute metrics and extract lessons
        print("Running ORCHESTRATOR...")
        # Number of flags raised is equal to length of flags list in agent (e.g. 5 flags)
        total_flags = len(agent.flags)
        metrics = orch.compute_metrics(draft, edited_summary, edit_records, total_flags)
        
        # Save metrics in the iteration folder
        metrics_path = os.path.join(iter_dir, f"{patient_id}_metrics_iter{iteration}.json")
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)
            
        print(f"  - Iteration Metrics: {json.dumps(metrics, indent=2)}")
        
        # Extract new lessons and update correction memory
        edit_pairs = [{
            "patient_id": patient_id,
            "agent_draft": draft,
            "doctor_edit": edited_summary,
            "edit_records": edit_records
        }]
        
        # Re-extract lessons to build updated correction memory
        new_lessons = orch.extract_lessons(edit_pairs, iteration)
        # Merge new lessons with existing lessons in correction_memory, avoiding duplicates by lesson text
        for nl in new_lessons:
            exists = False
            for el in correction_memory:
                if el["lesson"] == nl["lesson"]:
                    if iteration not in el["source_iterations"]:
                        el["source_iterations"].append(iteration)
                    exists = True
                    break
            if not exists:
                nl["memory_id"] = f"MEM-00{len(correction_memory) + 1}"
                correction_memory.append(nl)
        
        # Save correction memory in the iteration folder
        memory_path = os.path.join(iter_dir, f"{patient_id}_correction_memory_iter{iteration}.json")
        with open(memory_path, "w", encoding="utf-8") as f:
            json.dump(correction_memory, f, indent=2)
            
        print(f"  - Correction Memory updated. Total lessons: {len(correction_memory)}")
        
        # Append to curve data
        curve_data.append({
            "iteration": iteration,
            "reward": metrics["overall_reward"],
            "sec_acc": metrics["section_accuracy"],
            "edit_dist": metrics["edit_distance_score"],
            "rules": [r["rule_applied"] for r in edit_records]
        })

    # Save and print the final improvement curve
    print("\n" + "=" * 60)
    print("IMPROVEMENT CURVE TRACKING:")
    print("=" * 60)
    
    curve_md = (
        "# Learning Loop Improvement Curve\n\n"
        "| Iteration | Patients | Avg Reward | Avg Section Acc | Avg Edit Dist | Rules Most Triggered |\n"
        "| :---: | :---: | :---: | :---: | :---: | :---: |\n"
    )
    
    for row in curve_data:
        rules_str = ", ".join(sorted(list(set(row["rules"])))) if row["rules"] else "None"
        row_str = f"| {row['iteration']} | {patient_id} | {row['reward']:.2f}% | {row['sec_acc']:.2f}% | {row['edit_dist']:.2f}% | {rules_str} |"
        print(row_str)
        curve_md += row_str + "\n"
        
    with open("improvement_curve.md", "w", encoding="utf-8") as f:
        f.write(curve_md)
    print(f"\nSaved improvement curve table to: improvement_curve.md")
    print("=" * 60)

if __name__ == "__main__":
    run_pipeline()
