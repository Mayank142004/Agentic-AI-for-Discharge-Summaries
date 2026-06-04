import pdfplumber
import pytesseract
import time
import os

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_all_pages(pdf_path, output_path):
    print(f"Starting OCR extraction for {pdf_path}...")
    start_time = time.time()
    
    # If the file already exists, let's see if we can resume or if we should overwrite
    # To keep it simple, we will overwrite or write page by page
    with pdfplumber.open(pdf_path) as pdf:
        num_pages = len(pdf.pages)
        print(f"Total pages to process: {num_pages}")
        
        with open(output_path, "w", encoding="utf-8") as f:
            for i in range(num_pages):
                page_start = time.time()
                print(f"Processing page {i+1}/{num_pages}...")
                
                try:
                    page = pdf.pages[i]
                    # Convert to image
                    img = page.to_image(resolution=150).original
                    # Run OCR
                    text = pytesseract.image_to_string(img)
                    
                    # Write to file
                    f.write(f"=== PAGE {i+1} ===\n")
                    f.write(text)
                    f.write("\n\n")
                    f.flush() # Ensure it's written to disk
                    
                    elapsed = time.time() - page_start
                    print(f"Page {i+1} completed in {elapsed:.2f}s.")
                except Exception as e:
                    print(f"Error on page {i+1}: {e}")
                    f.write(f"=== PAGE {i+1} — OCR ERROR ===\n{e}\n\n")
                    f.flush()
                    
    total_elapsed = time.time() - start_time
    print(f"OCR extraction finished in {total_elapsed/60:.2f} minutes.")

if __name__ == "__main__":
    extract_all_pages("patient 2 (1).pdf", "patient_2_extracted_text.txt")
