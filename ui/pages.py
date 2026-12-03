"""Streamlit pages. Display and interaction only: all maths lives in core/."""
from pathlib import Path

import pandas as pd
import streamlit as st

from core.flood_analysis import run_analysis
from core.rating_curve import equation_text
from data.loaders import DataError, read_csv, parse_canal_params, parse_rating_curve, parse_hydrograph
from data.validation import (Report, validate_canal_params, validate_rating_curve, validate_hydrograph)
from export.results_export import summary_csv, summary_rows, table_csv
from ui.charts import hydrograph_chart, rating_curve_chart
from ui.components import fmt_duration, show_messages, status_banner

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"
SAMPLES = {"Case 1 - Realistic trapezoidal canal": "case1_realistic",
           "Case 2 - Simple rectangular canal (hand-checkable)": "case2_simple",
           "Case 3 - Invalid rating curve (equal water levels)": "case3_invalid_rating"}
PARAM_FIELDS = [  # key, label, default, step, format, min
    ("bottom_width_m", "Bottom width b (m)", 2.0, 0.1, "%.3f", 0.0),
    ("side_slope_z", "Side slope z (H:V, 0 = rectangular)", 0.0, 0.1, "%.3f", 0.0),
    ("channel_slope", "Canal slope S (m/m)", 0.001, 0.0001, "%.5f", 0.0),
    ("manning_n", "Manning's n", 0.015, 0.001, "%.4f", 0.0),
    ("canal_depth_m", "Canal depth (m)", 1.5, 0.1, "%.3f", 0.0),
    ("freeboard_m", "Freeboard (m)", 0.3, 0.05, "%.3f", 0.0),
]


# ---------------------------------------------------------------- input page
def _load_files(source, uploads):
    """Return (params_or_None, rating_or_None, hydro_or_None, source_key, load_errors)."""
    errors, params, rating, hydro = [], None, None, None
    if source == "sample":
        key = SAMPLES[uploads["sample"]]
        folder = SAMPLE_DIR / key
        files = {"params": folder / "canal_parameters.csv", "rating": folder / "rating_curve.csv",
                 "hydro": folder / "hydrograph.csv"}
    else:
        key = "upload"
        files = {k: uploads.get(k) for k in ("params", "rating", "hydro")}

    def attempt(name, label, parser):
        if files[name] is None:
            return None
        try:
            return parser(read_csv(files[name], label))
        except DataError as exc:
            errors.extend(exc.messages)
            return None

    params = attempt("params", "Canal parameter file", parse_canal_params)
    rating = attempt("rating", "Rating curve file", parse_rating_curve)
    hydro = attempt("hydro", "Hydrograph file", parse_hydrograph)
    if params:
        key += "_" + "_".join(f"{v:g}" for v in params.values())
    return params, rating, hydro, key, errors


def input_page():
    st.header("1 · Input Data")
    st.write("Choose a sample case or upload your own CSV files, review the canal parameters, then run the analysis.")

    mode = st.radio("Data source", ["Sample case", "Upload CSV files"], horizontal=True)
    uploads = {}
    if mode == "Sample case":
        uploads["sample"] = st.selectbox("Sample case", list(SAMPLES))
        source = "sample"
    else:
        source = "upload"
        c1, c2, c3 = st.columns(3)
        uploads["params"] = c1.file_uploader("Canal parameters (optional - or enter below)", type="csv")
        uploads["rating"] = c2.file_uploader("Rating curve", type="csv")
        uploads["hydro"] = c3.file_uploader("Storm hydrograph", type="csv")
        with st.expander("CSV format and templates"):
            st.markdown("- **Canal parameters:** columns `parameter,value` with rows `bottom_width_m, side_slope_z, "
                        "channel_slope, manning_n, canal_depth_m, freeboard_m`\n"
                        "- **Rating curve:** `water_level_m,discharge_m3s`\n"
                        "- **Hydrograph:** one time column (`time_s`, `time_min` or `time_hr`) and `discharge_m3s`")
            template = SAMPLE_DIR / "case2_simple"
            d1, d2, d3 = st.columns(3)
            for col, fname in zip((d1, d2, d3), ("canal_parameters.csv", "rating_curve.csv", "hydrograph.csv")):
                col.download_button(f"Template: {fname}", (template / fname).read_bytes(), fname, "text/csv")

    params, rating, hydro, key, load_errors = _load_files(source, uploads)
    show_messages(errors=load_errors)

    st.subheader("Canal parameters")
    st.caption("Values loaded from the file are shown here and can be adjusted before running.")
    cols = st.columns(3)
    edited = {}
    for i, (name, label, default, step, fmt, minimum) in enumerate(PARAM_FIELDS):
        start = float(params[name]) if params else default
        edited[name] = cols[i % 3].number_input(label, value=start, step=step, format=fmt, key=f"{key}:{name}")

    st.subheader("Data preview")
    tab_r, tab_h = st.tabs(["Rating curve", "Storm hydrograph"])
    with tab_r:
        if rating:
            st.dataframe(pd.DataFrame({"water_level_m": rating[0], "discharge_m3s": rating[1]}), hide_index=True, height=220)
        else:
            st.info("No rating curve loaded yet.")
    with tab_h:
        if hydro:
            st.dataframe(pd.DataFrame({hydro[2]: [v / {"time_s": 1, "time_min": 60, "time_hr": 3600}[hydro[2]] for v in hydro[0]],
                                       "discharge_m3s": hydro[1]}), hide_index=True, height=220)
        else:
            st.info("No hydrograph loaded yet.")

    st.divider()
    if st.button("▶ Run analysis", type="primary", use_container_width=True):
        _run(edited, rating, hydro, load_errors)


def _run(params, rating, hydro, load_errors):
    st.session_state.pop("result", None)
    if load_errors or rating is None or hydro is None:
        st.error("Cannot run: please provide valid rating curve and hydrograph files "
                 "(see the messages above).", icon="🚫")
        return
    t, q, _ = hydro
    report = Report()
    report.extend(validate_canal_params(params))
    report.extend(validate_rating_curve(*rating))
    report.extend(validate_hydrograph(t, q))
    show_messages(report.errors, report.warnings)
    if not report.ok:
        st.error("The analysis was not run because of the errors above. Please correct the input data.")
        return
    try:
        result = run_analysis(params, rating[0], rating[1], t, q)
    except Exception as exc:  # last-resort guard: never crash the app
        st.error(f"Unexpected calculation error: {exc}", icon="🚫")
        return
    result["input_warnings"] = report.warnings
    result["rating_data"] = rating
    st.session_state["result"] = result
    st.success("Analysis complete. Open **2 · Results** in the sidebar.", icon="✅")


# -------------------------------------------------------------- results page
def results_page():
    st.header("2 · Results")
    res = st.session_state.get("result")
    if not res:
        st.info("No results yet. Load data and run the analysis on the **Input Data** page.")
        return

    status_banner(res)
    show_messages(warnings=res["input_warnings"] + res["notes"])

    fit, nd, ov = res["rating_fit"], res["normal_depth"], res["overflow"]
    st.subheader("Rating curve")
    a, b = st.columns([2, 1])
    a.metric("Rating curve equation", equation_text(fit))
    b.metric("R²", f"{fit['r_squared']:.4f}" if fit["r_squared"] == fit["r_squared"] else "undefined")

    st.subheader("Flood volume")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total flood volume (Trapezoidal)", f"{res['total_volume']:,.1f} m³")
    c2.metric("Total flood volume (Simpson 1/3)", f"{res['simpson']['value']:,.1f} m³" if res["simpson"] else "n/a")
    c3.metric("Maximum flow rate", f"{res['peak_flow']:.3f} m³/s")

    st.subheader("Canal capacity")
    c1, c2, c3 = st.columns(3)
    c1.metric("Normal depth at peak flow", f"{nd['depth']:.3f} m" + ("" if nd["converged"] else " (not converged)"))
    c2.metric("Allowable depth (depth − freeboard)", f"{res['allowable_depth']:.3f} m")
    c3.metric("Canal flow capacity", f"{res['capacity']:.3f} m³/s")

    st.subheader("Overflow")
    c1, c2, c3 = st.columns(3)
    c1.metric("Estimated overflow duration", fmt_duration(ov["duration"]))
    c2.metric("Estimated overflow volume", f"{ov['volume']:,.1f} m³")
    c3.metric("Volume handled by canal", f"{res['handled_volume']:,.1f} m³")
    if ov["events"]:
        st.dataframe(pd.DataFrame([{"Start (min)": e["start"] / 60, "End (min)": e["end"] / 60,
                                    "Duration (min)": e["duration"] / 60, "Overflow volume (m³)": e["volume"]}
                                   for e in ov["events"]]).round(3), hide_index=True)

    st.subheader("Charts")
    t1, t2 = st.tabs(["Storm hydrograph", "Rating curve"])
    with t1:
        st.plotly_chart(hydrograph_chart(res["t_seconds"], res["hydrograph_q"], res["capacity"],
                                         res["capacity_full_depth"]), use_container_width=True)
    with t2:
        lv, qv = res["rating_data"]
        st.plotly_chart(rating_curve_chart(lv, qv, fit, res["allowable_depth"], res["capacity"],
                                           res["rating_q_at_allowable"]), use_container_width=True)

    with st.expander("Consistency checks"):
        ck = res["checks"]
        st.write(f"- Total − handled − overflow = {ck['volume_balance_error_m3']:.2e} m³ (should be ≈ 0): "
                 f"{'✅' if ck['volume_balance_error_m3'] < 1e-6 else '❌'}")
        st.write(f"- Overflow volume ≤ total volume: {'✅' if ck['overflow_not_above_total'] else '❌'}")
        st.write(f"- Over-bank volume ≤ overflow volume: {'✅' if ck['overbank_not_above_overflow'] else '❌'}")
        st.write(f"- Normal depth vs allowable depth agrees with peak flow vs capacity: "
                 f"{'✅' if ck['depth_consistent_with_capacity'] else '❌'}")

    st.subheader("Export")
    st.download_button("⬇ Download results summary (CSV)", summary_csv(res), "flood_canal_results.csv", "text/csv")


# --------------------------------------------------------- step-by-step page
def steps_page():
    st.header("3 · Step-by-Step Calculations")
    res = st.session_state.get("result")
    if not res:
        st.info("No results yet. Run the analysis first.")
        return
    fit, nd, ov = res["rating_fit"], res["normal_depth"], res["overflow"]
    tab1, tab2, tab3, tab4 = st.tabs(["Rating curve", "Numerical integration", "Newton-Raphson", "Overflow"])

    with tab1:
        st.markdown(f"""**Least-squares linear regression** for Q = a + b·H  
H̄ = {fit['mean_h']:.4f} m, Q̄ = {fit['mean_q']:.4f} m³/s  
Sxx = Σ(H−H̄)² = {fit['s_xx']:.6f}, Sxy = Σ(H−H̄)(Q−Q̄) = {fit['s_xy']:.6f}  
b = Sxy / Sxx = **{fit['slope']:.6f}**, a = Q̄ − b·H̄ = **{fit['intercept']:.6f}**  
SS_res = {fit['ss_res']:.6f}, SS_tot = {fit['ss_tot']:.6f}, R² = 1 − SS_res/SS_tot = **{fit['r_squared']:.6f}**""")
        _table(fit["steps"], "rating_curve_steps.csv")

    with tab2:
        st.markdown("**Trapezoidal rule:** V = Σ ½(Qᵢ + Qᵢ₊₁)·Δt  (time converted to seconds)")
        _table(res["trapezoid"]["steps"], "trapezoidal_steps.csv")
        st.markdown("**Simpson's 1/3 rule:** V = Σ (h/3)(Qₐ + 4·Q_mid + Q_b)")
        if res["simpson"]:
            st.success("Requirements satisfied: uniform time spacing and an even number of intervals.")
            _table(res["simpson"]["steps"], "simpson_steps.csv")
        else:
            st.warning("Simpson's 1/3 rule was not used: " + " ".join(res["simpson_reasons"]))

    with tab3:
        p = res["params"]
        st.markdown(f"""**Manning:** Q = (1/n)·A·R^(2/3)·S^(1/2), with A = y(b + zy), P = b + 2y√(1+z²), R = A/P  
Solve f(y) = Q_manning(y) − Q_peak = 0 with Q_peak = {res['peak_flow']:.4f} m³/s.  
Update: yₖ₊₁ = yₖ − f(yₖ)/f′(yₖ),  f′ = dQ/dy = Q·[(5/3)·T/A − (2/3)·(2√(1+z²))/P]  
Canal: b = {p['bottom_width_m']} m, z = {p['side_slope_z']}, S = {p['channel_slope']}, n = {p['manning_n']}""")
        (st.success if nd["converged"] else st.error)(nd["message"])
        _table(nd["steps"], "newton_raphson_steps.csv", digits=8)

    with tab4:
        st.markdown(f"Capacity Q_cap = Manning discharge at y = {res['allowable_depth']:.3f} m = "
                    f"**{res['capacity']:.4f} m³/s**. For each interval, only the part of the hydrograph above "
                    "Q_cap is integrated; crossings are located by linear interpolation.")
        _table(ov["steps"], "overflow_steps.csv")
        st.caption(f"Total = {res['total_volume']:,.3f} m³ = handled {res['handled_volume']:,.3f} m³ + "
                   f"overflow {ov['volume']:,.3f} m³ (no double counting).")

    st.subheader("Summary table")
    st.dataframe(pd.DataFrame(summary_rows(res), columns=["Section", "Quantity", "Value", "Unit"]).astype(str), hide_index=True)


def _table(rows, filename, digits=4):
    if not rows:
        st.info("No iterations were needed.")
        return
    st.dataframe(pd.DataFrame(rows).round(digits), hide_index=True)
    st.download_button(f"⬇ {filename}", table_csv(rows), filename, "text/csv", key=filename)


# ---------------------------------------------------------------- about page
def about_page():
    st.header("About & Assumptions")
    st.markdown("""
**Flood Volume and Canal Capacity Checker** evaluates whether an existing drainage canal can carry a design storm
and estimates the overflow when it cannot.

**Numerical methods (all implemented from scratch in `core/`)**
1. *Rating curve* - linear least-squares regression, Q = a + b·H, with R².
2. *Flood volume* - Trapezoidal rule, and Simpson's 1/3 rule when the time series has uniform spacing and an even number of intervals.
3. *Normal depth* - Newton-Raphson on Manning's equation for a trapezoidal / rectangular canal.

**Assumptions**
- SI units; side slope *z* is horizontal : vertical (z = 0 → rectangular).
- Normal depth is computed for the **peak hydrograph flow**.
- **Canal capacity** is Manning's discharge at the allowable depth (canal depth − freeboard). Flow above it counts as overflow.
- The rating curve is an independent field-data cross-check of the Manning capacity; it does not replace it.
- The hydrograph is treated as piecewise linear; there is **no storage or routing** in the canal (conservative).
- Overflow volume = ∫ max(Q − Q_cap, 0) dt, with exact crossing times by linear interpolation.
- Hydrograph time unit comes from the column header (`time_s`, `time_min`, `time_hr`).
""")
