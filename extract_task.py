import pdfplumber

def extract_pdf_text(pdf_path, txt_path):
    print(f"Extracting {pdf_path} to {txt_path}...")
    with pdfplumber.open(pdf_path) as pdf:
        with open(txt_path, "w", encoding="utf-8") as f:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                f.write(f"--- PAGE {i+1} ---\n")
                if text:
                    f.write(text)
                else:
                    f.write("[Empty or un-extractable page]\n")
                f.write("\n\n")
    print("Extraction complete.")

if __name__ == "__main__":
    extract_pdf_text("Discharge_Summary_Agent_TakeHome_Task_Dscribe.pdf", "task_description.txt")
