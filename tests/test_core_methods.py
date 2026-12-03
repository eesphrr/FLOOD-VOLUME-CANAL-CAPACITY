"""Unit tests for the three numerical methods (hand calculations + scipy cross-checks)."""
import math
import pytest
from scipy import stats, integrate, optimize

from core.rating_curve import fit_linear_rating_curve, predict_discharge, RatingCurveError
from core.integration import (trapezoidal_rule, simpson_one_third_rule,
                              simpson_requirements, IntegrationError)
from core.normal_depth import newton_raphson_normal_depth, NormalDepthError
from core.canal_geometry import manning_discharge, manning_discharge_derivative


# ---------- Method 1: regression ----------
def test_regression_hand_calculation():
    # Hand calc: H̄=3, Q̄=4, Sxx=10, Sxy=6 -> slope 0.6, intercept 2.2, SSres=2.4, SStot=6 -> R²=0.6
    fit = fit_linear_rating_curve([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])
    assert fit["slope"] == pytest.approx(0.6)
    assert fit["intercept"] == pytest.approx(2.2)
    assert fit["r_squared"] == pytest.approx(0.6)
    assert predict_discharge(fit, 6) == pytest.approx(5.8)

def test_regression_matches_scipy():
    h = [0.2, 0.5, 0.7, 1.0, 1.3, 1.6]; q = [0.4, 1.9, 3.1, 4.8, 7.7, 9.1]
    fit = fit_linear_rating_curve(h, q); ref = stats.linregress(h, q)
    assert fit["slope"] == pytest.approx(ref.slope)
    assert fit["intercept"] == pytest.approx(ref.intercept)
    assert fit["r_squared"] == pytest.approx(ref.rvalue ** 2)

def test_regression_identical_levels_rejected():
    with pytest.raises(RatingCurveError):
        fit_linear_rating_curve([1, 1, 1], [1, 2, 3])

def test_regression_too_few_points():
    with pytest.raises(RatingCurveError):
        fit_linear_rating_curve([1], [1])

def test_regression_constant_discharge_r2_undefined():
    fit = fit_linear_rating_curve([1, 2, 3], [5, 5, 5])
    assert fit["slope"] == pytest.approx(0.0) and math.isnan(fit["r_squared"])


# ---------- Method 2: integration ----------
T = [0, 600, 1200, 1800, 2400]; Q = [0, 4, 8, 4, 0]

def test_trapezoid_hand_calculation():
    assert trapezoidal_rule(T, Q)["value"] == pytest.approx(600 * (0 / 2 + 4 + 8 + 4 + 0 / 2))  # 9600

def test_simpson_hand_calculation():
    assert simpson_one_third_rule(T, Q)["value"] == pytest.approx(600 / 3 * (0 + 4 * 4 + 2 * 8 + 4 * 4 + 0))  # 9600

def test_simpson_exact_for_quadratic_trapezoid_is_not():
    t, q = [0, 1, 2], [0, 1, 4]            # y = x², ∫0..2 = 8/3
    assert simpson_one_third_rule(t, q)["value"] == pytest.approx(8 / 3)
    assert trapezoidal_rule(t, q)["value"] == pytest.approx(3.0)

def test_integration_matches_scipy_uneven():
    t = [0, 10, 25, 30, 50]; q = [0, 3, 7, 4, 1]
    assert trapezoidal_rule(t, q)["value"] == pytest.approx(integrate.trapezoid(q, t))

def test_simpson_matches_scipy():
    t = list(range(0, 9)); q = [0, 1, 3, 4, 6, 5, 3, 2, 0]
    assert simpson_one_third_rule(t, q)["value"] == pytest.approx(integrate.simpson(q, x=t))

def test_simpson_requirements_odd_intervals():
    ok, why = simpson_requirements([0, 1, 2, 3])
    assert not ok and "odd" in why[0]
    with pytest.raises(IntegrationError):
        simpson_one_third_rule([0, 1, 2, 3], [0, 1, 2, 3])

def test_simpson_requirements_uneven():
    ok, why = simpson_requirements([0, 1, 3, 4, 5])
    assert not ok and any("uniform" in w for w in why)

def test_integration_bad_time_order():
    with pytest.raises(IntegrationError):
        trapezoidal_rule([0, 2, 1], [1, 1, 1])


# ---------- Method 3: Newton-Raphson ----------
def test_manning_hand_calculation():
    # b=2, z=0, S=0.01, n=0.02, y=1: A=2, P=4, R=0.5; Q = 50*2*0.5^(2/3)*0.1 = 6.2996
    assert manning_discharge(2, 0, 0.01, 0.02, 1.0) == pytest.approx(6.29961, abs=1e-4)

def test_newton_recovers_known_depth():
    q = manning_discharge(2, 0, 0.01, 0.02, 1.0)
    res = newton_raphson_normal_depth(q, 2, 0, 0.01, 0.02)
    assert res["converged"] and res["depth"] == pytest.approx(1.0, abs=1e-7)

@pytest.mark.parametrize("q,b,z,s,n", [(12, 2, 1.5, 0.0015, 0.015), (0.05, 0.5, 0, 0.02, 0.03),
                                       (150, 8, 2, 0.0005, 0.025), (1e-4, 1, 1, 0.001, 0.015)])
def test_newton_matches_brentq(q, b, z, s, n):
    res = newton_raphson_normal_depth(q, b, z, s, n)
    ref = optimize.brentq(lambda y: manning_discharge(b, z, s, n, y) - q, 1e-9, 100, xtol=1e-14)
    assert res["converged"] and res["depth"] == pytest.approx(ref, rel=1e-6)

def test_derivative_matches_finite_difference():
    b, z, s, n, y, h = 3, 1.5, 0.002, 0.015, 0.8, 1e-6
    num = (manning_discharge(b, z, s, n, y + h) - manning_discharge(b, z, s, n, y - h)) / (2 * h)
    assert manning_discharge_derivative(b, z, s, n, y) == pytest.approx(num, rel=1e-6)

def test_newton_zero_flow():
    r = newton_raphson_normal_depth(0, 2, 1, 0.001, 0.015)
    assert r["converged"] and r["depth"] == 0

@pytest.mark.parametrize("args", [(-1, 2, 1, .001, .015), (1, 0, 1, .001, .015), (1, -2, 1, .001, .015),
                                  (1, 2, -1, .001, .015), (1, 2, 1, 0, .015), (1, 2, 1, .001, 0),
                                  (float("nan"), 2, 1, .001, .015)])
def test_newton_invalid_inputs(args):
    with pytest.raises(NormalDepthError):
        newton_raphson_normal_depth(*args)

def test_newton_non_convergence_reported():
    r = newton_raphson_normal_depth(12, 2, 1.5, 0.0015, 0.015, max_iter=1, y0=50.0)
    assert not r["converged"] and "converge" in r["message"].lower()
