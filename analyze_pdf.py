import pdfplumber
import json

def analyze_pdf(pdf_path):
    analysis = {
        "pages": []
    }
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            page_data = {
                "page_number": i + 1,
                "width": float(page.width),
                "height": float(page.height),
                "text": [],
                "tables": []
            }
            
            # Extract text with coordinates
            for char in page.chars:
                page_data["text"].append({
                    "text": char["text"],
                    "x0": float(char["x0"]),
                    "top": float(char["top"]),
                    "fontname": char["fontname"],
                    "size": float(char.get("size", 0))
                })
                
            # Extract tables
            tables = page.extract_tables()
            for table in tables:
                page_data["tables"].append(table)
                
            analysis["pages"].append(page_data)
            
    return analysis

if __name__ == "__main__":
    pdf_path = r"d:\Project\TaxInoice\doc\ใบกำกับภาษี_ใหม่.pdf"
    try:
        results = analyze_pdf(pdf_path)
        # Simplify text extraction to lines for readability
        with pdfplumber.open(pdf_path) as pdf:
            page = pdf.pages[0]
            lines = page.extract_text().split('\n')
            print("--- Text Lines ---")
            for line in lines:
                print(line)
            
            print("\n--- Table Structure ---")
            for table in page.extract_tables():
                for row in table:
                    print(row)
    except Exception as e:
        print(f"Error: {e}")
