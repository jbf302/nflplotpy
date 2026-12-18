"""Collision / overlap avoidance for placed logos, wordmarks, and headshots."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from matplotlib.axes import Axes


def repel_positions(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    *,
    radius_x: float | np.ndarray,
    radius_y: float | np.ndarray,
    bounds: tuple[float, float, float, float] | None = None,
    max_iter: int = 180,
    padding: float = 0.06,
    pull_strength: float = 0.04,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Separate overlapping 2D image boxes with a lightweight force-directed pass.

    Operates in normalized box coordinates so anisotropic axes (e.g. EPA from
    -0.2 to 0.2 on x and 0 to 100 on y) behave identically on both axes.

    Args:
        x: Original anchor x coordinates.
        y: Original anchor y coordinates.
        radius_x: Half-width of each image in the same units as *x*.
        radius_y: Half-height of each image in the same units as *y*.
        bounds: Optional ``(x_min, x_max, y_min, y_max)`` clamp box (order-safe
            even when an axis is inverted).
        max_iter: Maximum solver iterations.
        padding: Extra fractional clearance around each box (e.g. 0.06 = 6%).
        pull_strength: Gentle spring factor pulling boxes back toward anchors.
        seed: Deterministic RNG seed used to break exact-overlap symmetry.

    Returns:
        Tuple ``(new_x, new_y)`` of adjusted coordinates.
    """
    orig_x = np.asarray(x, dtype=float)
    orig_y = np.asarray(y, dtype=float)
    n = len(orig_x)
    if n <= 1:
        return orig_x.copy(), orig_y.copy()

    rx = np.broadcast_to(np.asarray(radius_x, dtype=float), (n,)).copy()
    ry = np.broadcast_to(np.asarray(radius_y, dtype=float), (n,)).copy()
    rx = np.maximum(rx, 1e-9) * (1.0 + max(0.0, padding))
    ry = np.maximum(ry, 1e-9) * (1.0 + max(0.0, padding))

    px = orig_x.copy()
    py = orig_y.copy()
    rng = np.random.default_rng(seed)

    # Break exact ties deterministically with a tiny jitter
    for i in range(n):
        for j in range(i + 1, n):
            if abs(px[i] - px[j]) < 1e-12 and abs(py[i] - py[j]) < 1e-12:
                angle = rng.uniform(0.0, 2.0 * np.pi)
                px[j] += np.cos(angle) * rx[j] * 0.05
                py[j] += np.sin(angle) * ry[j] * 0.05

    x_lo = x_hi = y_lo = y_hi = None
    if bounds is not None:
        x_lo, x_hi = min(bounds[0], bounds[1]), max(bounds[0], bounds[1])
        y_lo, y_hi = min(bounds[2], bounds[3]), max(bounds[2], bounds[3])

    for _ in range(max_iter):
        moved = False
        disp_x = np.zeros(n, dtype=float)
        disp_y = np.zeros(n, dtype=float)
        overlapping = np.zeros(n, dtype=bool)

        for i in range(n):
            for j in range(i + 1, n):
                min_dx = rx[i] + rx[j]
                min_dy = ry[i] + ry[j]
                dx = px[j] - px[i]
                dy = py[j] - py[i]
                ox = min_dx - abs(dx)
                oy = min_dy - abs(dy)
                if ox > 0.0 and oy > 0.0:
                    moved = True
                    overlapping[i] = True
                    overlapping[j] = True
                    # Push apart along the axis of smaller fractional overlap
                    if ox / min_dx <= oy / min_dy:
                        sign = 1.0 if dx >= 0.0 else -1.0
                        shift = sign * (ox * 0.52)
                        disp_x[i] -= shift
                        disp_x[j] += shift
                    else:
                        sign = 1.0 if dy >= 0.0 else -1.0
                        shift = sign * (oy * 0.52)
                        disp_y[i] -= shift
                        disp_y[j] += shift

        if pull_strength > 0.0:
            free = ~overlapping
            disp_x[free] += (orig_x[free] - px[free]) * pull_strength
            disp_y[free] += (orig_y[free] - py[free]) * pull_strength

        px += disp_x
        py += disp_y

        if (
            x_lo is not None
            and x_hi is not None
            and y_lo is not None
            and y_hi is not None
        ):
            px = np.clip(px, x_lo + rx * 0.5, x_hi - rx * 0.5)
            py = np.clip(py, y_lo + ry * 0.5, y_hi - ry * 0.5)

        if not moved:
            break

    return px, py


def compute_axes_data_radii(
    ax: Axes,
    size_inches: float,
) -> tuple[float, float]:
    """Convert a physical square size in inches to ``(radius_x, radius_y)`` in data units."""
    fig = ax.figure
    if fig is None:
        return (size_inches * 0.05, size_inches * 0.05)

    fig_w, fig_h = fig.get_size_inches()
    bbox = ax.get_position()
    ax_w_in = max(float(fig_w * bbox.width), 0.1)
    ax_h_in = max(float(fig_h * bbox.height), 0.1)

    x_lo, x_hi = ax.get_xlim()
    y_lo, y_hi = ax.get_ylim()
    x_span = max(abs(float(x_hi - x_lo)), 1e-9)
    y_span = max(abs(float(y_hi - y_lo)), 1e-9)

    rx = (size_inches / ax_w_in) * x_span * 0.5
    ry = (size_inches / ax_h_in) * y_span * 0.5
    return (rx, ry)
