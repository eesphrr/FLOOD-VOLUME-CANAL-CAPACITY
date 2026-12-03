"""Channel geometry and Manning's equation (shared helpers, SI units).

Trapezoidal section: bottom width b (m), side slope z (horizontal : 1 vertical).
z = 0 gives a rectangular canal.
"""
import math


def flow_area(b, z, y):
    """A = y (b + z y)"""
    return y * (b + z * y)


def wetted_perimeter(b, z, y):
    """P = b + 2 y sqrt(1 + z^2)"""
    return b + 2.0 * y * math.sqrt(1.0 + z * z)


def top_width(b, z, y):
    """T = b + 2 z y   (also dA/dy)"""
    return b + 2.0 * z * y


def hydraulic_radius(b, z, y):
    """R = A / P"""
    return flow_area(b, z, y) / wetted_perimeter(b, z, y)


def manning_discharge(b, z, slope, n, y):
    """Manning's equation (SI): Q = (1/n) A R^(2/3) S^(1/2)."""
    if y <= 0:
        return 0.0
    area = flow_area(b, z, y)
    radius = hydraulic_radius(b, z, y)
    return (1.0 / n) * area * radius ** (2.0 / 3.0) * math.sqrt(slope)


def manning_discharge_derivative(b, z, slope, n, y):
    """Analytic dQ/dy used by Newton-Raphson.

    ln Q = const + ln A + (2/3) ln R = const + (5/3) ln A - (2/3) ln P
    with dA/dy = T and dP/dy = 2 sqrt(1+z^2), so
        dQ/dy = Q * [ (5/3) T / A  -  (2/3) (2 sqrt(1+z^2)) / P ]
    """
    if y <= 0:
        return 0.0
    q = manning_discharge(b, z, slope, n, y)
    area = flow_area(b, z, y)
    perim = wetted_perimeter(b, z, y)
    dp_dy = 2.0 * math.sqrt(1.0 + z * z)
    return q * ((5.0 / 3.0) * top_width(b, z, y) / area - (2.0 / 3.0) * dp_dy / perim)
