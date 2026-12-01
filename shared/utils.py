debug: bool = True


def px_to_pt(px):
    return px * 0.75

def pt_to_px(pt):
    return pt / 0.75


def clamp(x: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, x))
