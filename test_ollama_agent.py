import sys
sys.path.append('.')
from dscribe_agent import DscribeAgent

def main():
    print("Initializing agent with deepseek-r1:1.5b...")
    agent = DscribeAgent(
        patient_id="patient_2",
        file_paths=["patient 2 (1).pdf"],
        correction_memory=[],
        use_ollama=True,
        ollama_model="deepseek-r1:1.5b"
    )
    
    print("Running agent...")
    try:
        trace, summary = agent.run()
        print("Agent run complete!")
        print(f"Generated {len(trace)} trace steps.")
        print(f"Summary length: {len(summary)} chars.")
        print("\n--- Summary Excerpt ---")
        print(summary[:500])
    except Exception as e:
        print(f"Agent failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
