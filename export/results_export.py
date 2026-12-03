"""Results -> CSV text. Used by the UI download buttons."""
import io
import pandas as pd


def summary_rows(res):
    """List of (section, quantity, value, unit): the single source for both display and CSV export."""
    fit, nd, ov, ob = res["rating_fit"], res["normal_depth"], res["overflow"], res["overbank"]
    simp = res["simpson"]["value"] if res["simpson"] else "not applicable"
    return [
        ("Rating curve", "Equation", f"Q = {fit['intercept']:.6f} + {fit['slope']:.6f}*H", ""),
        ("Rating curve", "Slope b", fit["slope"], "m²/s"),
        ("Rating curve", "Intercept a", fit["intercept"], "m³/s"),
        ("Rating curve", "R²", fit["r_squared"], ""),
        ("Rating curve", "Q at allowable depth (rating curve)", res["rating_q_at_allowable"], "m³/s"),
        ("Hydrograph", "Maximum flow rate", res["peak_flow"], "m³/s"),
        ("Hydrograph", "Time of peak", res["time_of_peak"], "s"),
        ("Hydrograph", "Total flood volume (Trapezoidal)", res["total_volume"], "m³"),
        ("Hydrograph", "Total flood volume (Simpson 1/3)", simp, "m³"),
        ("Canal", "Allowable depth (depth - freeboard)", res["allowable_depth"], "m"),
        ("Canal", "Flow capacity at allowable depth", res["capacity"], "m³/s"),
        ("Canal", "Flow capacity at full depth", res["capacity_full_depth"], "m³/s"),
        ("Canal", "Normal depth at peak flow", nd["depth"], "m"),
        ("Canal", "Normal depth converged", nd["converged"], ""),
        ("Canal", "Newton-Raphson iterations", nd["iterations"], ""),
        ("Overflow", "Overflow duration", ov["duration"], "s"),
        ("Overflow", "Overflow volume (above allowable capacity)", ov["volume"], "m³"),
        ("Overflow", "Volume handled by canal", res["handled_volume"], "m³"),
        ("Overflow", "Over-bank volume (above full-depth capacity)", ob["volume"], "m³"),
        ("Assessment", "Result", res["status"], ""),
        ("Assessment", "Explanation", res["message"], ""),
    ]


def to_csv_text(rows, columns):
    return pd.DataFrame(rows, columns=columns).to_csv(index=False)


def summary_csv(res):
    return to_csv_text(summary_rows(res), ["Section", "Quantity", "Value", "Unit"])


def table_csv(list_of_dicts):
    buf = io.StringIO()
    pd.DataFrame(list_of_dicts).to_csv(buf, index=False)
    return buf.getvalue()
