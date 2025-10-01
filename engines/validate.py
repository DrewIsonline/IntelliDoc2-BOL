# engines/validate.py
from datetime import date
def validate_bol(bol: dict):
    issues = []
    # Required presence (lightweight check; schema can be added later)
    for k in ["shipper","consignee","carrier","freight_items","pickup","delivery"]:
        if not bol.get(k): issues.append(("BLOCKER", f"Missing {k}"))
    if bol.get("freight_items"):
        total_w = sum(max(0, i.get("weight_lbs",0)) for i in bol["freight_items"])
        if total_w <= 0: issues.append(("BLOCKER","Total weight must be > 0"))
        if any(i.get("hazmat") for i in bol["freight_items"]):
            # Require an MSDS flag/attachment in v1 as a note
            issues.append(("WARN","Hazmat flagged — ensure MSDS attached"))
    # Dates
    try:
        pu = date.fromisoformat(bol["pickup"]["date"])
        dl = date.fromisoformat(bol["delivery"]["date_req"])
        if pu > dl: issues.append(("BLOCKER","Pickup date after delivery requested date"))
    except Exception:
        issues.append(("WARN","Dates not in ISO format (YYYY-MM-DD)"))
    # Weekend warning
    if pu.weekday() >= 5: issues.append(("WARN","Weekend pickup — confirm dock hours"))
    # Third party billing
    if bol.get("third_party_bill_to") and not (bol.get("references",{}).get("po") or bol.get("references",{}).get("so")):
        issues.append(("WARN","3rd-party bill-to set without PO/SO"))
    return issues

# engines/density.py
def suggest_class_from_density(dims_in: str, weight_lbs: float) -> str | None:
    try:
        L,W,H = [float(x) for x in dims_in.lower().split("x")]
        cuft = (L*W*H)/1728.0
        density = weight_lbs / max(cuft, 0.0001)
        # crude mapping; refine later
        if density >= 15: return "50"
        if density >= 12: return "55"
        if density >= 10: return "60"
        if density >= 8:  return "65"
        if density >= 6:  return "70"
        if density >= 5:  return "85"
        if density >= 4:  return "92.5"
        if density >= 3:  return "100"
        if density >= 2:  return "125"
        if density >= 1:  return "150"
        return "250"
    except Exception:
        return None
