# 🧾 Invoice Extractor

> A production-ready Streamlit app that extracts structured JSON data from invoice images using **Tesseract OCR** + **Groq LLM (LLaMA 3 70B)** — managed with **uv**.

---

## 📌 Overview

`invoice_extractor.py` is a single-file Python application with a dark-themed Streamlit UI that automates invoice data extraction via a two-stage pipeline:

```
Invoice Image  →  Tesseract OCR  →  Raw Text  →  Groq LLM  →  Structured JSON
```

It handles real-world OCR noise (misread characters, garbled rows, broken columns) by passing the raw text through a prompt-engineered LLaMA 3 70B model that intelligently corrects errors and returns clean, structured output.

---

## ✨ Features

- 🖥️ **Streamlit UI** — dark terminal-themed interface, no CLI needed
- 🔍 **OCR-first pipeline** — works entirely via text; no vision model required
- 🤖 **Groq LLM extraction** — uses `llama3-70b-8192` for intelligent parsing
- 🧹 **OCR noise correction** — system prompt handles common OCR misreads
- 📦 **Single file** — zero folder structure, zero extra modules
- ⚙️ **Robust error handling** — covers missing keys, bad paths, empty OCR, API failures
- 📋 **Strict JSON output** — downloadable, machine-parseable result
- 🖼️ **Multi-format support** — PNG, JPG, JPEG, TIFF, BMP, WEBP
- ⚡ **uv managed** — fast, reproducible installs with lockfile support

---

## 🗂️ Project Structure

```
.
├── invoice_extractor.py   # Single-file Streamlit application
├── pyproject.toml         # uv project config & dependencies
├── uv.lock                # Locked dependency versions (auto-generated)
├── requirements.txt       # Fallback pip dependencies
├── .env                   # Your API key (created from .env.example)
└── .env.example           # Template for environment variables
```

---

## ⚙️ System Requirement — Tesseract OCR

Tesseract must be installed on your system **before** running the app.

**Ubuntu / Debian:**
```bash
sudo apt update && sudo apt install tesseract-ocr -y
```

**PowerShell (Windows):**

```powershell
Invoke-WebRequest -Uri "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe" -OutFile "$env:TEMP\tesseract-setup.exe"; Start-Process "$env:TEMP\tesseract-setup.exe" -Wait
```

**macOS (Homebrew):**
```bash
brew install tesseract
```

**Windows:**
Download the installer:
[https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)

After installing on Windows, ensure Tesseract is added to your system `PATH`.

Verify installation:
```bash
tesseract --version
```

---

## 🚀 Setup with uv

### 1. Install uv

If you don't have `uv` installed:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or via pip
pip install uv
```

Verify:
```bash
uv --version
```

---

### 2. Clone the repository

```bash
git clone https://github.com/Hardik-Sankhla/invoice-extractor.git
cd invoice-extractor
```

---

### 3. Sync dependencies

This installs all dependencies from the lockfile — exact versions, no surprises:

```bash
uv sync
```

> `uv sync` reads `pyproject.toml` and `uv.lock` to create a fully reproducible virtual environment in `.venv/`.

---

### 4. Configure your API key

```bash
cp .env.example .env
```

Edit `.env` and paste your Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```

> Get a free Groq API key at: [https://console.groq.com](https://console.groq.com)

---

### 5. Run the app

```bash
uv run streamlit run invoice_extractor.py
```

The app will open at `http://localhost:8501` in your browser.

---

## 🖥️ Usage

1. Open the app at `http://localhost:8501`
2. Paste your Groq API key in the **sidebar** (or keep it in `.env`)
3. Upload an invoice image (PNG, JPG, TIFF, BMP, WEBP)
4. Click **🚀 Extract Invoice Data**
5. View the extracted fields, line items, and download the JSON result

---

## 📤 Output Schema

The tool always returns this exact structure:

```json
{
  "invoice_number": "INV-2024-00347",
  "date": "2024-11-15",
  "vendor": "Acme Supplies Ltd.",
  "total": "$1,284.00",
  "line_items": [
    {
      "name": "Wireless Keyboard",
      "quantity": "3",
      "price": "$45.00"
    },
    {
      "name": "USB-C Hub",
      "quantity": "6",
      "price": "$139.00"
    }
  ]
}
```

- Fields not found are returned as `null`
- `line_items` is always an array (`[]` if none found)
- Downloadable directly from the UI as `invoice_output.json`

---

## 🔄 Pipeline Explained

| Stage | Tool | Description |
|---|---|---|
| **1. Image Load** | `Pillow` | Opens and validates the uploaded invoice image |
| **2. Preprocessing** | `Pillow` | Converts to RGB if needed for Tesseract compatibility |
| **3. OCR** | `pytesseract` | Extracts raw text using Tesseract (`--oem 3 --psm 6`) |
| **4. LLM Extraction** | `Groq / LLaMA 3 70B` | Corrects OCR noise, parses all fields, returns JSON |
| **5. JSON Validation** | `json` stdlib | Parses and validates the LLM response |
| **6. UI Render** | `Streamlit` | Displays fields, line items table, raw OCR, and download |

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| `streamlit` | ≥ 1.35.0 | Web UI framework |
| `groq` | ≥ 0.9.0 | Groq API client for LLaMA 3 |
| `pytesseract` | ≥ 0.3.10 | Python wrapper for Tesseract OCR |
| `Pillow` | ≥ 10.0.0 | Image loading and preprocessing |
| `python-dotenv` | ≥ 1.0.0 | `.env` file loading |

---

## 🛡️ Error Handling

| Scenario | UI Behavior |
|---|---|
| `GROQ_API_KEY` missing | Red error card in result column |
| Tesseract not installed | Red error card with install link |
| OCR returns empty text | Red error card with diagnosis hint |
| Groq API failure | Red error card with API error message |
| LLM returns invalid JSON | Red error card with raw output for debugging |

---

## 🔧 uv Cheat Sheet

| Task | Command |
|---|---|
| Install dependencies | `uv sync` |
| Run the Streamlit app | `uv run streamlit run invoice_extractor.py` |
| Add a new package | `uv add package-name` |
| Remove a package | `uv remove package-name` |
| Update all packages | `uv sync --upgrade` |
| Show installed packages | `uv pip list` |
| Run any Python script | `uv run python script.py` |
| Create/recreate venv | `uv venv` |

---

## 💡 Tips for Best Results

- **Image quality matters** — 300+ DPI produces significantly better OCR accuracy
- **PNG over JPG** — PNG avoids compression artifacts that confuse Tesseract
- **Clear invoices** — avoid skewed, blurry, or low-contrast images
- **API key in sidebar** — useful when testing multiple keys without editing `.env`

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## 👤 Author

**Hardik Sankhla**
AI Engineer · Data Science · LLM Tooling

- GitHub: [@Hardik-Sankhla](https://github.com/Hardik-Sankhla)
- Twitter: [@AIDrivenHardik](https://twitter.com/AIDrivenHardik)
- YouTube: [@Hardik-Sankhla](https://youtube.com/@Hardik-Sankhla)
- PeerList: [hardiksankhla](https://peerlist.io/hardiksankhla)
- Email: datascientist.hardiksankhla@gmail.com
