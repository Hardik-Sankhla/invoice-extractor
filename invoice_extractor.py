#!/usr/bin/env python3

import os
import io
import json
import csv
import logging
import tempfile

import streamlit as st
from dotenv import load_dotenv
from PIL import Image
import pytesseract
import pdfplumber
from groq import Groq

# ─── Windows: auto-detect Tesseract binary ────────────────────────────────────
_win_tess = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if os.path.exists(_win_tess):
    pytesseract.pytesseract.tesseract_cmd = _win_tess

# ─── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Invoice Extractor AI",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Syne:wght@400;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Syne', sans-serif; background-color: #0a0a0f; color: #e8e8f0; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 4rem; max-width: 1400px; }

[data-testid="stSidebar"] { background: #0f0f1a; border-right: 1px solid #1e1e2e; }
[data-testid="stSidebar"] .stMarkdown p { color: #8888aa; font-size: 0.82rem; line-height: 1.6; }

.hero-title {
    font-family: 'Syne', sans-serif; font-size: 2.6rem; font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, #00d4aa 0%, #00a8ff 50%, #7b61ff 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    background-clip: text; margin-bottom: 0.2rem; line-height: 1.1;
}
.hero-sub {
    font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; color: #555577;
    letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 2rem;
}
.card { background: #111120; border: 1px solid #1e1e30; border-radius: 12px; padding: 1.4rem 1.6rem; margin-bottom: 1rem; }
.card-accent { border-left: 3px solid #00d4aa; }
.card-warn   { border-left: 3px solid #ffaa00; }
.card-error  { border-left: 3px solid #ff4444; }

.section-label {
    font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 600;
    letter-spacing: 0.18em; text-transform: uppercase; color: #00d4aa; margin-bottom: 0.7rem;
}
.badge {
    display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem;
    font-weight: 600; letter-spacing: 0.08em; padding: 0.22rem 0.75rem;
    border-radius: 100px; text-transform: uppercase;
}
.badge-success { background: #00d4aa18; color: #00d4aa; border: 1px solid #00d4aa40; }
.badge-error   { background: #ff444418; color: #ff6666; border: 1px solid #ff444440; }
.badge-info    { background: #00a8ff18; color: #00a8ff; border: 1px solid #00a8ff40; }
.badge-warn    { background: #ffaa0018; color: #ffaa00; border: 1px solid #ffaa0040; }
.badge-lang    { background: #7b61ff18; color: #aa88ff; border: 1px solid #7b61ff40; }
.badge-pdf     { background: #ff6b3518; color: #ff9966; border: 1px solid #ff6b3540; }

.pipeline { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin: 1rem 0 1.4rem; }
.pipe-step {
    font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #9999bb;
    background: #16162a; border: 1px solid #2a2a40; border-radius: 6px;
    padding: 0.3rem 0.75rem; white-space: nowrap;
}
.pipe-arrow { color: #333355; font-size: 0.9rem; }

.json-block {
    font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; background: #070710;
    border: 1px solid #1e1e30; border-radius: 10px; padding: 1.2rem 1.4rem;
    overflow-x: auto; line-height: 1.7; color: #c0c0e0;
}
.field-row {
    display: flex; justify-content: space-between; align-items: baseline;
    padding: 0.5rem 0; border-bottom: 1px solid #16162a;
}
.field-row:last-child { border-bottom: none; }
.field-key { font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: #00d4aa; min-width: 160px; }
.field-val { font-family: 'Syne', sans-serif; font-size: 0.95rem; font-weight: 600; color: #e8e8f0; text-align: right; }
.field-null { font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: #44445a; }

.li-table { width: 100%; border-collapse: collapse; margin-top: 0.5rem; }
.li-table th {
    font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; letter-spacing: 0.12em;
    text-transform: uppercase; color: #555577; padding: 0.4rem 0.6rem;
    border-bottom: 1px solid #1e1e30; text-align: left;
}
.li-table td {
    font-family: 'Syne', sans-serif; font-size: 0.88rem; color: #c0c0e0;
    padding: 0.55rem 0.6rem; border-bottom: 1px solid #12121f;
}
.li-table tr:last-child td { border-bottom: none; }
.li-table tr:hover td { background: #13131f; }

.ocr-text {
    font-family: 'JetBrains Mono', monospace; font-size: 0.76rem; background: #070710;
    border: 1px dashed #1e1e2e; border-radius: 8px; padding: 1rem 1.2rem;
    color: #66668a; white-space: pre-wrap; max-height: 220px; overflow-y: auto; line-height: 1.6;
}
.lang-banner {
    background: linear-gradient(90deg, #7b61ff18, #00a8ff08);
    border: 1px solid #7b61ff30; border-radius: 10px;
    padding: 0.7rem 1.1rem; margin-bottom: 1rem;
    display: flex; align-items: center; gap: 0.7rem; flex-wrap: wrap;
}
.lang-banner-label { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #666688; }
.lang-banner-val { font-family: 'Syne', sans-serif; font-size: 0.9rem; font-weight: 700; color: #aa88ff; }
.translate-note { font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #444466; margin-left: auto; }

.metric-grid { display: flex; gap: 0.8rem; flex-wrap: wrap; margin-bottom: 1.2rem; }
.metric-card {
    flex: 1; min-width: 100px; background: #111120; border: 1px solid #1e1e30;
    border-radius: 10px; padding: 0.9rem 1.1rem; text-align: center;
}
.metric-val { font-family: 'Syne', sans-serif; font-size: 1.5rem; font-weight: 800; color: #00d4aa; line-height: 1; }
.metric-lbl {
    font-family: 'JetBrains Mono', monospace; font-size: 0.62rem; letter-spacing: 0.12em;
    text-transform: uppercase; color: #444466; margin-top: 0.3rem;
}
.dl-row { display: flex; gap: 0.7rem; flex-wrap: wrap; }
hr { border-color: #1a1a2e; margin: 1.5rem 0; }

.stFileUploader > div {
    background: #111120 !important; border: 1.5px dashed #2a2a44 !important;
    border-radius: 12px !important; padding: 1.5rem !important;
}
.stFileUploader > div:hover { border-color: #00d4aa !important; }
.stTextInput > div > input {
    background: #111120 !important; border: 1px solid #2a2a44 !important;
    border-radius: 8px !important; color: #e8e8f0 !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 0.85rem !important;
}
.stButton > button {
    background: linear-gradient(135deg, #00d4aa, #00a8ff) !important;
    color: #000 !important; font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important; font-size: 0.95rem !important;
    border: none !important; border-radius: 8px !important;
    padding: 0.65rem 2rem !important; width: 100%;
}
.stButton > button:hover { opacity: 0.85 !important; }
.stDownloadButton > button {
    background: #16162a !important; color: #00d4aa !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 0.8rem !important;
    border: 1px solid #00d4aa40 !important; border-radius: 8px !important;
    padding: 0.5rem 1.2rem !important;
}
div[data-testid="stExpander"] {
    background: #111120 !important; border: 1px solid #1e1e30 !important; border-radius: 10px !important;
}
.stSpinner > div { border-top-color: #00d4aa !important; }
.stTabs [data-baseweb="tab-list"] { background: #111120; border-radius: 8px; gap: 4px; padding: 4px; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: #666688 !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 0.78rem !important;
    border-radius: 6px !important;
}
.stTabs [aria-selected="true"] { background: #1e1e30 !important; color: #00d4aa !important; }
</style>
""", unsafe_allow_html=True)

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ─── Constants ────────────────────────────────────────────────────────────────
MODEL        = "llama-3.3-70b-versatile"
MAX_TOKENS   = 2048
IMAGE_TYPES  = ["png", "jpg", "jpeg", "tiff", "tif", "bmp", "webp"]
PDF_TYPES    = ["pdf"]
ALL_TYPES    = IMAGE_TYPES + PDF_TYPES

LANGUAGE_FLAGS = {
    "arabic":     "🇸🇦 Arabic",
    "german":     "🇩🇪 German",
    "japanese":   "🇯🇵 Japanese",
    "chinese":    "🇨🇳 Chinese",
    "french":     "🇫🇷 French",
    "spanish":    "🇪🇸 Spanish",
    "italian":    "🇮🇹 Italian",
    "portuguese": "🇧🇷 Portuguese",
    "russian":    "🇷🇺 Russian",
    "korean":     "🇰🇷 Korean",
    "hindi":      "🇮🇳 Hindi",
    "dutch":      "🇳🇱 Dutch",
    "english":    "🇬🇧 English",
}

SYSTEM_PROMPT = """You are a world-class multilingual invoice data extraction and translation engine.

INPUT: You receive raw text extracted from an invoice. The invoice may be in ANY language — Arabic, Chinese, Japanese, German, French, Spanish, Hindi, or any other language.

YOUR TASKS:
1. Detect the original language of the invoice
2. Intelligently correct any OCR errors or encoding artifacts
3. Extract all invoice fields accurately from the original language
4. Translate ALL extracted field values to English
5. Return ONLY a valid JSON object — no explanation, no markdown, no code fences

OUTPUT — return EXACTLY this JSON structure:
{
  "detected_language": "English name of the language (e.g. Arabic, German, Japanese)",
  "invoice_number": "invoice number in English",
  "date": "date in English format (e.g. April 23, 2026)",
  "vendor": "vendor/company name transliterated or translated to English",
  "vendor_address": "vendor address in English",
  "bill_to": "customer/recipient name in English",
  "bill_to_address": "customer address in English",
  "subtotal": "subtotal amount with currency symbol",
  "tax": "tax amount with rate and currency symbol",
  "total": "total amount with currency symbol",
  "currency": "3-letter ISO currency code (e.g. USD, EUR, SAR, JPY, CNY)",
  "line_items": [
    {
      "name": "item name translated to English",
      "quantity": "quantity as string",
      "unit_price": "unit price as string",
      "total_price": "line total as string"
    }
  ],
  "notes": "any footer notes translated to English, or null"
}

STRICT RULES:
- detected_language must be the full English name of the source language
- ALL values must be in English — translate vendor names, addresses, item names, notes
- For amounts: keep the original currency symbol and number, just translate labels
- If a field is not present in the invoice, set it to null
- line_items must always be an array (use [] if none found)
- Do NOT include text outside the JSON object
- Do NOT use markdown code fences
- Output must be directly parseable by json.loads()"""

# ─── Core Functions ───────────────────────────────────────────────────────────

def load_api_key(manual_key: str = "") -> str:
    load_dotenv()
    key = manual_key.strip() or os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise EnvironmentError("GROQ_API_KEY missing. Add it in the sidebar or .env file.")
    return key


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using pdfplumber (handles all Unicode languages)."""
    pages_text = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        total = len(pdf.pages)
        logger.info(f"PDF has {total} page(s).")
        for i, page in enumerate(pdf.pages):
            text = page.extract_text(x_tolerance=2, y_tolerance=2)
            if text and text.strip():
                pages_text.append(f"--- Page {i+1} ---\n{text.strip()}")
    combined = "\n\n".join(pages_text)
    if not combined.strip():
        raise ValueError("PDF appears to have no extractable text. It may be a scanned PDF.")
    return combined.strip()


def extract_text_from_image(file_bytes: bytes) -> str:
    """Extract text from image using Tesseract OCR."""
    image = Image.open(io.BytesIO(file_bytes))
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    try:
        text = pytesseract.image_to_string(image, config="--oem 3 --psm 6")
    except pytesseract.TesseractNotFoundError:
        raise RuntimeError(
            "Tesseract OCR not found. Install from: https://github.com/tesseract-ocr/tesseract\n"
            "Windows: winget install UB-Mannheim.TesseractOCR"
        )
    except Exception as e:
        raise RuntimeError(f"OCR failed: {e}")
    if not text or not text.strip():
        raise ValueError("OCR returned empty text — image may be blank or unreadable.")
    return text.strip()


def extract_text(file_bytes: bytes, filename: str) -> tuple[str, str]:
    """Route to correct extractor based on file type. Returns (text, method)."""
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        logger.info("Routing to pdfplumber for PDF extraction.")
        text = extract_text_from_pdf(file_bytes)
        return text, "PDF Text Extraction"
    else:
        logger.info("Routing to Tesseract OCR for image extraction.")
        text = extract_text_from_image(file_bytes)
        return text, "Tesseract OCR"


def call_groq(raw_text: str, api_key: str) -> dict:
    """Send extracted text to Groq LLM for structured extraction + translation."""
    client = Groq(api_key=api_key)
    logger.info("Calling Groq LLM for extraction and translation...")
    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            temperature=0.0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": f"Extract and translate all invoice data to English from this text:\n\n{raw_text}"},
            ],
        )
    except Exception as e:
        raise RuntimeError(f"Groq API failed: {e}")

    raw = response.choices[0].message.content
    if not raw or not raw.strip():
        raise ValueError("Groq returned an empty response.")
    return parse_json_response(raw.strip())


def parse_json_response(raw: str) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = "\n".join(l for l in cleaned.splitlines() if not l.strip().startswith("```")).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}\n\nRaw output:\n{raw}")

    required = {
        "detected_language", "invoice_number", "date", "vendor", "vendor_address",
        "bill_to", "bill_to_address", "subtotal", "tax", "total", "currency",
        "line_items", "notes"
    }
    for key in required:
        if key not in data:
            data[key] = [] if key == "line_items" else None
    if not isinstance(data.get("line_items"), list):
        data["line_items"] = []
    return data


def to_csv(data: dict) -> str:
    """Convert extracted invoice data to CSV string."""
    output = io.StringIO()
    w = csv.writer(output)
    w.writerow(["Field", "Value"])
    scalar_fields = [
        ("Detected Language", "detected_language"),
        ("Invoice Number",    "invoice_number"),
        ("Date",              "date"),
        ("Vendor",            "vendor"),
        ("Vendor Address",    "vendor_address"),
        ("Bill To",           "bill_to"),
        ("Bill To Address",   "bill_to_address"),
        ("Subtotal",          "subtotal"),
        ("Tax",               "tax"),
        ("Total",             "total"),
        ("Currency",          "currency"),
        ("Notes",             "notes"),
    ]
    for label, key in scalar_fields:
        w.writerow([label, data.get(key) or ""])
    w.writerow([])
    w.writerow(["Line Items"])
    w.writerow(["Name", "Quantity", "Unit Price", "Total Price"])
    for item in data.get("line_items", []):
        w.writerow([
            item.get("name", ""),
            item.get("quantity", ""),
            item.get("unit_price", ""),
            item.get("total_price", ""),
        ])
    return output.getvalue()

# ─── UI Renderers ─────────────────────────────────────────────────────────────

def render_language_banner(data: dict):
    lang_raw = (data.get("detected_language") or "Unknown").lower()
    lang_display = LANGUAGE_FLAGS.get(lang_raw, f"🌐 {data.get('detected_language', 'Unknown')}")
    currency = data.get("currency") or "—"
    is_english = lang_raw == "english"
    translate_msg = "No translation needed" if is_english else "✓ Translated to English"
    st.markdown(f"""
    <div class="lang-banner">
        <span class="lang-banner-label">Detected Language</span>
        <span class="lang-banner-val">{lang_display}</span>
        <span class="badge badge-info">{currency}</span>
        <span class="translate-note">{translate_msg}</span>
    </div>
    """, unsafe_allow_html=True)


def render_metrics(data: dict):
    scalar_keys = ["invoice_number", "date", "vendor", "total"]
    filled   = sum(1 for k in scalar_keys if data.get(k))
    li_count = len(data.get("line_items", []))
    has_addr = bool(data.get("vendor_address") or data.get("bill_to_address"))
    lang     = (data.get("detected_language") or "?")[:3].upper()
    st.markdown(f"""
    <div class="metric-grid">
        <div class="metric-card"><div class="metric-val">{filled}/4</div><div class="metric-lbl">Core Fields</div></div>
        <div class="metric-card"><div class="metric-val">{li_count}</div><div class="metric-lbl">Line Items</div></div>
        <div class="metric-card"><div class="metric-val">{'✓' if has_addr else '—'}</div><div class="metric-lbl">Addresses</div></div>
        <div class="metric-card"><div class="metric-val">{lang}</div><div class="metric-lbl">Source Lang</div></div>
    </div>
    """, unsafe_allow_html=True)


def render_fields(data: dict):
    st.markdown('<div class="section-label">📋 Invoice Details</div>', unsafe_allow_html=True)
    fields = [
        ("Invoice No.",      "invoice_number"),
        ("Date",             "date"),
        ("Vendor",           "vendor"),
        ("Vendor Address",   "vendor_address"),
        ("Bill To",          "bill_to"),
        ("Bill To Address",  "bill_to_address"),
        ("Subtotal",         "subtotal"),
        ("Tax",              "tax"),
        ("Total",            "total"),
        ("Notes",            "notes"),
    ]
    rows = ""
    for label, key in fields:
        val = data.get(key)
        val_html = (f'<span class="field-val">{val}</span>' if val
                    else '<span class="field-null">—</span>')
        rows += f'<div class="field-row"><span class="field-key">{label}</span>{val_html}</div>'
    st.markdown(f'<div class="card card-accent">{rows}</div>', unsafe_allow_html=True)


def render_line_items(data: dict):
    st.markdown('<div class="section-label">🛒 Line Items (EN)</div>', unsafe_allow_html=True)
    items = data.get("line_items", [])
    if items:
        rows_html = "".join(
            f"<tr>"
            f"<td>{i.get('name','—')}</td>"
            f"<td>{i.get('quantity','—')}</td>"
            f"<td>{i.get('unit_price','—')}</td>"
            f"<td>{i.get('total_price','—')}</td>"
            f"</tr>"
            for i in items
        )
        st.markdown(f"""
        <div class="card">
          <table class="li-table">
            <thead><tr><th>Item Name</th><th>Qty</th><th>Unit Price</th><th>Total</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown('<div class="card"><span class="field-null">No line items detected</span></div>',
                    unsafe_allow_html=True)


def render_downloads(data: dict, filename_stem: str):
    st.markdown('<div class="section-label">⬇ Export</div>', unsafe_allow_html=True)
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    csv_str  = to_csv(data)
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label="⬇  JSON",
            data=json_str,
            file_name=f"{filename_stem}_extracted.json",
            mime="application/json",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            label="⬇  CSV",
            data=csv_str,
            file_name=f"{filename_stem}_extracted.csv",
            mime="text/csv",
            use_container_width=True,
        )


def render_json_tab(data: dict):
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    st.markdown(f'<div class="json-block">{json_str}</div>', unsafe_allow_html=True)


def render_error(title: str, msg: str):
    st.markdown(f"""
    <div class="card card-error">
        <span class="badge badge-error">{title}</span>
        <div style="margin-top:0.7rem;font-family:'JetBrains Mono',monospace;
                    font-size:0.8rem;color:#ff6666;white-space:pre-wrap;">{msg}</div>
    </div>""", unsafe_allow_html=True)

# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div style="margin-bottom:1.5rem;">
        <div style="font-family:'Syne',sans-serif;font-size:1.1rem;font-weight:800;
                    color:#e8e8f0;letter-spacing:-0.01em;">⚙ Configuration</div>
    </div>""", unsafe_allow_html=True)

    manual_key = st.text_input(
        "Groq API Key", type="password", placeholder="gsk_...",
        help="Leave blank to use GROQ_API_KEY from .env",
    )

    st.markdown("---")
    st.markdown("""
    <div class="section-label">📡 Model</div>
    <div style="font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#9999bb;
                background:#16162a;border:1px solid #2a2a40;border-radius:6px;
                padding:0.5rem 0.8rem;margin-bottom:1rem;">llama-3.3-70b-versatile</div>

    <div class="section-label">🔄 Pipeline</div>
    <div style="font-family:'JetBrains Mono',monospace;font-size:0.72rem;color:#555577;line-height:2.2;">
        PDF → pdfplumber → Text<br>
        Image → Tesseract → Text<br>
        Text → Groq LLM<br>
        LLM → Extract + Translate<br>
        Output → English JSON
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div class="section-label">🌍 Supported Languages</div>
    <p>Arabic · Chinese · Japanese<br>German · French · Spanish<br>Italian · Portuguese · Russian<br>Korean · Hindi · Dutch · English<br>+ any language Groq supports</p>

    <div class="section-label" style="margin-top:1rem;">📎 File Formats</div>
    <p>
        <span class="badge badge-pdf" style="margin-right:4px;">PDF</span>
        <span class="badge badge-info" style="margin-right:4px;">PNG</span>
        <span class="badge badge-info" style="margin-right:4px;">JPG</span>
        <span class="badge badge-info" style="margin-right:4px;">TIFF</span>
        <span class="badge badge-info" style="margin-right:4px;">BMP</span>
        <span class="badge badge-info">WEBP</span>
    </p>

    <div class="section-label" style="margin-top:1rem;">ℹ️ Requires</div>
    <p>Tesseract OCR (for images).<br>
    <a href="https://github.com/tesseract-ocr/tesseract" target="_blank"
       style="color:#00a8ff;text-decoration:none;">→ Install Tesseract</a></p>
    """, unsafe_allow_html=True)

# ─── Main Layout ──────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero-title">Invoice Extractor AI</div>
<div class="hero-sub">Multilingual · PDF & Images · Auto-Translate to English · Groq LLaMA 3.3 70B</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="pipeline">
    <span class="pipe-step">📄 PDF / 🖼 Image</span>
    <span class="pipe-arrow">→</span>
    <span class="pipe-step">📖 pdfplumber / 🔍 OCR</span>
    <span class="pipe-arrow">→</span>
    <span class="pipe-step">🌍 Detect Language</span>
    <span class="pipe-arrow">→</span>
    <span class="pipe-step">🤖 LLaMA 3.3 70B</span>
    <span class="pipe-arrow">→</span>
    <span class="pipe-step">🇬🇧 English JSON</span>
</div>
""", unsafe_allow_html=True)

col_left, col_right = st.columns([1, 1.4], gap="large")

# ─── Left: Upload ─────────────────────────────────────────────────────────────

with col_left:
    st.markdown('<div class="section-label">📤 Upload Invoice</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        label="invoice_upload",
        type=ALL_TYPES,
        label_visibility="collapsed",
        help="Supports PDF and images in any language",
    )

    if uploaded_file:
        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        is_pdf = ext == "pdf"

        if is_pdf:
            st.markdown(f"""
            <div class="card" style="text-align:center;padding:2.2rem 1rem;">
                <div style="font-size:2.8rem;margin-bottom:0.6rem;">📄</div>
                <div style="font-family:'Syne',sans-serif;font-size:1rem;font-weight:700;
                            color:#ff9966;margin-bottom:0.4rem;">{uploaded_file.name}</div>
                <span class="badge badge-pdf">PDF Document</span>
            </div>""", unsafe_allow_html=True)
        else:
            image = Image.open(uploaded_file)
            st.image(image, caption=uploaded_file.name, use_container_width=True)

        size_kb = uploaded_file.size // 1024
        st.markdown(f"""
        <div style="margin-top:0.6rem;display:flex;gap:0.6rem;flex-wrap:wrap;">
            <span class="badge badge-info">{uploaded_file.name}</span>
            <span class="badge badge-warn">{size_kb} KB</span>
            <span class="badge {'badge-pdf' if is_pdf else 'badge-success'}">{ext.upper()}</span>
        </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        extract_clicked = st.button("🚀  Extract & Translate to English", use_container_width=True)
    else:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3rem 1rem;">
            <div style="font-size:2.5rem;margin-bottom:0.8rem;">🧾</div>
            <div style="font-family:'Syne',sans-serif;font-size:0.9rem;color:#333355;line-height:1.7;">
                Upload a PDF or image invoice<br>
                <span style="color:#444466;font-size:0.82rem;">Arabic · Chinese · Japanese · German<br>French · Spanish + any language</span>
            </div>
        </div>""", unsafe_allow_html=True)
        extract_clicked = False

# ─── Right: Results ───────────────────────────────────────────────────────────

with col_right:
    st.markdown('<div class="section-label">📊 Extraction Result</div>', unsafe_allow_html=True)

    if not uploaded_file:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3.5rem 1rem;">
            <div style="font-size:2rem;margin-bottom:0.7rem;">⏳</div>
            <div style="font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#333355;">
                Awaiting file upload...
            </div>
        </div>""", unsafe_allow_html=True)

    elif extract_clicked:
        # ── Validate API key ──
        try:
            api_key = load_api_key(manual_key)
        except EnvironmentError as e:
            render_error("API Key Error", str(e))
            st.stop()

        raw_text    = None
        extract_method = None

        # ── Step 1: Extract text ──
        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()
        spinner_msg = "📖 Extracting text from PDF..." if ext == "pdf" else "🔍 Running Tesseract OCR..."

        with st.spinner(spinner_msg):
            try:
                file_bytes = uploaded_file.read()
                raw_text, extract_method = extract_text(file_bytes, uploaded_file.name)
                logger.info(f"Text extracted via {extract_method}: {len(raw_text)} chars.")
            except Exception as e:
                render_error("Text Extraction Failed", str(e))
                st.stop()

        # ── Step 2: LLM extraction + translation ──
        with st.spinner("🌍 Detecting language, extracting & translating to English..."):
            try:
                result = call_groq(raw_text, api_key)
                logger.info(f"Extraction complete. Language: {result.get('detected_language')}")
            except Exception as e:
                render_error("LLM Extraction Failed", str(e))
                st.stop()

        # ── Success banner ──
        lang_raw = (result.get("detected_language") or "").lower()
        lang_display = LANGUAGE_FLAGS.get(lang_raw, f"🌐 {result.get('detected_language','Unknown')}")
        st.markdown(f"""
        <div style="display:flex;gap:0.6rem;align-items:center;flex-wrap:wrap;margin-bottom:1rem;">
            <span class="badge badge-success">✓ Extraction Complete</span>
            <span class="badge badge-lang">{lang_display}</span>
            <span class="badge badge-info">{extract_method}</span>
        </div>""", unsafe_allow_html=True)

        render_metrics(result)
        render_language_banner(result)

        # ── Tabs: Fields / Line Items / JSON / Raw Text ──
        tab1, tab2, tab3, tab4 = st.tabs(["📋 Fields", "🛒 Line Items", "{ } JSON", "🔤 Raw Text"])

        with tab1:
            render_fields(result)

        with tab2:
            render_line_items(result)

        with tab3:
            render_json_tab(result)

        with tab4:
            st.markdown(f'<div class="ocr-text">{raw_text}</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        filename_stem = uploaded_file.name.rsplit(".", 1)[0]
        render_downloads(result, filename_stem)

    else:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3rem 1rem;">
            <div style="font-size:2rem;margin-bottom:0.7rem;">👆</div>
            <div style="font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#333355;">
                Click <strong style="color:#00d4aa">Extract & Translate to English</strong><br>to run the pipeline
            </div>
        </div>""", unsafe_allow_html=True)