debug: bool = False


def px_to_pt(px: float) -> float:
    return px * 0.75

def pt_to_px(pt: float) -> float:
    return pt / 0.75


def clamp(x: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, x))
