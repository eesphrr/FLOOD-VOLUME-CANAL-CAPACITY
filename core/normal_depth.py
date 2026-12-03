"""Method 3 - Normal depth by the Newton-Raphson method (from scratch).

Solve   f(y) = Q_manning(y) - Q_target = 0
Update  y_{k+1} = y_k - f(y_k) / f'(y_k)       with f'(y) = dQ/dy (analytic).
"""
import math
from .canal_geometry import manning_discharge, manning_discharge_derivative


class NormalDepthError(ValueError):
    pass


def newton_raphson_normal_depth(q_target, bottom_width, side_slope, slope, manning_n,
                                tol=1e-8, max_iter=50, y0=None):
    """Return dict: depth, converged, iterations, message, steps (table rows).

    Stopping conditions: |Δy| < tol and |f(y)| small, or max_iter reached
    (reported as non-convergence). Invalid inputs raise NormalDepthError.
    """
    for name, value in (("Target discharge", q_target), ("Bottom width", bottom_width),
                        ("Side slope", side_slope), ("Canal slope", slope), ("Manning n", manning_n)):
        if not isinstance(value, (int, float)) or math.isnan(value) or math.isinf(value):
            raise NormalDepthError(f"{name} must be a finite number.")
    if q_target < 0:
        raise NormalDepthError("Target discharge cannot be negative.")
    if bottom_width <= 0:
        raise NormalDepthError("Bottom width must be greater than zero.")
    if side_slope < 0:
        raise NormalDepthError("Side slope cannot be negative.")
    if slope <= 0:
        raise NormalDepthError("Canal slope must be greater than zero.")
    if manning_n <= 0:
        raise NormalDepthError("Manning's n must be greater than zero.")

    if q_target == 0:
        return {"depth": 0.0, "converged": True, "iterations": 0, "steps": [],
                "message": "Zero flow: normal depth is 0 (no iteration needed)."}

    # Initial guess: wide-rectangular approximation  y = (Q n / (b sqrt(S)))^(3/5)
    y = y0 if (y0 and y0 > 0) else (q_target * manning_n / (bottom_width * math.sqrt(slope))) ** 0.6
    steps = []
    f_tol = 1e-9 * max(1.0, q_target)

    for k in range(1, max_iter + 1):
        f = manning_discharge(bottom_width, side_slope, slope, manning_n, y) - q_target
        df = manning_discharge_derivative(bottom_width, side_slope, slope, manning_n, y)
        if df <= 0 or math.isnan(df):
            return {"depth": y, "converged": False, "iterations": k - 1, "steps": steps,
                    "message": "Derivative dQ/dy is not positive; Newton-Raphson cannot continue."}
        y_new = y - f / df
        halvings = 0
        while y_new <= 0 and halvings < 30:   # safeguard: keep depth positive
            y_new = y / 2.0
            halvings += 1
        error = abs(y_new - y)
        steps.append({"Iteration": k, "y_k (m)": y, "f(y_k) (m³/s)": f, "f'(y_k) (m²/s)": df,
                      "y_k+1 (m)": y_new, "|Δy| (m)": error})
        y = y_new
        if not math.isfinite(y):
            return {"depth": y, "converged": False, "iterations": k, "steps": steps,
                    "message": "Iteration diverged (non-finite value)."}
        if error < tol:
            f_final = manning_discharge(bottom_width, side_slope, slope, manning_n, y) - q_target
            if abs(f_final) < f_tol:
                return {"depth": y, "converged": True, "iterations": k, "steps": steps,
                        "message": f"Converged in {k} iterations (|Δy| < {tol:g} m)."}
    return {"depth": y, "converged": False, "iterations": max_iter, "steps": steps,
            "message": f"Did not converge within {max_iter} iterations."}
