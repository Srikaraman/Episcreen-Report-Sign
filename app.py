"""
Episcreen® Liver — Bulk PDF Signature Inserter
Tvaster Genkalp Pvt. Ltd.

Automatically inserts 3 signatures (Mrs. Lakshmi Srinivasan, Mr. Srikar Raman, Dr. Mukul Vij)
onto the last page of uploaded Episcreen® Liver report PDFs.
"""

import streamlit as st
import fitz  # pymupdf
import io
import zipfile
import os
from PIL import Image
from pathlib import Path
from datetime import datetime

# ─── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Episcreen® Liver — PDF Signer",
    page_icon="🖊️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Signature positions in PDF coordinate space (612×792 pt) ──────────────────
SIG_RECTS = {
    "lakshmi": fitz.Rect(82, 418, 165, 475),
    "srikar":  fitz.Rect(262, 410, 352, 475),
    "mukul":   fitz.Rect(418, 416, 520, 475),
}

SIG_LABELS = {
    "lakshmi": "Mrs. Lakshmi Srinivasan (Lead Analyst)",
    "srikar":  "Mr. Srikar Raman (Lab Director)",
    "mukul":   "Dr. Mukul Vij (Pathologist)",
}

# ─── Load signature images (bundled alongside this script) ─────────────────────
@st.cache_resource
def load_signatures():
    base = Path(__file__).parent
    sigs = {}
    for name in ["lakshmi", "srikar", "mukul"]:
        path = base / f"sig_{name}.png"
        if path.exists():
            sigs[name] = Image.open(path).convert("RGBA")
        else:
            sigs[name] = None
    return sigs

def sign_pdf(pdf_bytes: bytes, sigs: dict, selected: dict) -> bytes:
    """Insert selected signatures onto the last page of a PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    last_page = doc[-1]

    for name, rect in SIG_RECTS.items():
        if selected.get(name) and sigs.get(name) is not None:
            buf = io.BytesIO()
            sigs[name].save(buf, format="PNG")
            buf.seek(0)
            last_page.insert_image(rect, stream=buf.getvalue(), keep_proportion=True)

    out_buf = io.BytesIO()
    doc.save(out_buf, garbage=4, deflate=True)
    doc.close()
    return out_buf.getvalue()

def render_last_page_preview(pdf_bytes: bytes, scale: float = 1.5) -> bytes:
    """Render last page of PDF as PNG for preview."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc[-1]
    mat = fitz.Matrix(scale, scale)
    pix = page.get_pixmap(matrix=mat)
    png_bytes = pix.tobytes("png")
    doc.close()
    return png_bytes

def get_signed_filename(original_name: str) -> str:
    name = Path(original_name).stem
    return f"{name}_signed.pdf"

# ═══════════════════════════════════════════════════════════════════════════════
# UI
# ═══════════════════════════════════════════════════════════════════════════════

# Header
col_logo, col_title = st.columns([1, 6])
with col_logo:
    st.markdown("### 🖊️")
with col_title:
    st.markdown("## Episcreen® Liver — PDF Signature Inserter")
    st.caption("Tvaster Genkalp Pvt. Ltd. · Internal Tool")

st.divider()

# Load signatures
sigs = load_signatures()

# ── Sidebar: signature status ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔏 Signature Status")
    for name, label in SIG_LABELS.items():
        status = "✅ Loaded" if sigs.get(name) else "❌ Missing"
        color = "green" if sigs.get(name) else "red"
        st.markdown(f":{color}[{status}]  \n**{label}**")
    
    st.divider()
    st.markdown("### ⚙️ Settings")
    all_pages_preview = st.checkbox("Show full-page preview", value=False,
                                     help="Renders entire last page. Slower for bulk.")

# ── Signature selection ──────────────────────────────────────────────────────────
st.markdown("### 1 · Select Signatories")
sel_cols = st.columns(3)
selected = {}
with sel_cols[0]:
    selected["lakshmi"] = st.checkbox("Mrs. Lakshmi Srinivasan", value=True,
                                       disabled=sigs.get("lakshmi") is None)
with sel_cols[1]:
    selected["srikar"] = st.checkbox("Mr. Srikar Raman", value=True,
                                      disabled=sigs.get("srikar") is None)
with sel_cols[2]:
    selected["mukul"] = st.checkbox("Dr. Mukul Vij", value=True,
                                     disabled=sigs.get("mukul") is None)

st.divider()

# ── File uploader ────────────────────────────────────────────────────────────────
st.markdown("### 2 · Upload PDF Reports")
uploaded_files = st.file_uploader(
    "Upload one or more Episcreen® Liver PDF reports",
    type=["pdf"],
    accept_multiple_files=True,
    help="Reports should follow the standard Episcreen® Liver format with signature lines on the last page.",
)

if not uploaded_files:
    st.info("⬆️ Upload PDF files above to begin. Supports bulk upload — all files will be signed in one click.")
    st.stop()

# ── Process ──────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(f"### 3 · Sign & Download  ({len(uploaded_files)} file{'s' if len(uploaded_files)>1 else ''} ready)")

if not any(selected.values()):
    st.warning("Please select at least one signatory above.")
    st.stop()

sign_all = st.button("🖊️ Sign All PDFs", type="primary", use_container_width=True)

if sign_all:
    results = []
    errors = []
    
    progress_bar = st.progress(0, text="Signing reports…")
    
    for i, uploaded_file in enumerate(uploaded_files):
        try:
            pdf_bytes = uploaded_file.read()
            signed_bytes = sign_pdf(pdf_bytes, sigs, selected)
            results.append({
                "name": get_signed_filename(uploaded_file.name),
                "bytes": signed_bytes,
                "original": uploaded_file.name,
            })
        except Exception as e:
            errors.append({"name": uploaded_file.name, "error": str(e)})
        
        progress_bar.progress((i + 1) / len(uploaded_files),
                               text=f"Signed {i+1} / {len(uploaded_files)}: {uploaded_file.name}")
    
    progress_bar.empty()
    
    # ── Results ────────────────────────────────────────────────────────────────
    if errors:
        st.error(f"⚠️ {len(errors)} file(s) failed:")
        for e in errors:
            st.markdown(f"- **{e['name']}**: {e['error']}")
    
    if results:
        success_count = len(results)
        st.success(f"✅ {success_count} report{'s' if success_count>1 else ''} signed successfully!")
        
        # Show preview(s)
        st.markdown("#### Preview (last page with signatures)")
        
        preview_cols = st.columns(min(success_count, 3))
        for idx, r in enumerate(results[:6]):  # limit preview to 6
            with preview_cols[idx % 3]:
                try:
                    preview_png = render_last_page_preview(r["bytes"], scale=1.2)
                    # Crop to signature area only for speed
                    if not all_pages_preview:
                        doc = fitz.open(stream=r["bytes"], filetype="pdf")
                        page = doc[-1]
                        mat = fitz.Matrix(2.5, 2.5)
                        clip = fitz.Rect(60, 390, 560, 530)
                        pix = page.get_pixmap(matrix=mat, clip=clip)
                        preview_png = pix.tobytes("png")
                        doc.close()
                    st.image(preview_png, caption=r["original"], use_container_width=True)
                except Exception:
                    st.caption(f"Preview unavailable for {r['original']}")
        
        st.divider()
        
        # ── Downloads ──────────────────────────────────────────────────────────
        if success_count == 1:
            st.download_button(
                label=f"⬇️ Download: {results[0]['name']}",
                data=results[0]["bytes"],
                file_name=results[0]["name"],
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
        else:
            # Bulk ZIP download
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for r in results:
                    zf.writestr(r["name"], r["bytes"])
            zip_buf.seek(0)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            zip_name = f"Episcreen_Signed_Reports_{timestamp}.zip"
            
            st.download_button(
                label=f"⬇️ Download All {success_count} Signed PDFs (.zip)",
                data=zip_buf.getvalue(),
                file_name=zip_name,
                mime="application/zip",
                type="primary",
                use_container_width=True,
            )
            
            # Also offer individual downloads
            with st.expander("⬇️ Download individual files"):
                for r in results:
                    st.download_button(
                        label=f"📄 {r['name']}",
                        data=r["bytes"],
                        file_name=r["name"],
                        mime="application/pdf",
                        key=f"dl_{r['name']}",
                    )

# ── Footer ───────────────────────────────────────────────────────────────────────
st.divider()
st.caption("Tvaster Genkalp Pvt. Ltd. · IIT Madras Research Park, Chennai · reports@tvastergen.com")
