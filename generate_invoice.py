"""
Tax Invoice PDF Generator
สร้างเอกสารใบกำกับภาษี (PDF) จากข้อมูล JSON
โดยใช้ Jinja2 + WeasyPrint
"""

import json
import os
import sys
import base64
import glob
import math
from jinja2 import Environment, FileSystemLoader
try:
    from weasyprint import HTML
except OSError as e:
    print("-" * 60)
    print("❌ Error: WeasyPrint (GTK+) libraries not found or incompatible.")
    print("Please install GTK3-Runtime from:")
    print("https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases")
    print("And ensure 'Add to PATH' is selected during installation.")
    print("-" * 60)
    sys.exit(1)
except Exception as e:
    print(f"❌ Error importing WeasyPrint: {e}")
    sys.exit(1)


# ============================================================
# Thai Baht Text Converter
# ============================================================

THAI_DIGITS = ['ศูนย์', 'หนึ่ง', 'สอง', 'สาม', 'สี่', 'ห้า', 'หก', 'เจ็ด', 'แปด', 'เก้า']
THAI_POSITIONS = ['', 'สิบ', 'ร้อย', 'พัน', 'หมื่น', 'แสน', 'ล้าน']


def _number_to_thai(n: int) -> str:
    """แปลงตัวเลขจำนวนเต็มเป็นข้อความภาษาไทย"""
    if n == 0:
        return THAI_DIGITS[0]
    
    result = ''
    str_n = str(n)
    length = len(str_n)
    
    for i, digit_char in enumerate(str_n):
        digit = int(digit_char)
        pos = length - i - 1  # position from right
        
        if digit == 0:
            continue
        
        # Handle million groups
        actual_pos = pos % 6
        if pos >= 6 and actual_pos == 0:
            # We need to add ล้าน
            pass
        
        if actual_pos == 0 and pos >= 6:
            result += THAI_POSITIONS[6]  # ล้าน
            if digit == 1 and length > 1:
                continue
        
        if actual_pos == 1 and digit == 2:
            result += 'ยี่'
        elif actual_pos == 1 and digit == 1:
            result += ''
        elif actual_pos == 0 and digit == 1 and length > 1 and pos < 6:
            result += 'เอ็ด'
        else:
            result += THAI_DIGITS[digit]
        
        if actual_pos > 0:
            result += THAI_POSITIONS[actual_pos]
    
    return result


def baht_text(amount: float) -> str:
    """แปลงจำนวนเงินเป็นข้อความภาษาไทย (บาทถ้วน/สตางค์)"""
    if amount < 0:
        return 'ลบ' + baht_text(-amount)
    
    # Round to 2 decimal places
    amount = round(amount, 2)
    
    baht_part = int(amount)
    satang_part = round((amount - baht_part) * 100)
    
    result = ''
    
    if baht_part == 0 and satang_part == 0:
        return 'ศูนย์บาทถ้วน'
    
    if baht_part > 0:
        result += _number_to_thai_full(baht_part) + 'บาท'
    
    if satang_part == 0:
        result += 'ถ้วน'
    else:
        result += _number_to_thai_full(satang_part) + 'สตางค์'
    
    return result


def _number_to_thai_full(n: int) -> str:
    """แปลงตัวเลขจำนวนเต็มเป็นข้อความภาษาไทย (full version for baht text)"""
    if n == 0:
        return 'ศูนย์'
    
    result = ''
    
    # Handle millions
    if n >= 1000000:
        millions = n // 1000000
        result += _number_to_thai_full(millions) + 'ล้าน'
        n = n % 1000000
    
    # Handle hundred thousands
    if n >= 100000:
        digit = n // 100000
        result += THAI_DIGITS[digit] + 'แสน'
        n = n % 100000
    
    # Handle ten thousands
    if n >= 10000:
        digit = n // 10000
        result += THAI_DIGITS[digit] + 'หมื่น'
        n = n % 10000
    
    # Handle thousands
    if n >= 1000:
        digit = n // 1000
        result += THAI_DIGITS[digit] + 'พัน'
        n = n % 1000
    
    # Handle hundreds
    if n >= 100:
        digit = n // 100
        result += THAI_DIGITS[digit] + 'ร้อย'
        n = n % 100
    
    # Handle tens
    if n >= 10:
        digit = n // 10
        if digit == 2:
            result += 'ยี่สิบ'
        elif digit == 1:
            result += 'สิบ'
        else:
            result += THAI_DIGITS[digit] + 'สิบ'
        n = n % 10
    
    # Handle ones
    if n > 0:
        if n == 1 and result != '':
            result += 'เอ็ด'
        else:
            result += THAI_DIGITS[n]
    
    return result


# ============================================================
# Date Formatting
# ============================================================

THAI_MONTHS = {
    '01': 'มกราคม', '02': 'กุมภาพันธ์', '03': 'มีนาคม',
    '04': 'เมษายน', '05': 'พฤษภาคม', '06': 'มิถุนายน',
    '07': 'กรกฎาคม', '08': 'สิงหาคม', '09': 'กันยายน',
    '10': 'ตุลาคม', '11': 'พฤศจิกายน', '12': 'ธันวาคม'
}


def format_date(date_str: str) -> str:
    """
    แปลงวันที่จาก format ต่างๆ เป็น DD/MM/YYYY (พ.ศ.)
    รองรับ:
      - DDMMYYYY (เช่น 01122025)
      - YYYYMMDD HH:MM:SS (เช่น 25681211 00:00:00)
      - YYYYMMDD X (เช่น 25681205 0)
    """
    if not date_str or date_str.strip() == '':
        return ''
    
    date_str = date_str.strip()
    
    # Remove time portion if present
    date_part = date_str.split(' ')[0] if ' ' in date_str else date_str
    
    if len(date_part) == 8:
        # Try to determine format
        first4 = int(date_part[:4])
        
        if first4 > 2400:
            # Format: YYYYMMDD (Buddhist Era, e.g., 25681211)
            year = date_part[:4]
            month = date_part[4:6]
            day = date_part[6:8]
        elif first4 > 1900:
            # Format: YYYYMMDD (Christian Era, e.g., 20251201)
            year_ce = int(date_part[:4])
            month = date_part[4:6]
            day = date_part[6:8]
            year = str(year_ce + 543)
        else:
            # Format: DDMMYYYY (e.g., 01122025)
            day = date_part[:2]
            month = date_part[2:4]
            year_ce = int(date_part[4:8])
            year = str(year_ce + 543)
        
        return f"{day}/{month}/{year}"
    
    return date_str


# ============================================================
# Template Selection
# ============================================================

TEMPLATE_MAP = {
    '1': 'tax_invoice.html',
    '2': 'debit_note.html',
    '3': 'credit_note.html',
}


# ============================================================
# Main Generator
# ============================================================

def generate_pdf(json_path: str, output_dir: str, templates_dir: str) -> dict:
    """
    สร้าง PDF จากไฟล์ JSON
    
    Returns:
        dict: {
            'pdf_path': path to generated PDF file,
            'pdf_base64': base64 encoded PDF string,
            'doc_number': document number
        }
    """
    # Load JSON data
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # JSON is an array, get first element
    record = data[0]
    hdr = record['ET_INVOICE_HDR'][0]
    dtl = record['ET_INVOICE_DTL']
    
    # Determine template
    form_type = str(hdr.get('PRINT_FORM_TEMPLATE', '1'))
    template_name = TEMPLATE_MAP.get(form_type, 'tax_invoice.html')
    
    # Format dates
    doc_date = format_date(hdr.get('DOC_DATE', ''))
    ref_doc_date = format_date(hdr.get('REF_DOC_DATE', ''))
    
    # Calculate Baht text
    gross_amt = float(hdr.get('GROSS_AMT', 0))
    baht_text_str = baht_text(gross_amt)
    
    # Max rows for items table
    max_rows = max(len(dtl), 10)
    
    # Setup fonts directory (absolute path with file:// URI for WeasyPrint)
    base_dir_for_fonts = os.path.dirname(os.path.abspath(templates_dir))
    fonts_dir = os.path.join(base_dir_for_fonts, 'fonts').replace('\\', '/')
    fonts_dir_uri = 'file:///' + fonts_dir
    
    # Setup Jinja2 environment
    env = Environment(loader=FileSystemLoader(templates_dir))
    template = env.get_template(template_name)
    
    # Render HTML
    html_content = template.render(
        hdr=hdr,
        dtl=dtl,
        doc_date=doc_date,
        ref_doc_date=ref_doc_date,
        baht_text=baht_text_str,
        max_rows=max_rows,
        fonts_dir=fonts_dir_uri,
    )
    
    # Generate PDF
    doc_number = hdr.get('DOC_NUMBER', 'output')
    pdf_filename = f"{doc_number}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)
    
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Convert HTML to PDF using WeasyPrint
    html = HTML(string=html_content, base_url=templates_dir)
    html.write_pdf(pdf_path)
    
    # Generate Base64 encoded PDF
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
    
    print(f"✅ Generated: {pdf_path}")
    print(f"   Form Type: {form_type} ({template_name})")
    print(f"   Doc Number: {doc_number}")
    print(f"   Date: {doc_date}")
    print(f"   Amount: {gross_amt:,.2f} ({baht_text_str})")
    print(f"   Base64 length: {len(pdf_base64)} chars")
    print()
    
    return {
        'pdf_path': pdf_path,
        'pdf_base64': pdf_base64,
        'doc_number': doc_number,
    }


def main():
    """Main entry point - process all JSON files in data/ folder"""
    # Determine paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, 'data')
    templates_dir = os.path.join(base_dir, 'templates')
    output_dir = os.path.join(base_dir, 'taxdoc')
    
    # Validate directories
    if not os.path.isdir(data_dir):
        print(f"❌ Data directory not found: {data_dir}")
        sys.exit(1)
    
    if not os.path.isdir(templates_dir):
        print(f"❌ Templates directory not found: {templates_dir}")
        sys.exit(1)
    
    # Find all JSON files
    json_files = sorted(glob.glob(os.path.join(data_dir, '*.json')))
    
    if not json_files:
        print(f"❌ No JSON files found in: {data_dir}")
        sys.exit(1)
    
    print(f"📄 Found {len(json_files)} JSON file(s)")
    print(f"📁 Templates: {templates_dir}")
    print(f"📁 Output: {output_dir}")
    print('=' * 60)
    print()
    
    results = []
    for json_path in json_files:
        try:
            result = generate_pdf(json_path, output_dir, templates_dir)
            results.append(result)
        except Exception as e:
            print(f"❌ Error processing {json_path}: {e}")
            import traceback
            traceback.print_exc()
            print()
    
    print('=' * 60)
    print(f"✅ Successfully generated {len(results)}/{len(json_files)} PDF(s)")
    print(f"📁 Output directory: {output_dir}")
    
    # Base64 data is kept in-memory as variables for API submission
    # Access via: results[i]['pdf_base64']
    for r in results:
        print(f"📝 {r['doc_number']}: Base64 length = {len(r['pdf_base64'])} chars (in-memory)")
    
    return results


if __name__ == '__main__':
    main()
