# IntelliDoc 2.0 — BOL Guardian

Create clean, professional Bills of Lading (BOL) with proof (hash + timestamp), export print-ready HTML, and auto-generate PDFs.

- **Zero IT**: runs on Streamlit (Cloud or local)
- **Brandable**: swap logo/name/labels in `config.json`
- **Portable**: HTML export looks great; PDF auto-saved and downloadable

---

## Quick Start

### Option A — Streamlit Cloud (recommended)
1. Open the app link (from your invite or deployment).
2. Pick your company profile in the left sidebar (or use **default**).
3. Fill required fields → **Validate & Render**.
4. Click **Download eDoc HTML** and/or **Download PDF**.

> Streamlit Cloud storage is ephemeral. Always download the PDF you need.

### Option B — Run locally (Windows/macOS/Linux)
```bash
git clone <your-repo-url>
cd IntelliDoc_BOL
python -m venv .venv
# Windows: .\.venv\Scripts\Activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -U pip
pip install -r requirements.txt
streamlit run app.py
