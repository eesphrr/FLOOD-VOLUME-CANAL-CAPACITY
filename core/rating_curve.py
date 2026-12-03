"""Method 1 - Rating curve by linear least-squares regression (from scratch).

Model:  Q = a + b*H      (H = water level, Q = discharge)

    b = Sxy / Sxx = Σ(H - H̄)(Q - Q̄) / Σ(H - H̄)²
    a = Q̄ - b * H̄
    R² = 1 - SS_res / SS_tot
"""
import math


class RatingCurveError(ValueError):
    pass


def fit_linear_rating_curve(levels, discharges):
    """Return dict with slope, intercept, r_squared, n, and a step table (list of dicts)."""
    n = len(levels)
    if n != len(discharges):
        raise RatingCurveError("Water level and discharge lists must have the same length.")
    if n < 2:
        raise RatingCurveError("At least 2 data points are required for regression.")

    mean_h = sum(levels) / n
    mean_q = sum(discharges) / n

    s_xx = sum((h - mean_h) ** 2 for h in levels)
    s_xy = sum((h - mean_h) * (q - mean_q) for h, q in zip(levels, discharges))
    if s_xx <= 1e-15:
        raise RatingCurveError(
            "All water level values are (nearly) identical, so the slope of the "
            "rating curve is undefined. Provide at least two distinct water levels.")

    slope = s_xy / s_xx
    intercept = mean_q - slope * mean_h

    ss_tot = sum((q - mean_q) ** 2 for q in discharges)
    steps, ss_res = [], 0.0
    for h, q in zip(levels, discharges):
        q_fit = intercept + slope * h
        resid = q - q_fit
        ss_res += resid ** 2
        steps.append({"H (m)": h, "Q observed (m³/s)": q, "Q fitted (m³/s)": q_fit,
                      "Residual (m³/s)": resid, "Residual²": resid ** 2})

    # If every Q is identical, SS_tot = 0 and R² is undefined.
    r_squared = math.nan if ss_tot <= 1e-15 else 1.0 - ss_res / ss_tot

    return {"slope": slope, "intercept": intercept, "r_squared": r_squared, "n": n,
            "mean_h": mean_h, "mean_q": mean_q, "s_xx": s_xx, "s_xy": s_xy,
            "ss_res": ss_res, "ss_tot": ss_tot, "steps": steps,
            "h_min": min(levels), "h_max": max(levels)}


def predict_discharge(fit, level):
    """Estimate Q from water level using the fitted equation."""
    return fit["intercept"] + fit["slope"] * level


def equation_text(fit):
    sign = "+" if fit["slope"] >= 0 else "-"
    return f"Q = {fit['intercept']:.4f} {sign} {abs(fit['slope']):.4f}·H"
