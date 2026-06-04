import os
import pdfplumber
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

class ClinicalRecordParser:
    def __init__(self, pdf_path="patient 2 (1).pdf", txt_cache_path="patient_2_extracted_text.txt"):
        self.pdf_path = pdf_path
        self.txt_cache_path = txt_cache_path
        self.pages_cache = {}
        self._load_cache()

    def _load_cache(self):
        """Loads pages from the pre-extracted text file if it exists."""
        if os.path.exists(self.txt_cache_path):
            print(f"Loading clinical text cache from {self.txt_cache_path}...")
            with open(self.txt_cache_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Split by page headers: === PAGE X ===
            parts = content.split("=== PAGE ")
            for part in parts:
                if not part.strip():
                    continue
                try:
                    # The first line of the part will be the page number (possibly with ' ===')
                    lines = part.split("\n", 1)
                    header_line = lines[0].strip()
                    page_num_str = header_line.replace("===", "").strip().split()[0]
                    page_num = int(page_num_str)
                    page_text = lines[1] if len(lines) > 1 else ""
                    self.pages_cache[page_num] = page_text.strip()
                except Exception as e:
                    # Ignore parsing errors for individual sections
                    pass
            print(f"Cache loaded successfully. Total pages cached: {len(self.pages_cache)}")
        else:
            print("No cached text file found. Will perform live OCR on demand.")

    def get_page_text(self, page_num: int, max_retries=3) -> str:
        """Retrieves text of a specific page, running live OCR if not in cache."""
        if page_num in self.pages_cache:
            return self.pages_cache[page_num]
        
        # Fallback: OCR the page directly from PDF
        print(f"Page {page_num} not found in cache. Running live OCR...")
        for attempt in range(max_retries):
            try:
                with pdfplumber.open(self.pdf_path) as pdf:
                    if page_num < 1 or page_num > len(pdf.pages):
                        return f"[ERROR: Page number {page_num} is out of range for PDF]"
                    
                    page = pdf.pages[page_num - 1]
                    # First try direct text extraction
                    text = page.extract_text()
                    if text and len(text.strip()) > 20:
                        self.pages_cache[page_num] = text.strip()
                        return text.strip()
                    
                    # Convert to image and OCR
                    img = page.to_image(resolution=150).original
                    ocr_text = pytesseract.image_to_string(img)
                    self.pages_cache[page_num] = ocr_text.strip()
                    return ocr_text.strip()
            except Exception as e:
                if attempt == max_retries - 1:
                    return f"[READ_FAILURE: page {page_num} of {self.pdf_path}: {e}]"
                import time
                time.sleep(2 ** attempt)

if __name__ == "__main__":
    parser = ClinicalRecordParser()
    print("Testing page 1...")
    p1 = parser.get_page_text(1)
    print("Page 1 length:", len(p1))
    print("Page 1 preview:", p1[:200])
