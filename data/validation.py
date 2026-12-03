"""Input validation. Errors block the analysis; warnings let it continue."""
import math
from dataclasses import dataclass, field

CANAL_PARAMETER_KEYS = ["bottom_width_m", "side_slope_z", "channel_slope",
                        "manning_n", "canal_depth_m", "freeboard_m"]


@dataclass
class Report:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    def extend(self, other):
        self.errors += other.errors
        self.warnings += other.warnings
        return self


def _all_finite(values):
    return all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)


def validate_canal_params(p):
    r = Report()
    missing = [k for k in CANAL_PARAMETER_KEYS if k not in p]
    if missing:
        r.errors.append(f"Missing canal parameter(s): {', '.join(missing)}.")
        return r
    if not _all_finite([p[k] for k in CANAL_PARAMETER_KEYS]):
        r.errors.append("All canal parameters must be finite numbers.")
        return r
    if p["bottom_width_m"] <= 0:
        r.errors.append("Canal bottom width must be greater than 0 m.")
    if p["side_slope_z"] < 0:
        r.errors.append("Side slope z cannot be negative (use 0 for a rectangular canal).")
    if p["channel_slope"] <= 0:
        r.errors.append("Canal slope must be greater than 0 m/m.")
    elif p["channel_slope"] > 0.05:
        r.warnings.append("Canal slope above 0.05 m/m is very steep; Manning's equation may be unreliable (check units: m/m, not %).")
    if p["manning_n"] <= 0:
        r.errors.append("Manning's n must be greater than 0.")
    elif not 0.010 <= p["manning_n"] <= 0.100:
        r.warnings.append("Manning's n is outside the usual range 0.010-0.100; please double-check.")
    if p["canal_depth_m"] <= 0:
        r.errors.append("Canal depth must be greater than 0 m.")
    if p["freeboard_m"] < 0:
        r.errors.append("Freeboard cannot be negative.")
    if p["canal_depth_m"] > 0 and p["freeboard_m"] >= p["canal_depth_m"]:
        r.errors.append("Freeboard must be smaller than the canal depth (no usable depth remains).")
    elif p["canal_depth_m"] > 0 and p["freeboard_m"] > 0.5 * p["canal_depth_m"]:
        r.warnings.append("Freeboard is more than half of the canal depth; please double-check.")
    return r


def validate_rating_curve(levels, discharges):
    r = Report()
    if len(levels) != len(discharges):
        r.errors.append("Rating curve: water level and discharge columns have different lengths.")
        return r
    if len(levels) < 3:
        r.errors.append(f"Rating curve needs at least 3 data points (found {len(levels)}).")
        return r
    if not _all_finite(levels + discharges):
        r.errors.append("Rating curve contains non-finite values.")
        return r
    if min(levels) < 0:
        r.errors.append("Rating curve: water levels cannot be negative.")
    if min(discharges) < 0:
        r.errors.append("Rating curve: discharge values cannot be negative.")
    if max(levels) - min(levels) < 1e-12:
        r.errors.append("Rating curve: all water level values are equal, so a regression line cannot be "
                        "determined. Provide at least two different water levels.")
        return r
    if len(set(levels)) < len(levels):
        r.warnings.append("Rating curve has repeated water level values.")
    pairs = sorted(zip(levels, discharges))
    if any(pairs[i + 1][1] < pairs[i][1] for i in range(len(pairs) - 1)):
        r.warnings.append("Discharge does not increase steadily with water level; check the rating curve data.")
    if len(levels) < 5:
        r.warnings.append("Fewer than 5 rating curve points; the fit may be unreliable.")
    return r


def validate_hydrograph(t_seconds, discharges):
    r = Report()
    if len(t_seconds) != len(discharges):
        r.errors.append("Hydrograph: time and flow columns have different lengths.")
        return r
    if len(t_seconds) < 2:
        r.errors.append(f"Hydrograph needs at least 2 data points (found {len(t_seconds)}).")
        return r
    if not _all_finite(t_seconds + discharges):
        r.errors.append("Hydrograph contains non-finite values.")
        return r
    if any(t_seconds[i + 1] <= t_seconds[i] for i in range(len(t_seconds) - 1)):
        r.errors.append("Hydrograph: time values must be strictly increasing (no duplicates or reversals).")
    if min(discharges) < 0:
        r.errors.append("Hydrograph: flow rates cannot be negative.")
    if r.errors:
        return r
    peak = max(discharges)
    if peak == 0:
        r.warnings.append("All hydrograph flow values are zero; there is no flood volume to evaluate.")
    elif discharges[-1] > 0.1 * peak:
        r.warnings.append("Flow at the end of the hydrograph is still above 10% of the peak; the storm record may be "
                          "truncated and the volume underestimated.")
    return r
