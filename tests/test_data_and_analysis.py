"""Tests: CSV loading/validation (invalid + incomplete files) and the analysis workflow."""
import io
import math
from pathlib import Path
import pytest

from data.loaders import read_csv, parse_canal_params, parse_rating_curve, parse_hydrograph, DataError
from data.validation import validate_canal_params, validate_rating_curve, validate_hydrograph
from core.flood_analysis import run_analysis, overflow_analysis
from export.results_export import summary_csv

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"
GOOD = {"bottom_width_m": 2.0, "side_slope_z": 0.0, "channel_slope": 0.01, "manning_n": 0.02,
        "canal_depth_m": 1.2, "freeboard_m": 0.2}


def csv(text):
    return read_csv(io.StringIO(text))


# ---------- loaders: bad files ----------
def test_empty_file():
    with pytest.raises(DataError):
        read_csv(io.StringIO(""))

def test_header_only():
    with pytest.raises(DataError):
        csv("water_level_m,discharge_m3s\n")

def test_missing_column():
    with pytest.raises(DataError, match="columns"):
        parse_rating_curve(csv("water_level_m,flow\n1,2\n"))

def test_non_numeric_value_reports_row():
    with pytest.raises(DataError, match="row"):
        parse_rating_curve(csv("water_level_m,discharge_m3s\n1,2\nabc,3\n2,4\n"))

def test_blank_cell_rejected():
    with pytest.raises(DataError):
        parse_rating_curve(csv("water_level_m,discharge_m3s\n1,2\n2,\n3,4\n"))

def test_two_time_columns_rejected():
    with pytest.raises(DataError):
        parse_hydrograph(csv("time_s,time_min,discharge_m3s\n0,0,1\n1,1,2\n"))

def test_canal_file_missing_parameter():
    with pytest.raises(DataError, match="manning_n"):
        parse_canal_params(csv("parameter,value\nbottom_width_m,2\nside_slope_z,0\nchannel_slope,0.01\n"
                               "canal_depth_m,1\nfreeboard_m,0.2\n"))

def test_time_unit_conversion():
    t, q, col = parse_hydrograph(csv("time_min,discharge_m3s\n0,0\n10,5\n"))
    assert t == [0.0, 600.0] and col == "time_min"
    t, _, _ = parse_hydrograph(csv("time_hr,discharge_m3s\n0,0\n1,5\n"))
    assert t == [0.0, 3600.0]


# ---------- validation ----------
def test_canal_validation_errors():
    assert validate_canal_params(dict(GOOD, bottom_width_m=0)).errors
    assert validate_canal_params(dict(GOOD, side_slope_z=-1)).errors
    assert validate_canal_params(dict(GOOD, channel_slope=0)).errors
    assert validate_canal_params(dict(GOOD, manning_n=-0.01)).errors
    assert validate_canal_params(dict(GOOD, canal_depth_m=0)).errors
    assert validate_canal_params(dict(GOOD, freeboard_m=1.2)).errors          # freeboard >= depth
    assert validate_canal_params(dict(GOOD, freeboard_m=-0.1)).errors
    assert validate_canal_params(dict(GOOD, manning_n=float("nan"))).errors
    assert validate_canal_params(GOOD).ok

def test_canal_validation_warnings():
    assert validate_canal_params(dict(GOOD, manning_n=0.5)).warnings

def test_rating_validation():
    assert validate_rating_curve([1, 2], [1, 2]).errors                          # too few points
    assert validate_rating_curve([1, 1, 1], [1, 2, 3]).errors                    # Test Case 3
    assert validate_rating_curve([-1, 0, 1], [1, 2, 3]).errors
    assert validate_rating_curve([1, 2, 3], [1, -2, 3]).errors
    assert validate_rating_curve([1, 2, 3, 4, 5], [1, 3, 2, 4, 5]).warnings      # non-monotonic

def test_hydrograph_validation():
    assert validate_hydrograph([0], [1]).errors
    assert validate_hydrograph([0, 5, 5], [1, 2, 3]).errors                      # duplicate time
    assert validate_hydrograph([0, 5, 3], [1, 2, 3]).errors                      # reversed
    assert validate_hydrograph([0, 5, 10], [1, -2, 3]).errors
    assert validate_hydrograph([0, 5, 10], [0, 0, 0]).warnings                   # zero flow
    assert validate_hydrograph([0, 5, 10], [0, 5, 5]).warnings                   # truncated record
    assert validate_hydrograph([0, 5, 10], [0, 5, 0]).ok


# ---------- overflow maths ----------
def test_overflow_hand_calculation_triangle():
    # Triangle 0 -> 10 -> 0 m³/s over 0..200 s, capacity 4: exceedance triangle height 6, base 120 s
    t, q = [0, 100, 200], [0, 10, 0]
    ov = overflow_analysis(t, q, 4.0)
    assert ov["duration"] == pytest.approx(120.0)
    assert ov["volume"] == pytest.approx(0.5 * 120 * 6)           # 360 m³
    assert len(ov["events"]) == 1

def test_overflow_none_when_below_capacity():
    ov = overflow_analysis([0, 1, 2], [1, 2, 1], 5.0)
    assert ov["volume"] == 0 and ov["duration"] == 0 and ov["events"] == []

def test_overflow_all_above_capacity():
    ov = overflow_analysis([0, 10], [8, 8], 5.0)
    assert ov["volume"] == pytest.approx(30.0) and ov["duration"] == pytest.approx(10.0)

def test_overflow_events_merge_and_split():
    # Two separate peaks above capacity -> 2 events; one continuous -> 1 event
    ov = overflow_analysis([0, 1, 2, 3, 4], [0, 10, 0, 10, 0], 5.0)
    assert len(ov["events"]) == 2
    ov = overflow_analysis([0, 1, 2, 3, 4], [0, 10, 10, 10, 0], 5.0)
    assert len(ov["events"]) == 1

def test_overflow_exact_vs_naive_clipping():
    # Naive sample clipping would give 0.5*(5+0)*... differently; exact treats the crossing
    ov = overflow_analysis([0, 10], [0, 10], 5.0)
    assert ov["volume"] == pytest.approx(0.5 * 5 * 5)             # triangle height 5, base 5 s


# ---------- full workflow ----------
RATING_H, RATING_Q = [0.5, 1.0, 1.5, 2.0], [3.0, 6.0, 9.0, 12.0]
T2, Q2 = [0, 600, 1200, 1800, 2400], [0, 4, 8, 4, 0]

def test_case2_matches_hand_calculation():
    r = run_analysis(GOOD, RATING_H, RATING_Q, T2, Q2)
    cap = 50 * 2 * 0.5 ** (2 / 3) * 0.1                            # Manning at y = 1.0 m
    f = (cap - 4) / 4                                              # crossing fraction on the rising limb
    assert r["capacity"] == pytest.approx(cap)
    assert r["total_volume"] == pytest.approx(9600) and r["simpson"]["value"] == pytest.approx(9600)
    assert r["peak_flow"] == 8 and r["time_of_peak"] == 1200
    assert r["rating_fit"]["slope"] == pytest.approx(6.0) and r["rating_fit"]["r_squared"] == pytest.approx(1.0)
    assert r["overflow"]["duration"] == pytest.approx(2 * (1 - f) * 600)
    assert r["overflow"]["volume"] == pytest.approx(2 * 0.5 * (8 - cap) * (1 - f) * 600)
    assert r["handled_volume"] + r["overflow"]["volume"] == pytest.approx(r["total_volume"])
    assert r["status"] == "NOT ADEQUATE" and r["severity"] == "warning"
    assert all(v is True or (isinstance(v, float) and v < 1e-6) for v in r["checks"].values())

def test_adequate_canal_has_no_overflow():
    r = run_analysis(GOOD, RATING_H, RATING_Q, T2, [0, 1, 2, 1, 0])
    assert r["status"] == "ADEQUATE" and r["overflow"]["volume"] == 0 and r["overflow"]["duration"] == 0
    assert r["normal_depth"]["depth"] < r["allowable_depth"]

def test_overtopping_case():
    r = run_analysis(GOOD, RATING_H, RATING_Q, T2, [0, 10, 20, 10, 0])
    assert r["severity"] == "error" and r["overbank"]["volume"] > 0
    assert r["overbank"]["volume"] < r["overflow"]["volume"] < r["total_volume"]
    assert any("exceeds the canal depth" in n for n in r["notes"])

def test_zero_flow_hydrograph():
    r = run_analysis(GOOD, RATING_H, RATING_Q, [0, 60, 120], [0, 0, 0])
    assert r["total_volume"] == 0 and r["normal_depth"]["depth"] == 0 and r["status"] == "ADEQUATE"

def test_uneven_time_uses_trapezoid_only():
    r = run_analysis(GOOD, RATING_H, RATING_Q, [0, 100, 300, 350, 600], [0, 3, 8, 4, 0])
    assert r["simpson"] is None and r["simpson_reasons"] and r["total_volume"] > 0
    assert any("Simpson" in n for n in r["notes"])

def test_summary_csv_export():
    text = summary_csv(run_analysis(GOOD, RATING_H, RATING_Q, T2, Q2))
    assert text.startswith("Section,Quantity,Value,Unit") and "Overflow volume" in text and "Result" in text


# ---------- sample files end to end ----------
def _load(case):
    d = SAMPLES / case
    p = parse_canal_params(read_csv(d / "canal_parameters.csv"))
    h, q = parse_rating_curve(read_csv(d / "rating_curve.csv"))
    t, hq, _ = parse_hydrograph(read_csv(d / "hydrograph.csv"))
    return p, h, q, t, hq

def test_case1_realistic_runs():
    p, h, q, t, hq = _load("case1_realistic")
    assert validate_rating_curve(h, q).ok
    r = run_analysis(p, h, q, t, hq)
    assert r["total_volume"] == pytest.approx(600 * 66.1)         # Σ interior Q = 66.1 (hand-summed)
    assert r["normal_depth"]["converged"] and r["normal_depth"]["depth"] > r["allowable_depth"]

def test_case3_invalid_rating_detected():
    _, h, q, _, _ = _load("case3_invalid_rating")
    rep = validate_rating_curve(h, q)
    assert not rep.ok and "equal" in rep.errors[0]
