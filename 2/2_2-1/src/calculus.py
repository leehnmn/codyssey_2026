"""Calculus module: Central-difference numerical differentiation and gradient plots.

Implements 1D numerical differentiation, multivariable numerical gradient,
numerical Hessian (for second-order optimization), and contour + gradient
vector-field visualization verifying orthogonality to level curves.
"""

from __future__ import annotations

import os
from typing import Callable, Dict, Tuple

import matplotlib.pyplot as plt
import numpy as np


def numerical_diff(
    f: Callable[[float], float], x: float, h: float = 1e-5
) -> float:
    """Compute the 1D derivative f'(x) using the central difference method.

    Mathematical formula:
        f'(x) ≈ (f(x + h) - f(x - h)) / (2 * h)

    Truncation error is O(h^2), which is much more accurate than forward
    difference O(h).

    Args:
        f: Scalar-valued function of a single float argument.
        x: Point at which to evaluate the derivative.
        h: Step size for finite differences.

    Returns:
        Approximate derivative f'(x) as a float.
    """
    return float((f(x + h) - f(x - h)) / (2.0 * h))


def numerical_gradient(
    f: Callable[[np.ndarray], float], x: np.ndarray, h: float = 1e-5
) -> np.ndarray:
    """Compute the gradient vector grad f(x) via central differences.

    Mathematical formula:
        (grad f(x))_i ≈ (f(x + h * e_i) - f(x - h * e_i)) / (2 * h)

    Args:
        f: Scalar-valued function accepting a NumPy array x.
        x: Input array of arbitrary shape at which to evaluate the gradient.
        h: Finite-difference step size.

    Returns:
        NumPy array of the same shape as x containing partial derivatives.
    """
    x_arr = np.asarray(x, dtype=np.float64)
    grad = np.zeros_like(x_arr, dtype=np.float64)

    it = np.nditer(x_arr, flags=["multi_index"], op_flags=["readwrite"])
    while not it.finished:
        idx = it.multi_index
        orig_val = x_arr[idx]

        x_plus = x_arr.copy()
        x_plus[idx] = orig_val + h
        fx_plus = float(f(x_plus))

        x_minus = x_arr.copy()
        x_minus[idx] = orig_val - h
        fx_minus = float(f(x_minus))

        grad[idx] = (fx_plus - fx_minus) / (2.0 * h)
        it.iternext()

    return grad


def numerical_hessian(
    f: Callable[[np.ndarray], float], x: np.ndarray, h: float = 1e-4
) -> np.ndarray:
    """Compute the Hessian matrix H_ij = d^2 f / (dx_i dx_j) via central differences.

    Mathematical formula:
        H_ii ≈ (f(x + h e_i) - 2 f(x) + f(x - h e_i)) / h^2
        H_ij ≈ (f(x + h e_i + h e_j) - f(x + h e_i - h e_j)
                - f(x - h e_i + h e_j) + f(x - h e_i - h e_j)) / (4 h^2)

    Args:
        f: Scalar-valued function taking a 1D NumPy vector x of shape (n,).
        x: 1D input vector of shape (n,).
        h: Finite-difference step size.

    Returns:
        Symmetric 2D Hessian matrix of shape (n, n).
    """
    x_arr = np.asarray(x, dtype=np.float64).ravel()
    n = x_arr.size
    hessian = np.zeros((n, n), dtype=np.float64)
    f0 = float(f(x_arr))

    for i in range(n):
        e_i = np.zeros(n, dtype=np.float64)
        e_i[i] = h
        hessian[i, i] = (float(f(x_arr + e_i)) - 2.0 * f0 + float(f(x_arr - e_i))) / (
            h * h
        )
        for j in range(i + 1, n):
            e_j = np.zeros(n, dtype=np.float64)
            e_j[j] = h
            f_pp = float(f(x_arr + e_i + e_j))
            f_pm = float(f(x_arr + e_i - e_j))
            f_mp = float(f(x_arr - e_i + e_j))
            f_mm = float(f(x_arr - e_i - e_j))
            val = (f_pp - f_pm - f_mp + f_mm) / (4.0 * h * h)
            hessian[i, j] = val
            hessian[j, i] = val

    return hessian


def verify_numerical_diff(x: float = 3.0) -> Dict[str, float]:
    """Verify numerical_diff on f(x) = x^2 at x = 3 against analytical 2x = 6.

    Args:
        x: Evaluation point (default 3.0).

    Returns:
        Dictionary with numerical_value, analytical_value, and abs_error.
    """
    f = lambda t: t**2
    num_val = numerical_diff(f, x)
    ana_val = 2.0 * x
    abs_error = abs(num_val - ana_val)
    return {
        "x": x,
        "numerical_value": num_val,
        "analytical_value": ana_val,
        "abs_error": abs_error,
    }


def quadratic_bowl(v: np.ndarray) -> float:
    """Evaluate f(x, y) = x^2 + y^2."""
    return float(v[0] ** 2 + v[1] ** 2)


def visualize_gradient_contours(
    save_path: str = "outputs/gradient_visualization.png",
    x_range: Tuple[float, float] = (-3.0, 3.0),
    y_range: Tuple[float, float] = (-3.0, 3.0),
) -> Dict[str, float]:
    """Plot contours of f(x, y) = x^2 + y^2 and gradient arrows on level curves.

    Demonstrates visually and numerically that grad f = [2x, 2y] points in the
    steepest ascent direction and is orthogonal to the contour lines (dot product
    with tangent vector t = [-y, x] is zero).

    Args:
        save_path: Output PNG file path.
        x_range: Horizontal axis range.
        y_range: Vertical axis range.

    Returns:
        Dictionary summarizing the max gradient-tangent dot product on contours.
    """
    xs = np.linspace(x_range[0], x_range[1], 200)
    ys = np.linspace(y_range[0], y_range[1], 200)
    X, Y = np.meshgrid(xs, ys)
    Z = X**2 + Y**2

    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    levels = [1.0, 2.0, 4.0, 6.0, 9.0, 12.0]
    contours = ax.contour(X, Y, Z, levels=levels, cmap="viridis", linewidths=1.6)
    ax.clabel(contours, inline=True, fontsize=8.5, fmt="f=%.0f")

    # Sample points directly on contour rings r^2 = 1, 4, 9 to verify orthogonality
    radii = [1.0, 2.0, np.sqrt(9.0)]
    angles = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)

    px_list, py_list, gx_list, gy_list = [], [], [], []
    max_dot_product = 0.0

    for r in radii:
        for ang in angles:
            pt = np.array([r * np.cos(ang), r * np.sin(ang)], dtype=np.float64)
            grad = numerical_gradient(quadratic_bowl, pt)

            # Unit tangent vector along the circle x^2 + y^2 = r^2
            tangent = np.array([-np.sin(ang), np.cos(ang)], dtype=np.float64)
            grad_unit = grad / (np.linalg.norm(grad) + 1e-12)
            dot_val = abs(float(np.dot(grad_unit, tangent)))
            max_dot_product = max(max_dot_product, dot_val)

            px_list.append(pt[0])
            py_list.append(pt[1])
            # Scale arrow length proportionally for clear visualization
            gx_list.append(grad[0] * 0.16)
            gy_list.append(grad[1] * 0.16)

    ax.quiver(
        px_list,
        py_list,
        gx_list,
        gy_list,
        angles="xy",
        scale_units="xy",
        scale=1.0,
        color="#d62728",
        width=0.006,
        label="Gradient Vector (grad f)",
        zorder=5,
    )

    # Draw a local tangent segment at (sqrt(2), sqrt(2)) on f=4 to illustrate 90 deg
    p_demo = np.array([np.sqrt(2.0), np.sqrt(2.0)])
    t_demo = np.array([-1.0 / np.sqrt(2.0), 1.0 / np.sqrt(2.0)])
    seg = np.vstack([p_demo - 0.8 * t_demo, p_demo + 0.8 * t_demo])
    ax.plot(
        seg[:, 0],
        seg[:, 1],
        color="#1f77b4",
        linewidth=2.2,
        linestyle="--",
        label="Contour Tangent (90 deg to grad f)",
        zorder=6,
    )
    ax.scatter([p_demo[0]], [p_demo[1]], color="#1f77b4", s=45, zorder=7)

    ax.axhline(0, color="#888888", linewidth=0.7)
    ax.axvline(0, color="#888888", linewidth=0.7)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(x_range)
    ax.set_ylim(y_range)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title(
        "Contour Plot of f(x, y) = x^2 + y^2 with Gradient Vectors\n"
        f"(Max |grad_unit . tangent| = {max_dot_product:.2e} -> Orthogonal)",
        fontsize=11.5,
    )
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(True, linestyle=":", alpha=0.4)

    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)

    return {"max_unit_dot_product": max_dot_product}
