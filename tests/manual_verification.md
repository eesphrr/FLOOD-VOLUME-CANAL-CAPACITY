# Manual Verification (Test Case 2 - rectangular canal, hand calculation)

Inputs: b = 2 m, z = 0, S = 0.01, n = 0.02, canal depth 1.2 m, freeboard 0.2 m.
Rating curve: H = 0.5, 1.0, 1.5, 2.0 m; Q = 3, 6, 9, 12 m³/s.
Hydrograph: t = 0, 10, 20, 30, 40 min; Q = 0, 4, 8, 4, 0 m³/s.

**1. Rating curve.** H̄ = 1.25, Q̄ = 7.5; Sxx = 1.25; Sxy = 7.5 → b = 6, a = 7.5 − 6(1.25) = 0 → **Q = 6H**, R² = 1.

**2. Volume** (Δt = 600 s).
Trapezoidal: 600·(0/2 + 4 + 8 + 4 + 0/2) = **9 600 m³**.
Simpson 1/3 (4 intervals, uniform): (600/3)·[0 + 4(4) + 2(8) + 4(4) + 0] = 200·48 = **9 600 m³**.
Peak flow = **8 m³/s** at t = 20 min.

**3. Capacity.** y_allow = 1.2 − 0.2 = 1.0 m; A = 2, P = 4, R = 0.5.
Q_cap = (1/0.02)(2)(0.5)^(2/3)(0.01)^(1/2) = 50·2·0.62996·0.1 = **6.2996 m³/s**.

**4. Normal depth at Q = 8 m³/s.** Solve Q(y) = (1/0.02)·[2y]·[2y/(2+2y)]^(2/3)·0.1 = 8 by Newton-Raphson.
The app converges to y ≈ 1.1987 m, above the 1.0 m allowable depth, so the canal is not adequate.
The Newton-Raphson result is compared with scipy's `brentq` root finder in `test_newton_matches_brentq`.

**5. Overflow.** The rising limb (4 → 8 m³/s) crosses 6.2996 at fraction f = (6.2996 − 4)/4 = 0.5749 of the interval.
Time above capacity per limb = (1 − 0.5749)(600) = 255.06 s, so duration = 2 × 255.06 = **510.12 s (8.50 min)**.
Volume per limb = ½(8 − 6.2996)(255.06) = 216.85 m³, so total = **433.70 m³**.
Handled = 9 600 − 433.70 = **9 166.30 m³** (no double counting).

These values are asserted in `tests/test_data_and_analysis.py::test_case2_matches_hand_calculation`
and in the headless app test `tests/test_app.py::test_case2_end_to_end_all_pages`.
