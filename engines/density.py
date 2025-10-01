def suggest_class_from_density(dims_in: str, weight_lbs: float):
    """
    dims_in: 'LxWxH' in inches, e.g. '40x48x60'
    Returns a string NMFC freight class (e.g., "55") or None if not computable.
    NOTE: This is a coarse heuristic; refine with your carrier tables later.
    """
    try:
        L, W, H = [float(x) for x in dims_in.lower().replace(" ", "").split("x")]
        # convert in^3 to ft^3 (1728 in^3 = 1 ft^3)
        cuft = (L * W * H) / 1728.0
        if cuft <= 0:
            return None
        density = weight_lbs / cuft

        # Simple density → class mapping (common heuristic)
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
