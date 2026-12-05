"""Optimization module: VanillaGD, Momentum, Adam, and Newton's Method.

Implements first-order gradient-based optimizers (VanillaGD, Momentum, Adam)
and a second-order Hessian-based optimizer (NewtonMethod), together with
trajectory optimization helpers and contour visualization functions.
"""

from __future__ import annotations

import os
from typing import Callable, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np

from src.calculus import numerical_hessian


# ---------------------------------------------------------------------------
# Objective Functions & Analytical Gradients
# ---------------------------------------------------------------------------


def f_circle(x: np.ndarray) -> float:
    """Isotropic quadratic bowl: f(x, y) = x^2 + y^2."""
    return float(x[0] ** 2 + x[1] ** 2)


def grad_circle(x: np.ndarray) -> np.ndarray:
    """Analytical gradient of f(x, y) = x^2 + y^2: [2x, 2y]."""
    return np.array([2.0 * x[0], 2.0 * x[1]], dtype=np.float64)


def f_ellipse(x: np.ndarray) -> float:
    """Anisotropic elliptical valley: f(x, y) = x^2 + 10 * y^2."""
    return float(x[0] ** 2 + 10.0 * x[1] ** 2)


def grad_ellipse(x: np.ndarray) -> np.ndarray:
    """Analytical gradient of f(x, y) = x^2 + 10 * y^2: [2x, 20y]."""
    return np.array([2.0 * x[0], 20.0 * x[1]], dtype=np.float64)


def f_quartic_valley(x: np.ndarray) -> float:
    """Non-quadratic convex valley for Newton's method comparison: x^2 + 10*y^2 + 0.2*x^4 + 0.2*y^4."""
    return float(x[0] ** 2 + 10.0 * x[1] ** 2 + 0.2 * (x[0] ** 4 + x[1] ** 4))


def grad_quartic_valley(x: np.ndarray) -> np.ndarray:
    """Analytical gradient of f_quartic_valley."""
    return np.array(
        [2.0 * x[0] + 0.8 * (x[0] ** 3), 20.0 * x[1] + 0.8 * (x[1] ** 3)],
        dtype=np.float64,
    )


# ---------------------------------------------------------------------------
# Optimizer Classes
# ---------------------------------------------------------------------------


class BaseOptimizer:
    """Abstract base class for iterative parameter optimizers."""

    def __init__(self, lr: float = 0.1) -> None:
        """Initialize the optimizer with a learning rate.

        Args:
            lr: Step size (learning rate) eta > 0.
        """
        if lr <= 0:
            raise ValueError(f"Learning rate must be positive, got {lr}.")
        self.lr = float(lr)

    def reset(self) -> None:
        """Reset any internal optimizer state (velocity, moments, step count)."""

    def step(self, params: np.ndarray, grads: np.ndarray) -> np.ndarray:
        """Compute updated parameters given current parameters and gradients.

        Args:
            params: Current parameter vector.
            grads: Gradient vector evaluated at params.

        Returns:
            Updated parameter vector as a new NumPy array.
        """
        raise NotImplementedError


class VanillaGD(BaseOptimizer):
    """Vanilla Gradient Descent optimizer.

    Update rule:
        theta_{t+1} = theta_t - lr * grad f(theta_t)
    """

    def step(self, params: np.ndarray, grads: np.ndarray) -> np.ndarray:
        """Perform one Vanilla Gradient Descent update step.

        Args:
            params: Current parameter array.
            grads: Gradient array matching params shape.

        Returns:
            Updated parameter array.
        """
        return np.asarray(params, dtype=np.float64) - self.lr * np.asarray(
            grads, dtype=np.float64
        )


class Momentum(BaseOptimizer):
    """Gradient Descent with Classical Momentum.

    Update rule:
        v_{t+1} = beta * v_t - lr * grad f(theta_t)
        theta_{t+1} = theta_t + v_{t+1}
    """

    def __init__(self, lr: float = 0.1, beta: float = 0.9) -> None:
        """Initialize Momentum optimizer.

        Args:
            lr: Learning rate eta.
            beta: Momentum decay coefficient in [0, 1). Defaults to 0.9.
        """
        super().__init__(lr=lr)
        self.beta = float(beta)
        self.velocity: Optional[np.ndarray] = None

    def reset(self) -> None:
        """Clear accumulated velocity."""
        self.velocity = None

    def step(self, params: np.ndarray, grads: np.ndarray) -> np.ndarray:
        """Perform one Momentum update step.

        Args:
            params: Current parameter array.
            grads: Gradient array matching params shape.

        Returns:
            Updated parameter array.
        """
        p = np.asarray(params, dtype=np.float64)
        g = np.asarray(grads, dtype=np.float64)
        if self.velocity is None:
            self.velocity = np.zeros_like(p)
        self.velocity = self.beta * self.velocity - self.lr * g
        return p + self.velocity


class Adam(BaseOptimizer):
    """Adam optimizer (Adaptive Moment Estimation: Momentum + RMSProp).

    Update rule:
        m_t = beta1 * m_{t-1} + (1 - beta1) * g_t
        v_t = beta2 * v_{t-1} + (1 - beta2) * g_t^2
        m_hat = m_t / (1 - beta1^t)
        v_hat = v_t / (1 - beta2^t)
        theta_{t+1} = theta_t - lr * m_hat / (sqrt(v_hat) + eps)
    """

    def __init__(
        self,
        lr: float = 0.1,
        beta1: float = 0.9,
        beta2: float = 0.999,
        eps: float = 1e-8,
    ) -> None:
        """Initialize Adam optimizer.

        Args:
            lr: Step size eta.
            beta1: Exponential decay rate for the first moment estimate.
            beta2: Exponential decay rate for the second moment estimate.
            eps: Small constant for numerical stability.
        """
        super().__init__(lr=lr)
        self.beta1 = float(beta1)
        self.beta2 = float(beta2)
        self.eps = float(eps)
        self.m: Optional[np.ndarray] = None
        self.v: Optional[np.ndarray] = None
        self.t: int = 0

    def reset(self) -> None:
        """Reset moment estimates and time step."""
        self.m = None
        self.v = None
        self.t = 0

    def step(self, params: np.ndarray, grads: np.ndarray) -> np.ndarray:
        """Perform one Adam update step.

        Args:
            params: Current parameter array.
            grads: Gradient array matching params shape.

        Returns:
            Updated parameter array.
        """
        p = np.asarray(params, dtype=np.float64)
        g = np.asarray(grads, dtype=np.float64)
        if self.m is None or self.v is None:
            self.m = np.zeros_like(p)
            self.v = np.zeros_like(p)

        self.t += 1
        self.m = self.beta1 * self.m + (1.0 - self.beta1) * g
        self.v = self.beta2 * self.v + (1.0 - self.beta2) * (g**2)

        m_hat = self.m / (1.0 - self.beta1**self.t)
        v_hat = self.v / (1.0 - self.beta2**self.t)
        return p - self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


class NewtonMethod:
    """Second-order Newton optimization using the Hessian matrix.

    Update rule:
        theta_{t+1} = theta_t - lr * (H(theta_t) + damping * I)^{-1} @ grad f(theta_t)
    """

    def __init__(self, lr: float = 1.0, damping: float = 1e-8) -> None:
        """Initialize Newton's Method optimizer.

        Args:
            lr: Damped step multiplier (1.0 for pure Newton step).
            damping: Diagonal Tikhonov regularization for invertibility.
        """
        self.lr = float(lr)
        self.damping = float(damping)

    def optimize(
        self,
        f: Callable[[np.ndarray], float],
        grad_f: Callable[[np.ndarray], np.ndarray],
        init_params: np.ndarray,
        n_iters: int = 20,
        tol: float = 1e-10,
    ) -> Tuple[np.ndarray, List[float]]:
        """Run Newton's method using numerical Hessian estimation.

        Args:
            f: Objective function f(theta) -> scalar.
            grad_f: Gradient function grad_f(theta) -> vector.
            init_params: Starting parameter vector.
            n_iters: Maximum number of Newton steps.
            tol: Gradient norm stopping tolerance.

        Returns:
            Tuple of (trajectory array of shape (T, d), loss history list).
        """
        theta = np.asarray(init_params, dtype=np.float64).copy()
        trajectory = [theta.copy()]
        losses = [float(f(theta))]

        for _ in range(n_iters):
            g = np.asarray(grad_f(theta), dtype=np.float64)
            if np.linalg.norm(g) < tol:
                break
            h = numerical_hessian(f, theta)
            h_reg = h + self.damping * np.eye(theta.size)
            delta = np.linalg.solve(h_reg, g)
            theta = theta - self.lr * delta
            trajectory.append(theta.copy())
            losses.append(float(f(theta)))

        return np.array(trajectory), losses


# ---------------------------------------------------------------------------
# Trajectory Runner & Visualization Functions
# ---------------------------------------------------------------------------


def run_optimizer(
    optimizer: BaseOptimizer,
    f: Callable[[np.ndarray], float],
    grad_f: Callable[[np.ndarray], np.ndarray],
    init_params: np.ndarray,
    n_iters: int = 100,
    clip_bound: float = 1e6,
) -> Tuple[np.ndarray, List[float]]:
    """Run a first-order optimizer for n_iters steps and record its path.

    Args:
        optimizer: Instance of VanillaGD, Momentum, or Adam.
        f: Scalar objective function f(theta).
        grad_f: Gradient function grad_f(theta).
        init_params: Starting 2D parameter vector.
        n_iters: Number of optimization iterations.
        clip_bound: Stop early if norm exceeds clip_bound (for diverging runs).

    Returns:
        Tuple of (trajectory array of shape (T+1, d), list of objective values).
    """
    optimizer.reset()
    theta = np.asarray(init_params, dtype=np.float64).copy()
    trajectory = [theta.copy()]
    losses = [float(f(theta))]

    for _ in range(n_iters):
        g = grad_f(theta)
        theta = optimizer.step(theta, g)
        trajectory.append(theta.copy())
        if not np.all(np.isfinite(theta)) or np.linalg.norm(theta) > clip_bound:
            losses.append(float("inf"))
            break
        losses.append(float(f(theta)))

    return np.array(trajectory), losses


def plot_contour_trajectories(
    f: Callable[[np.ndarray], float],
    trajectories: Dict[str, np.ndarray],
    title: str,
    save_path: str,
    xlim: Tuple[float, float] = (-6.0, 6.0),
    ylim: Tuple[float, float] = (-6.0, 6.0),
    levels: int | List[float] = 25,
    linestyles: Optional[Dict[str, str]] = None,
) -> None:
    """Plot optimization trajectories overlaid on 2D contour lines.

    Args:
        f: Scalar objective function accepting a 2D NumPy vector.
        trajectories: Mapping from label name to trajectory array (T, 2).
        title: Plot title.
        save_path: Output PNG file path.
        xlim: Horizontal axis limits.
        ylim: Vertical axis limits.
        levels: Contour level count or explicit level list.
        linestyles: Optional per-label Matplotlib linestyle mapping.
    """
    xs = np.linspace(xlim[0], xlim[1], 240)
    ys = np.linspace(ylim[0], ylim[1], 240)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(X)
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            Z[i, j] = f(np.array([X[i, j], Y[i, j]]))

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    cs = ax.contour(X, Y, Z, levels=levels, cmap="viridis", alpha=0.75)
    ax.clabel(cs, inline=True, fontsize=7.5, fmt="%.1f")

    palette = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e"]
    default_styles = ["--", "-", "-.", ":"]

    for idx, (label, traj) in enumerate(trajectories.items()):
        color = palette[idx % len(palette)]
        ls = (
            linestyles[label]
            if (linestyles is not None and label in linestyles)
            else default_styles[idx % len(default_styles)]
        )
        ax.plot(
            traj[:, 0],
            traj[:, 1],
            linestyle=ls,
            marker="o",
            markersize=3.5,
            linewidth=1.9,
            color=color,
            label=label,
            zorder=4 + idx,
        )
        ax.scatter(
            [traj[0, 0]],
            [traj[0, 1]],
            color="black",
            s=55,
            zorder=10,
        )

    ax.scatter([0.0], [0.0], color="gold", edgecolor="black", s=90, marker="*", zorder=11, label="Optimum (0, 0)")
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title(title, fontsize=11.5)
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(True, linestyle=":", alpha=0.4)

    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(save_path, dpi=150)
    plt.close(fig)


def run_all_optimizer_experiments(output_dir: str = "outputs") -> Dict[str, object]:
    """Run all required and bonus optimizer experiments and save visualizations.

    Experiments:
        1. VanillaGD (lr=0.1, 100 steps) on f(x,y) = x^2 + y^2 -> reaches origin (< 0.1).
        2. Divergence verification for lr >= 0.5 (lr=1.05 on x^2+y^2 and lr=0.5 on x^2+10y^2).
        3. VanillaGD vs Momentum (beta=0.9) on f(x,y) = x^2 + y^2.
        4. VanillaGD vs Momentum (beta=0.9) on elliptical f(x,y) = x^2 + 10y^2.
        5. Bonus: VanillaGD vs Momentum vs Adam convergence speed comparison.
        6. Bonus: NewtonMethod vs VanillaGD on non-quadratic convex valley.

    Args:
        output_dir: Directory to store generated PNG plots.

    Returns:
        Summary dictionary with final coordinates, norms, and iteration metrics.
    """
    os.makedirs(output_dir, exist_ok=True)
    init = np.array([5.0, 5.0], dtype=np.float64)

    # 1. VanillaGD convergence (lr=0.1, 100 iterations)
    gd_traj, gd_losses = run_optimizer(
        VanillaGD(lr=0.1), f_circle, grad_circle, init, n_iters=100
    )
    plot_contour_trajectories(
        f_circle,
        {"Vanilla GD (lr=0.1, 100 steps)": gd_traj},
        "Vanilla GD Convergence on f(x, y) = x^2 + y^2",
        os.path.join(output_dir, "gd_convergence.png"),
        linestyles={"Vanilla GD (lr=0.1, 100 steps)": "--"},
    )

    # 2. Divergence for lr >= 0.5
    # Note: On f(x,y)=x^2+y^2, grad=[2x,2y], so stability threshold is lr < 1.0:
    # lr=0.5 jumps to (0,0) in 1 step, lr=1.0 oscillates endlessly, lr=1.05 (>=0.5) diverges!
    # On f(x,y)=x^2+10y^2, lr=0.5 directly diverges since 1 - 20*0.5 = -9.
    traj_osc, _ = run_optimizer(
        VanillaGD(lr=1.0), f_circle, grad_circle, np.array([2.0, 2.0]), n_iters=10
    )
    traj_div_circle, _ = run_optimizer(
        VanillaGD(lr=1.2), f_circle, grad_circle, np.array([0.5, 0.5]), n_iters=10
    )
    traj_div_ellipse, _ = run_optimizer(
        VanillaGD(lr=0.5), f_ellipse, grad_ellipse, np.array([2.0, 0.2]), n_iters=4
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))
    xs = np.linspace(-6.0, 6.0, 200)
    ys = np.linspace(-6.0, 6.0, 200)
    X, Y = np.meshgrid(xs, ys)
    ax1.contour(X, Y, X**2 + Y**2, levels=18, cmap="viridis", alpha=0.65)
    ax1.plot(
        traj_osc[:, 0],
        traj_osc[:, 1],
        "b--o",
        markersize=4,
        label="lr=1.0 (Periodic Oscillation)",
    )
    ax1.plot(
        traj_div_circle[:, 0],
        traj_div_circle[:, 1],
        "r-s",
        markersize=4,
        label="lr=1.2 (>=0.5, Diverging)",
    )
    ax1.set_xlim(-6.0, 6.0)
    ax1.set_ylim(-6.0, 6.0)
    ax1.set_title("f(x, y) = x^2 + y^2: Oscillation & Divergence (lr >= 0.5)")
    ax1.set_xlabel("x")
    ax1.set_ylabel("y")
    ax1.legend(fontsize=8.5)
    ax1.grid(True, linestyle=":", alpha=0.4)

    ax2.contour(X, Y, X**2 + 10.0 * Y**2, levels=20, cmap="viridis", alpha=0.65)
    ax2.plot(
        traj_div_ellipse[:, 0],
        traj_div_ellipse[:, 1],
        "r-o",
        markersize=5,
        label="lr=0.5 on x^2+10y^2 (Exploding)",
    )
    ax2.set_xlim(-6.0, 6.0)
    ax2.set_ylim(-6.0, 6.0)
    ax2.set_title("f(x, y) = x^2 + 10y^2: Immediate Divergence at lr=0.5")
    ax2.set_xlabel("x")
    ax2.set_ylabel("y")
    ax2.legend(fontsize=8.5)
    ax2.grid(True, linestyle=":", alpha=0.4)

    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "gd_divergence.png"), dpi=150)
    plt.close(fig)

    # 3. VanillaGD vs Momentum on f(x,y) = x^2 + y^2
    mom_circle_traj, mom_circle_losses = run_optimizer(
        Momentum(lr=0.1, beta=0.9), f_circle, grad_circle, init, n_iters=100
    )
    plot_contour_trajectories(
        f_circle,
        {
            "Vanilla GD (lr=0.1)": gd_traj,
            "Momentum (lr=0.1, beta=0.9)": mom_circle_traj,
        },
        "Vanilla GD vs Momentum on f(x, y) = x^2 + y^2",
        os.path.join(output_dir, "gd_vs_momentum_circle.png"),
        linestyles={
            "Vanilla GD (lr=0.1)": "--",
            "Momentum (lr=0.1, beta=0.9)": "-",
        },
    )

    # 4. VanillaGD vs Momentum on elliptical f(x,y) = x^2 + 10y^2
    # At the same lr=0.012, Vanilla GD creeps slowly along the flat x-axis,
    # whereas Momentum (beta=0.9) accumulates velocity along x and converges faster.
    gd_ell_traj, gd_ell_losses = run_optimizer(
        VanillaGD(lr=0.012), f_ellipse, grad_ellipse, init, n_iters=60
    )
    mom_ell_traj, mom_ell_losses = run_optimizer(
        Momentum(lr=0.012, beta=0.9), f_ellipse, grad_ellipse, init, n_iters=60
    )
    plot_contour_trajectories(
        f_ellipse,
        {
            "Vanilla GD (lr=0.012)": gd_ell_traj,
            "Momentum (lr=0.012, beta=0.9)": mom_ell_traj,
        },
        "Vanilla GD vs Momentum on Elliptical Valley f(x, y) = x^2 + 10y^2",
        os.path.join(output_dir, "gd_vs_momentum_ellipse.png"),
        xlim=(-6.0, 6.0),
        ylim=(-6.0, 6.0),
        levels=[1, 5, 15, 30, 60, 100, 150, 220],
        linestyles={
            "Vanilla GD (lr=0.012)": "--",
            "Momentum (lr=0.012, beta=0.9)": "-",
        },
    )

    # 5. Bonus: VanillaGD vs Momentum vs Adam on elliptical f(x,y) = x^2 + 10y^2
    gd_80_traj, gd_80_losses = run_optimizer(
        VanillaGD(lr=0.012), f_ellipse, grad_ellipse, init, n_iters=80
    )
    mom_80_traj, mom_80_losses = run_optimizer(
        Momentum(lr=0.012, beta=0.9), f_ellipse, grad_ellipse, init, n_iters=80
    )
    adam_ell_traj, adam_ell_losses = run_optimizer(
        Adam(lr=0.25), f_ellipse, grad_ellipse, init, n_iters=80
    )
    fig, (ax_c, ax_l) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    ax_c.contour(
        X,
        Y,
        X**2 + 10.0 * Y**2,
        levels=[1, 5, 15, 30, 60, 100, 150, 220],
        cmap="viridis",
        alpha=0.65,
    )
    ax_c.plot(gd_80_traj[:, 0], gd_80_traj[:, 1], "r--o", markersize=3, label="Vanilla GD (lr=0.012)")
    ax_c.plot(mom_80_traj[:, 0], mom_80_traj[:, 1], "b-s", markersize=3, label="Momentum (lr=0.012, beta=0.9)")
    ax_c.plot(adam_ell_traj[:, 0], adam_ell_traj[:, 1], "g-.^", markersize=3.5, label="Adam (lr=0.25)")
    ax_c.scatter([0], [0], color="gold", edgecolor="black", s=90, marker="*", zorder=10)
    ax_c.set_xlim(-6.0, 6.0)
    ax_c.set_ylim(-6.0, 6.0)
    ax_c.set_title("Trajectories on f(x, y) = x^2 + 10y^2")
    ax_c.set_xlabel("x")
    ax_c.set_ylabel("y")
    ax_c.legend(fontsize=8.5)
    ax_c.grid(True, linestyle=":", alpha=0.4)

    ax_l.semilogy(gd_80_losses, "r--", linewidth=1.8, label="Vanilla GD")
    ax_l.semilogy(mom_80_losses, "b-", linewidth=1.8, label="Momentum")
    ax_l.semilogy(adam_ell_losses, "g-.", linewidth=1.8, label="Adam")
    ax_l.set_title("Loss Convergence Speed (Log Scale)")
    ax_l.set_xlabel("Iteration")
    ax_l.set_ylabel("f(x, y)")
    ax_l.legend(fontsize=8.5)
    ax_l.grid(True, linestyle=":", alpha=0.4)

    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "optimizer_comparison_bonus.png"), dpi=150)
    plt.close(fig)

    # 6. Bonus: Newton's Method vs Vanilla GD on quartic valley
    newton = NewtonMethod(lr=1.0)
    newton_traj, newton_losses = newton.optimize(
        f_quartic_valley, grad_quartic_valley, init, n_iters=15
    )
    gd_q_traj, gd_q_losses = run_optimizer(
        VanillaGD(lr=0.04), f_quartic_valley, grad_quartic_valley, init, n_iters=60
    )
    fig, (ax_nc, ax_nl) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    Zq = X**2 + 10.0 * Y**2 + 0.2 * (X**4 + Y**4)
    ax_nc.contour(X, Y, Zq, levels=[1, 5, 20, 60, 150, 300], cmap="viridis", alpha=0.65)
    ax_nc.plot(gd_q_traj[:, 0], gd_q_traj[:, 1], "r--o", markersize=3, label="Vanilla GD (lr=0.04)")
    ax_nc.plot(newton_traj[:, 0], newton_traj[:, 1], "k-D", markersize=4.5, label="Newton's Method")
    ax_nc.scatter([0], [0], color="gold", edgecolor="black", s=90, marker="*", zorder=10)
    ax_nc.set_xlim(-6.0, 6.0)
    ax_nc.set_ylim(-6.0, 6.0)
    ax_nc.set_title("Newton's Method vs Vanilla GD (Quartic Valley)")
    ax_nc.set_xlabel("x")
    ax_nc.set_ylabel("y")
    ax_nc.legend(fontsize=8.5)
    ax_nc.grid(True, linestyle=":", alpha=0.4)

    ax_nl.semilogy(gd_q_losses, "r--", linewidth=1.8, label="Vanilla GD (60 steps)")
    ax_nl.semilogy(newton_losses, "k-o", linewidth=1.8, markersize=4, label=f"Newton ({len(newton_losses)-1} steps)")
    ax_nl.set_title("Quadratic Convergence of Newton's Method")
    ax_nl.set_xlabel("Iteration")
    ax_nl.set_ylabel("f(x, y)")
    ax_nl.legend(fontsize=8.5)
    ax_nl.grid(True, linestyle=":", alpha=0.4)

    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "newton_vs_gd_bonus.png"), dpi=150)
    plt.close(fig)

    return {
        "gd_circle_final": gd_traj[-1],
        "gd_circle_final_norm": float(np.linalg.norm(gd_traj[-1])),
        "gd_circle_final_loss": gd_losses[-1],
        "mom_circle_final": mom_circle_traj[-1],
        "mom_circle_final_norm": float(np.linalg.norm(mom_circle_traj[-1])),
        "div_circle_final_norm": float(np.linalg.norm(traj_div_circle[-1])),
        "div_ellipse_final_norm": float(np.linalg.norm(traj_div_ellipse[-1])),
        "gd_ellipse_final_loss": gd_ell_losses[-1],
        "mom_ellipse_final_loss": mom_ell_losses[-1],
        "adam_ellipse_final_loss": adam_ell_losses[-1],
        "newton_steps": len(newton_losses) - 1,
        "newton_final_loss": newton_losses[-1],
    }
