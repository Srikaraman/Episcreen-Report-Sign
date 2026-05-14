# Episcreen® Liver — PDF Signature Inserter

Internal tool for Tvaster Genkalp Pvt. Ltd.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Files required (same folder as app.py)
- `sig_lakshmi.png` — Mrs. Lakshmi Srinivasan signature (Lead Analyst)
- `sig_srikar.png`  — Mr. Srikar Raman signature (Lab Director)
- `sig_mukul.png`   — Dr. Mukul Vij signature (Pathologist)

## Usage
1. Open the app in your browser
2. Select which signatories to include (default: all 3)
3. Upload one or multiple Episcreen® Liver PDF reports
4. Click "Sign All PDFs"
5. Download individually or as a ZIP

## Notes
- Signatures are placed on the **last page** of each PDF
- Signed files are named `<original_name>_signed.pdf`
- Bulk ZIP download available when multiple files are signed
