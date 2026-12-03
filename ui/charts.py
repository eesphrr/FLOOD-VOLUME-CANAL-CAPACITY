"""Plotly charts: rating curve and storm hydrograph (overflow shaded)."""
import plotly.graph_objects as go

BLUE, RED, GREY, ORANGE = "#0b6e99", "#c0392b", "#64748b", "#e67e22"


def rating_curve_chart(levels, discharges, fit, y_allow, q_manning, q_rating):
    x_hi = max(max(levels), y_allow) * 1.05
    x_lo = min(min(levels), y_allow, 0.0)
    xs = [x_lo, x_hi]
    fig = go.Figure()
    fig.add_scatter(x=levels, y=discharges, mode="markers", name="Observed data",
                    marker=dict(color=BLUE, size=9))
    fig.add_scatter(x=xs, y=[fit["intercept"] + fit["slope"] * x for x in xs], mode="lines",
                    name=f"Regression (R² = {fit['r_squared']:.4f})", line=dict(color=RED, width=2))
    fig.add_scatter(x=[y_allow], y=[q_manning], mode="markers", name="Manning capacity at allowable depth",
                    marker=dict(color=ORANGE, size=13, symbol="diamond"))
    fig.add_scatter(x=[y_allow], y=[q_rating], mode="markers", name="Rating curve at allowable depth",
                    marker=dict(color=RED, size=11, symbol="x"))
    fig.update_layout(title="Rating curve (water level vs discharge)", xaxis_title="Water level H (m)",
                      yaxis_title="Discharge Q (m³/s)", height=420, margin=dict(t=50, b=40),
                      legend=dict(orientation="h", y=-0.25))
    return fig


def _with_crossings(t, q, cap):
    """Insert points where the hydrograph crosses the capacity so shading is exact."""
    tt, qq = [t[0]], [q[0]]
    for i in range(len(t) - 1):
        a, b = q[i] - cap, q[i + 1] - cap
        if a * b < 0:
            tt.append(t[i] + a / (a - b) * (t[i + 1] - t[i]))
            qq.append(cap)
        tt.append(t[i + 1]); qq.append(q[i + 1])
    return tt, qq


def hydrograph_chart(t_seconds, q, capacity, capacity_full):
    tt, qq = _with_crossings(t_seconds, q, capacity)
    minutes = [v / 60 for v in tt]
    fig = go.Figure()
    # Baseline at capacity, then upper envelope max(Q, capacity) filled down to it = overflow area
    fig.add_scatter(x=minutes, y=[capacity] * len(minutes), mode="lines", line=dict(width=0),
                    showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=minutes, y=[max(v, capacity) for v in qq], mode="lines", line=dict(width=0),
                    fill="tonexty", fillcolor="rgba(192,57,43,0.35)", name="Overflow (excess volume)")
    fig.add_scatter(x=[v / 60 for v in t_seconds], y=q, mode="lines+markers", name="Storm hydrograph",
                    line=dict(color=BLUE, width=3), marker=dict(size=6))
    fig.add_hline(y=capacity, line=dict(color=ORANGE, dash="dash"),
                  annotation_text=f"Allowable capacity {capacity:.2f} m³/s", annotation_position="top left")
    fig.add_hline(y=capacity_full, line=dict(color=GREY, dash="dot"),
                  annotation_text=f"Full-depth capacity {capacity_full:.2f} m³/s", annotation_position="bottom left")
    fig.update_layout(title="Storm hydrograph", xaxis_title="Time (min)", yaxis_title="Flow Q (m³/s)",
                      height=440, margin=dict(t=50, b=40), legend=dict(orientation="h", y=-0.25))
    return fig
