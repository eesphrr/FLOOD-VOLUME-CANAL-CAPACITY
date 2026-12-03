"""Method 2 - Numerical integration of the storm hydrograph (from scratch).

Volume = ∫ Q(t) dt, with t in seconds and Q in m³/s  ->  V in m³.
"""


class IntegrationError(ValueError):
    pass


def _check_inputs(t, q):
    if len(t) != len(q):
        raise IntegrationError("Time and flow lists must have the same length.")
    if len(t) < 2:
        raise IntegrationError("At least 2 points are required for integration.")
    if any(t[i + 1] <= t[i] for i in range(len(t) - 1)):
        raise IntegrationError("Time values must be strictly increasing.")


def trapezoidal_rule(t, q):
    """Composite trapezoidal rule (works for uneven spacing).

    Each interval contributes  (Q_i + Q_{i+1}) / 2 * Δt_i.
    """
    _check_inputs(t, q)
    total, steps = 0.0, []
    for i in range(len(t) - 1):
        dt = t[i + 1] - t[i]
        area = 0.5 * (q[i] + q[i + 1]) * dt
        total += area
        steps.append({"Interval": i + 1, "t_i (s)": t[i], "t_i+1 (s)": t[i + 1], "Δt (s)": dt,
                      "Q_i (m³/s)": q[i], "Q_i+1 (m³/s)": q[i + 1],
                      "Interval volume (m³)": area, "Cumulative volume (m³)": total})
    return {"value": total, "steps": steps}


def simpson_requirements(t, rel_tol=1e-6):
    """Check requirements of Simpson's 1/3 rule.

    1. Equal spacing between all points.
    2. An even number of intervals (odd number of points, at least 3).
    Returns (ok, list_of_reasons_when_not_ok).
    """
    reasons = []
    n_intervals = len(t) - 1
    if n_intervals < 2:
        reasons.append("Simpson's 1/3 rule needs at least 2 intervals (3 points).")
    elif n_intervals % 2 != 0:
        reasons.append(f"Number of intervals is {n_intervals} (odd); Simpson's 1/3 rule needs an even number.")
    if n_intervals >= 1:
        spacings = [t[i + 1] - t[i] for i in range(n_intervals)]
        h0 = spacings[0]
        if any(abs(s - h0) > rel_tol * abs(h0) for s in spacings):
            reasons.append("Time spacing is not uniform; Simpson's 1/3 rule needs equal spacing.")
    return (len(reasons) == 0, reasons)


def simpson_one_third_rule(t, q):
    """Composite Simpson's 1/3 rule, applied panel by panel (2 intervals each):
        V = Σ h/3 (Q_k + 4 Q_k+1 + Q_k+2)
    """
    _check_inputs(t, q)
    ok, reasons = simpson_requirements(t)
    if not ok:
        raise IntegrationError(" ".join(reasons))
    h = (t[-1] - t[0]) / (len(t) - 1)
    total, steps = 0.0, []
    for k in range(0, len(t) - 2, 2):
        panel = (h / 3.0) * (q[k] + 4.0 * q[k + 1] + q[k + 2])
        total += panel
        steps.append({"Panel": k // 2 + 1, "t_start (s)": t[k], "t_end (s)": t[k + 2], "h (s)": h,
                      "Q_a": q[k], "Q_mid": q[k + 1], "Q_b": q[k + 2],
                      "Panel volume (m³)": panel, "Cumulative volume (m³)": total})
    return {"value": total, "steps": steps}
