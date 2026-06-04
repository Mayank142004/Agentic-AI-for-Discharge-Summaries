import pdfplumber
import pytesseract
import time

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def test_ocr():
    start = time.time()
    print("Opening PDF...")
    with pdfplumber.open("patient 2 (1).pdf") as pdf:
        print(f"PDF opened in {time.time() - start:.2f}s. Total pages: {len(pdf.pages)}")
        page = pdf.pages[0]
        print("Converting page to image...")
        img_start = time.time()
        img = page.to_image(resolution=150).original
        print(f"Page converted to image in {time.time() - img_start:.2f}s.")
        print("Running OCR...")
        ocr_start = time.time()
        text = pytesseract.image_to_string(img)
        print(f"OCR finished in {time.time() - ocr_start:.2f}s.")
        print(f"Text length: {len(text)}")
        print("--- Text Sample ---")
        print(text[:1000])

if __name__ == "__main__":
    test_ocr()
