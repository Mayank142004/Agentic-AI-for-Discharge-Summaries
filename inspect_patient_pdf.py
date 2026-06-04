import pypdf

def inspect_pdf(pdf_path):
    print(f"Opening {pdf_path}...")
    reader = pypdf.PdfReader(pdf_path)
    num_pages = len(reader.pages)
    print(f"Total pages: {num_pages}")
    
    # Check first 5 pages and a few others
    for i in [0, 1, 2, 3, 4, 10, 20, 30, 40, 50, 60, 70]:
        if i < num_pages:
            page = reader.pages[i]
            text = page.extract_text()
            print(f"Page {i+1}: text length = {len(text) if text else 0}")
            if text and len(text.strip()) > 0:
                print(f"Sample from page {i+1}: {repr(text[:200])}")
            else:
                print(f"Page {i+1}: No extractable text (might be scanned/image)")

if __name__ == "__main__":
    inspect_pdf("patient 2 (1).pdf")
