# IntelliDoc 2.0- BOL Guardian — streamlined, local-proof, autosave PDF

from __future__ import annotations
import os, json, base64, copy
from pathlib import Path
from datetime import datetime

import streamlit as st

st.set_page_config(page_title="IntelliDoc 2.0- BOL Guardian", layout="centered")

from jinja2 import Environment, FileSystemLoader, select_autoescape

# ---- Project paths
BASE        = Path(__file__).parent
CONFIG_PATH = BASE / "config.json"
EXPORTERS   = BASE / "exporters"
SCHEMAS     = BASE / "schemas"   # reserved
ASSETS      = BASE / "assets"

# ---- Engines / exporters
from engines.validate import validate_bol as base_validate
from engines.density import suggest_class_from_density
from engines.provenance import compute_bundle_hash, now_pt_iso
from exporters.to_pdf import bol_to_pdf   # needs reportlab

# ===========================================================
#                 CONFIG + PROFILES (single JSON)
# ===========================================================
def deep_merge(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out

def load_profiles():
    builtin_default = {
        "branding": { "name": "IntelliDoc 2.0- BOL Guardian", "logo": "logo.svg", "primary": "#FF9900", "dark": "#111111" },
        "labels": {
            "shipper": "Shipper","consignee": "Consignee","bill_to": "Bill-To","carrier": "Carrier",
            "pickup": "Pickup","delivery_req": "Delivery (req.)","accessorials":"Accessorials",
            "incoterms":"Incoterms","freight":"Freight","signatures":"Signatures",
            "instructions":"Instructions","references":"References"
        },
        "aliases": { "customer": "consignee" },
        "defaults": { "units":"imperial","time_window_pickup": None },
        "features": { "require_msds_for_hazmat": True, "signature_typed_ok": True },
        "export": { "pdf_terms_block": None, "out_dir": "out" },
        "assets_dir": "assets"
    }
    if not CONFIG_PATH.exists():
        return builtin_default, {}, ["default"]
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    default = deep_merge(builtin_default, cfg.get("default", {}))
    companies = cfg.get("companies", {})
    names = ["default"] + sorted(companies.keys())
    return default, companies, names

DEFAULT_CFG, COMPANY_CFGS, COMPANY_NAMES = load_profiles()

# Sidebar selector (or env var)
preselect = os.environ.get("IV_COMPANY", "default")
if preselect not in COMPANY_NAMES:
    preselect = "default"
COMPANY = st.sidebar.selectbox("Company profile", options=COMPANY_NAMES, index=COMPANY_NAMES.index(preselect))

# Effective config = default merged with selected company override
CFG = deep_merge(DEFAULT_CFG, COMPANY_CFGS.get(COMPANY, {}))

BRAND     = CFG.get("branding", {})
LABELS    = CFG.get("labels", {})
ALIASES   = CFG.get("aliases", {})
FEATURES  = CFG.get("features", {})
UNITS     = CFG.get("defaults", {}).get("units", "imperial")
TERMS     = CFG.get("export", {}).get("pdf_terms_block")
ASSETSDIR = CFG.get("assets_dir", "assets")
OUT_DIR   = BASE / (CFG.get("export", {}).get("out_dir", "out"))

# ===========================================================
#                 HELPERS
# ===========================================================
def logo_data_url() -> str | None:
    """Inline PNG/JPG/SVG as data URL. Detect SVG even if misnamed."""
    logo_file = BRAND.get("logo", "logo.svg")
    path = BASE / ASSETSDIR / logo_file
    if not path.exists():
        return None
    raw = path.read_bytes()
    head = raw[:64].lstrip()
    is_svg = head.startswith(b"<svg") or b"<svg" in head.lower()
    if is_svg:
        mime = "image/svg+xml"
    else:
        ext = path.suffix.lower()
        if ext == ".png": mime = "image/png"
        elif ext in (".jpg", ".jpeg"): mime = "image/jpeg"
        else: mime = "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(raw).decode("utf-8")

LOGO_DATA_URL = logo_data_url()

def apply_aliases(bol: dict, aliases: dict) -> dict:
    out = copy.deepcopy(bol)
    for alias_key, real_key in (aliases or {}).items():
        if alias_key not in out and real_key in bol:
            out[alias_key] = bol[real_key]
    return out

def run_validations(bol: dict) -> list[tuple[str,str]]:
    return base_validate(bol)

# Jinja env
ENV = Environment(loader=FileSystemLoader([str(EXPORTERS)]),
                  autoescape=select_autoescape(["html","xml"]))

# ===========================================================
#                 STREAMLIT APP
# ===========================================================
st.title("IntelliDoc 2.0- BOL Guardian")
st.caption("Think • Document • Teach — eDoc + local PDF with proof hash")

with st.form("bol_form"):
    bol = {}
    bol["bol_id"] = st.text_input("BOL ID", value=f"BOL-{datetime.now().strftime('%Y%m%d-%H%M%S')}")

    col1, col2 = st.columns(2)
    with col1:
        shipper_name = st.text_input(f"{LABELS.get('shipper','Shipper')} Name")
        shipper_addr = st.text_area(f"{LABELS.get('shipper','Shipper')} Address")
    with col2:
        consignee_name = st.text_input(f"{LABELS.get('consignee','Consignee')} Name")
        consignee_addr = st.text_area(f"{LABELS.get('consignee','Consignee')} Address")

    bol["shipper"] = {"name": shipper_name, "address": shipper_addr}
    bol["consignee"] = {"name": consignee_name, "address": consignee_addr}

    with st.expander(LABELS.get("bill_to", "Bill-To") + " (optional)"):
        bt_name = st.text_input("Bill-To Name", "")
        bt_addr = st.text_area("Bill-To Address", "")
        bt_contact = st.text_input("Bill-To Contact", "")
        bt_phone = st.text_input("Bill-To Phone", "")
        bol["third_party_bill_to"] = (
            {"name": bt_name, "address": bt_addr, "contact": bt_contact, "phone": bt_phone}
            if (bt_name or bt_addr or bt_contact or bt_phone) else None
        )

    carrier_name = st.text_input(f"{LABELS.get('carrier','Carrier')} Name")
    carrier_scac = st.text_input("SCAC (optional)")
    bol["carrier"] = {"name": carrier_name, "scac": carrier_scac}

    c3, c4 = st.columns(2)
    with c3:
        pu_date = st.date_input(LABELS.get("pickup", "Pickup"))
        pu_window = st.text_input("Pickup Window (e.g., 08:00-15:00)", value=CFG.get("defaults", {}).get("time_window_pickup") or "")
    with c4:
        dl_date = st.date_input(LABELS.get("delivery_req", "Delivery (req.)"))
        dl_window = st.text_input("Delivery Window (optional)", value="")

    bol["pickup"]   = {"date": pu_date.isoformat(), "time_window": pu_window}
    bol["delivery"] = {"date_req": dl_date.isoformat(), "time_window": dl_window}

    bol["accessorials"] = st.multiselect(
        LABELS.get("accessorials", "Accessorials"),
        ["LIFTGATE_ORIGIN","LIFTGATE_DEST","INSIDE_PICKUP","INSIDE_DELIVERY","APPOINTMENT"]
    )
    bol["incoterms"] = st.text_input(LABELS.get("incoterms", "Incoterms"), value="FOB_ORIGIN")

    st.markdown(f"### {LABELS.get('freight','Freight')}")
    items = []
    n = st.number_input("Number of lines", min_value=1, max_value=40, value=1, step=1)
    for i in range(n):
        with st.expander(f"Item {i+1}", expanded=True):
            packages = st.number_input(f"Packages {i+1}", 1, 99999, 1, step=1)
            pkg_type = st.text_input(f"Type {i+1}", "CTN")
            desc     = st.text_input(f"Description {i+1}", "")
            weight_label = "Weight (lbs)" if UNITS == "imperial" else "Weight (kg)"
            weight   = st.number_input(f"{weight_label} {i+1}", 0.0, 1_000_000.0, 0.0)
            dims_label   = "Dims (LxWxH in)" if UNITS == "imperial" else "Dims (LxWxH cm)"
            dims     = st.text_input(f"{dims_label} {i+1}", "")
            nmfc     = st.text_input(f"NMFC {i+1} (optional)", "")
            haz      = st.checkbox(f"Hazmat {i+1}", False)

            suggested_class = None
            if dims and weight > 0 and UNITS == "imperial":
                suggested_class = suggest_class_from_density(dims, weight)
                if suggested_class:
                    st.caption(f"Suggested class: {suggested_class}")

            items.append({
                "packages": packages, "pkg_type": pkg_type, "description": desc,
                "weight_lbs": weight if UNITS == "imperial" else None,
                "weight_kg":  weight if UNITS == "metric" else None,
                "dims_in": dims if UNITS == "imperial" else None,
                "dims_cm": dims if UNITS == "metric" else None,
                "hazmat": haz, "nmfc": nmfc or "", "class": suggested_class or ""
            })
    bol["freight_items"] = items

    st.markdown("### References & Instructions")
    r1, r2 = st.columns(2)
    with r1:
        po = st.text_input("PO (optional)", "")
        so = st.text_input("SO (optional)", "")
    with r2:
        ref1 = st.text_input("Ref1 (optional)", "")
        ref2 = st.text_input("Ref2 (optional)", "")
    bol["references"] = {"po": po, "so": so, "ref1": ref1, "ref2": ref2}

    bol["special_instructions"] = st.text_area(LABELS.get("instructions", "Instructions"), "")
    bol["version"] = "1.0.0"

    submitted = st.form_submit_button("Validate & Render")

# ===========================================================
#                 SUBMIT HANDLER
# ===========================================================
if submitted:
    issues = run_validations(bol)
    blockers = [m for lvl, m in issues if lvl == "BLOCKER"]
    warns    = [m for lvl, m in issues if lvl == "WARN"]

    bol_hash, bundle_hash = compute_bundle_hash(bol)

    st.subheader("Status")
    if blockers: st.error("BLOCKERS:\n- " + "\n- ".join(blockers))
    if warns:    st.warning("WARNINGS:\n- " + "\n- ".join(warns))
    if not blockers: st.success("Good to go. Export below.")

    # Load template
    try:
        tpl = ENV.get_template("edoc_template.html")
    except Exception as e:
        st.error(f"Template not found in exporters/. Details: {e}")
        st.stop()

    bol_for_tpl = apply_aliases(bol, ALIASES)

    # Inline CSS if present
    css_inline = None
    css_path = EXPORTERS / "edoc.css"
    if css_path.exists():
        css_inline = css_path.read_text(encoding="utf-8")

    # No online verification for now
    verify_url = ""   # will display an 'offline' message in footer
    qr_data = None    # hide QR entirely

    # Render HTML eDoc
    html = tpl.render(
        bol=bol_for_tpl,
        labels=LABELS,
        company_name=BRAND.get("name","IntelliDoc 2.0"),
        app_name="IntelliDoc 2.0",
        logo_src=LOGO_DATA_URL,
        created_at=now_pt_iso(),
        verify_url=verify_url,
        bol_hash=bol_hash,
        bundle_hash=bundle_hash,
        features=FEATURES,
        units=UNITS,
        css_inline=css_inline,
        qr_data=qr_data
    )

    # HTML download
    st.markdown("**eDoc (HTML)** — portable, print-friendly.")
    st.download_button("Download eDoc HTML", data=html, file_name=f"{bol['bol_id']}.html", mime="text/html")

    # Auto-save PDF to disk (no button)
    try:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        pdf_filename = f"{COMPANY}-{bol['bol_id']}.pdf".replace(" ", "_")
        pdf_path = OUT_DIR / pdf_filename
        bol_to_pdf(str(pdf_path), bol, (bol_hash, bundle_hash), verify_url="", terms_block=TERMS)
        st.success(f"Saved PDF to: {pdf_path.resolve()}")
    except Exception as e:
        st.warning(f"Could not save PDF copy: {e}")

    st.caption(f"Proof: hash={bol_hash[:10]} • bundle={bundle_hash[:10]} • ts={now_pt_iso()} • build {bol.get('version','1.0.0')}")

