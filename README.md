# Tax Invoice PDF Generator

โปรแกรมสร้างเอกสารใบกำกับภาษี (PDF) จากข้อมูล JSON โดยใช้ Jinja2 + WeasyPrint

## ฟีเจอร์หลัก

- รองรับ **3 ประเภทแบบฟอร์ม**:
  - ใบแจ้งหนี้ / ใบกำกับภาษี
  - ใบเพิ่มหนี้(ขาย) / ใบกำกับภาษี
  - ใบลดหนี้(ขาย) / ใบกำกับภาษี
- แปลงวันที่จาก ค.ศ. เป็น **พ.ศ.** อัตโนมัติ
- แปลงจำนวนเงินเป็น **ตัวอักษรภาษาไทย** (บาทถ้วน/สตางค์)
- ใช้ฟอนต์ **Sarabun** จาก Google Fonts
- ประมวลผลแบบ **Batch Mode** (ทุกไฟล์ใน `data/`)
- เก็บ **PDF Base64** เป็นตัวแปรสำหรับส่งต่อ API

## การติดตั้ง

```bash
# ติดตั้ง GTK3-Runtime (จำเป็นสำหรับ WeasyPrint บน Windows)
# ดาวน์โหลดจาก: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases

# ติดตั้ง Python dependencies
pip install -r requirements.txt
```

## วิธีใช้งาน

```bash
# Batch mode - ประมวลผลทุกไฟล์ JSON ในโฟลเดอร์ data/
python generate_invoice.py
```

## โครงสร้างโฟลเดอร์

```
TaxInvoice/
├── data/           # ไฟล์ JSON ข้อมูลใบกำกับภาษี
├── templates/      # HTML Templates (Jinja2)
├── fonts/          # Sarabun font files
├── taxdoc/         # Output PDF files
├── doc/            # เอกสารอ้างอิง
└── generate_invoice.py
```

## ประเภทแบบฟอร์ม

| PRINT_FORM_TEMPLATE | แบบฟอร์ม | Template |
|---|---|---|
| 1 | ใบแจ้งหนี้/ใบกำกับภาษี | `tax_invoice.html` |
| 2 | ใบเพิ่มหนี้/ใบกำกับภาษี | `debit_note.html` |
| 3 | ใบลดหนี้/ใบกำกับภาษี | `credit_note.html` |
