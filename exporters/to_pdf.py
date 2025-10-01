# exporters/to_pdf.py
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

def bol_to_pdf(path: str, bol: dict, hashes: tuple[str,str], verify_url: str, terms_block: str | None = None):
    bol_hash, bundle_hash = hashes
    c = canvas.Canvas(path, pagesize=LETTER)
    w, h = LETTER
    y = h - 0.75*inch

    def line(txt, dy=14, x=0.75*inch):
        nonlocal y
        c.drawString(x, y, txt)
        y -= dy

    # Header
    c.setFont("Helvetica-Bold", 12)
    line(f"Bill of Lading — {bol.get('bol_id','')}", 18)

    # Parties
    c.setFont("Helvetica", 10)
    line(f"Shipper:   {bol['shipper'].get('name','')} — {bol['shipper'].get('address','')}")
    line(f"Consignee: {bol['consignee'].get('name','')} — {bol['consignee'].get('address','')}")
    line(f"Carrier:   {bol['carrier'].get('name','')}  SCAC: {bol['carrier'].get('scac','—')}")
    line(f"Pickup:    {bol['pickup'].get('date','')} {bol['pickup'].get('time_window','')}")
    line(f"Delivery:  {bol['delivery'].get('date_req','')} {bol['delivery'].get('time_window','')}", 18)

    # Freight table (simple)
    c.setFont("Helvetica-Bold", 10); line("Freight:", 14)
    c.setFont("Helvetica", 9)
    for i in bol.get("freight_items", []):
        haz = "YES" if i.get("hazmat") else "NO"
        klass = i.get("class","—") or "—"
        nmfc = i.get("nmfc","—") or "—"
        dims = i.get("dims_in") or i.get("dims_cm") or "—"
        wt = i.get("weight_lbs") or i.get("weight_kg") or "—"
        wt_unit = "lbs" if i.get("weight_lbs") else ("kg" if i.get("weight_kg") else "")
        line(f"- {i.get('packages',0)} {i.get('pkg_type','')} | Class {klass} | NMFC {nmfc} | "
             f"{i.get('description','')} | {wt} {wt_unit} | Dims {dims} | Hazmat {haz}")

    # Refs & signatures
    y -= 8
    refs = bol.get("references", {})
    line(f"Accessorials: {', '.join(bol.get('accessorials',[])) or 'None'}")
    line(f"Incoterms:    {bol.get('incoterms','—')}")
    line(f"References:   PO {refs.get('po','—')} · SO {refs.get('so','—')} · Ref1 {refs.get('ref1','—')} · Ref2 {refs.get('ref2','—')}")
    y -= 12
    line("Signatures:  Shipper __________   Carrier __________   Consignee __________", 20)

    # Optional terms footer
    if terms_block:
        c.setFont("Helvetica-Oblique", 8)
        for raw in terms_block.splitlines()[:6]:
            line(raw, dy=12)

    # Proof footer
    c.setFont("Helvetica-Oblique", 8)
    line(f"Verify: {verify_url}")
    line(f"Hash: {bol_hash[:10]} · Bundle: {bundle_hash[:10]} · Build {bol.get('version','1.0.0')}")
    c.showPage()
    c.save()
