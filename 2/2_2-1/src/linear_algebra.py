"""Linear Algebra module: Matrix transformations, Power Iteration, and SVD compression.

Implements geometric visualization of 2D linear transformations (rotation,
scaling, shear) with determinant-area verification, dominant eigenvalue/eigenvector
computation via Power Iteration, and SVD-based image compression/reconstruction.
"""

from __future__ import annotations

import os
from typing import Dict, List, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------------
# 1. Matrix Transformations & Determinant-Area Verification
# ---------------------------------------------------------------------------


def rotation_matrix(theta: float) -> np.ndarray:
    """Create a 2D counter-clockwise rotation matrix R(theta).

    Mathematical formula:
        R(theta) = [[cos(theta), -sin(theta)],
                    [sin(theta),  cos(theta)]]

    Args:
        theta: Rotation angle in radians.

    Returns:
        2x2 NumPy array representing the rotation matrix.
    """
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s], [s, c]], dtype=np.float64)


def scaling_matrix(sx: float, sy: float) -> np.ndarray:
    """Create a 2D scaling matrix S(sx, sy).

    Mathematical formula:
        S(sx, sy) = [[sx,  0],
                     [ 0, sy]]

    Args:
        sx: Horizontal (x-axis) scaling factor.
        sy: Vertical (y-axis) scaling factor.

    Returns:
        2x2 NumPy array representing the scaling matrix.
    """
    return np.array([[sx, 0.0], [0.0, sy]], dtype=np.float64)


def shear_matrix(kx: float, ky: float = 0.0) -> np.ndarray:
    """Create a 2D shear matrix Sh(kx, ky).

    Mathematical formula:
        Sh(kx, ky) = [[ 1, kx],
                      [ky,  1]]

    Args:
        kx: Horizontal shear factor (x' = x + kx * y).
        ky: Vertical shear factor (y' = ky * x + y). Defaults to 0.0.

    Returns:
        2x2 NumPy array representing the shear matrix.
    """
    return np.array([[1.0, kx], [ky, 1.0]], dtype=np.float64)


def generate_unit_circle(num_points: int = 100) -> np.ndarray:
    """Sample points on the 2D unit circle x^2 + y^2 = 1.

    Args:
        num_points: Number of angular sample points along [0, 2*pi].

    Returns:
        Array of shape (2, num_points) with (x, y) coordinates.
    """
    theta = np.linspace(0.0, 2.0 * np.pi, num_points)
    return np.vstack([np.cos(theta), np.sin(theta)])


def generate_grid(
    x_range: Tuple[float, float] = (-1.5, 1.5),
    y_range: Tuple[float, float] = (-1.5, 1.5),
    num_lines: int = 7,
    points_per_line: int = 50,
) -> Tuple[List[np.ndarray], List[np.ndarray]]:
    """Generate 2D grid line segments using np.meshgrid for space-warping plots.

    Args:
        x_range: (min_x, max_x) bounds of the grid.
        y_range: (min_y, max_y) bounds of the grid.
        num_lines: Number of horizontal and vertical grid lines.
        points_per_line: Number of sample points along each line.

    Returns:
        Tuple of (horizontal_lines, vertical_lines), where each list contains
        arrays of shape (2, points_per_line).
    """
    xs = np.linspace(x_range[0], x_range[1], num_lines)
    ys = np.linspace(y_range[0], y_range[1], num_lines)
    fine_x = np.linspace(x_range[0], x_range[1], points_per_line)
    fine_y = np.linspace(y_range[0], y_range[1], points_per_line)

    # Create meshgrid coordinates as required for 2D point grid generation
    grid_x, grid_y = np.meshgrid(xs, fine_y)
    v_lines = [np.vstack([grid_x[:, i], grid_y[:, i]]) for i in range(num_lines)]

    grid_x2, grid_y2 = np.meshgrid(fine_x, ys)
    h_lines = [np.vstack([grid_x2[i, :], grid_y2[i, :]]) for i in range(num_lines)]
    return h_lines, v_lines


def polygon_area(points: np.ndarray) -> float:
    """Compute the area of a closed 2D polygon using the Shoelace formula.

    Mathematical formula:
        Area = 0.5 * |sum_{i=0}^{N-1} (x_i * y_{i+1} - x_{i+1} * y_i)|

    Args:
        points: Array of shape (2, N) containing ordered 2D boundary vertices.

    Returns:
        Non-negative scalar area of the polygon.
    """
    x = points[0]
    y = points[1]
    x_next = np.roll(x, -1)
    y_next = np.roll(y, -1)
    return 0.5 * float(np.abs(np.sum(x * y_next - x_next * y)))


def verify_determinant_area(
    matrix: np.ndarray, circle_points: np.ndarray | None = None
) -> Dict[str, float]:
    """Compare |det(A)| against the transformed-to-original area ratio.

    For any linear map A: R^2 -> R^2, Area(A(S)) / Area(S) = |det(A)|.

    Args:
        matrix: 2x2 transformation matrix A.
        circle_points: Optional (2, N) unit-circle points; generated if None.

    Returns:
        Dictionary containing det_A, abs_det_A, area_before, area_after,
        area_ratio, and rel_error_pct.
    """
    if circle_points is None:
        circle_points = generate_unit_circle(100)

    det_a = float(np.linalg.det(matrix))
    abs_det_a = abs(det_a)
    transformed = matrix @ circle_points

    area_before = polygon_area(circle_points)
    area_after = polygon_area(transformed)
    area_ratio = area_after / area_before
    denom = abs_det_a if abs_det_a > 1e-12 else 1.0
    rel_error_pct = abs(area_ratio - abs_det_a) / denom * 100.0

    return {
        "det_A": det_a,
        "abs_det_A": abs_det_a,
        "area_before": area_before,
        "area_after": area_after,
        "area_ratio": area_ratio,
        "rel_error_pct": rel_error_pct,
    }


def plot_linear_transformation(
    matrix: np.ndarray,
    title: str,
    ax: plt.Axes | None = None,
    save_path: str | None = None,
    show_grid_warp: bool = True,
    num_points: int = 100,
) -> Tuple[plt.Figure, Dict[str, float]]:
    """Plot unit circle and basis vectors before and after applying a 2x2 matrix.

    Args:
        matrix: 2x2 transformation matrix A.
        title: Title for the plot.
        ax: Optional Matplotlib Axes to draw into; creates a new Figure if None.
        save_path: Optional file path to save the Figure as PNG.
        show_grid_warp: Whether to overlay warped background grid lines.
        num_points: Number of sample points along the unit circle.

    Returns:
        Tuple of (Matplotlib Figure, determinant-area verification dictionary).
    """
    created_fig = ax is None
    if created_fig:
        fig, ax = plt.subplots(figsize=(6.5, 6.5))
    else:
        fig = ax.figure

    circle = generate_unit_circle(num_points)
    transformed_circle = matrix @ circle
    stats = verify_determinant_area(matrix, circle)

    if show_grid_warp:
        h_lines, v_lines = generate_grid((-1.5, 1.5), (-1.5, 1.5), num_lines=7)
        for line in h_lines + v_lines:
            ax.plot(line[0], line[1], color="#d0d7de", linewidth=0.7, zorder=1)
            warped = matrix @ line
            ax.plot(
                warped[0],
                warped[1],
                color="#f5b7b1",
                linewidth=0.8,
                linestyle="--",
                alpha=0.75,
                zorder=2,
            )

    # Original and transformed unit circles
    ax.plot(
        circle[0],
        circle[1],
        color="#1f77b4",
        linewidth=2.2,
        label="Original Unit Circle",
        zorder=3,
    )
    ax.fill(circle[0], circle[1], color="#1f77b4", alpha=0.08, zorder=2)

    ax.plot(
        transformed_circle[0],
        transformed_circle[1],
        color="#d62728",
        linewidth=2.4,
        label="Transformed Shape",
        zorder=4,
    )
    ax.fill(
        transformed_circle[0],
        transformed_circle[1],
        color="#d62728",
        alpha=0.14,
        zorder=3,
    )

    # Basis vectors e1, e2 and their images A*e1, A*e2
    e1 = np.array([1.0, 0.0])
    e2 = np.array([0.0, 1.0])
    ae1 = matrix @ e1
    ae2 = matrix @ e2

    ax.quiver(
        0,
        0,
        e1[0],
        e1[1],
        angles="xy",
        scale_units="xy",
        scale=1,
        color="#1f77b4",
        alpha=0.7,
        width=0.012,
        zorder=5,
    )
    ax.quiver(
        0,
        0,
        e2[0],
        e2[1],
        angles="xy",
        scale_units="xy",
        scale=1,
        color="#1f77b4",
        alpha=0.7,
        width=0.012,
        zorder=5,
    )
    ax.quiver(
        0,
        0,
        ae1[0],
        ae1[1],
        angles="xy",
        scale_units="xy",
        scale=1,
        color="#b01717",
        width=0.015,
        zorder=6,
    )
    ax.quiver(
        0,
        0,
        ae2[0],
        ae2[1],
        angles="xy",
        scale_units="xy",
        scale=1,
        color="#b01717",
        width=0.015,
        zorder=6,
    )

    ax.axhline(0, color="#666666", linewidth=0.8)
    ax.axvline(0, color="#666666", linewidth=0.8)
    ax.set_aspect("equal", adjustable="box")

    max_coord = max(2.5, float(np.max(np.abs(transformed_circle))) + 0.5)
    ax.set_xlim(-max_coord, max_coord)
    ax.set_ylim(-max_coord, max_coord)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title(
        f"{title}\n"
        f"det(A)={stats['det_A']:.3f}, Area Ratio={stats['area_ratio']:.3f} "
        f"(Error={stats['rel_error_pct']:.4f}%)",
        fontsize=10.5,
    )
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(True, linestyle=":", alpha=0.4)

    if save_path is not None:
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)

    if created_fig:
        plt.close(fig)
    return fig, stats


def visualize_all_transformations(
    output_dir: str = "outputs",
) -> Dict[str, Dict[str, float]]:
    """Generate individual and combined Figures for Rotation, Scaling, and Shear.

    Args:
        output_dir: Directory where output PNG figures are saved.

    Returns:
        Dictionary mapping transformation names to determinant/area statistics.
    """
    os.makedirs(output_dir, exist_ok=True)
    transforms = {
        "rotation": (
            rotation_matrix(np.pi / 4.0),
            "Rotation R(pi/4)",
            os.path.join(output_dir, "transform_rotation.png"),
        ),
        "scaling": (
            scaling_matrix(2.0, 0.5),
            "Scaling S(2.0, 0.5)",
            os.path.join(output_dir, "transform_scaling.png"),
        ),
        "shear": (
            shear_matrix(1.2, 0.0),
            "Shear Sh(k=1.2)",
            os.path.join(output_dir, "transform_shear.png"),
        ),
    }

    results: Dict[str, Dict[str, float]] = {}
    for key, (mat, label, path) in transforms.items():
        _, stats = plot_linear_transformation(mat, label, save_path=path)
        results[key] = stats

    # Combined 1x3 overview Figure
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.6))
    for ax, (_, (mat, label, _)) in zip(axes, transforms.items()):
        plot_linear_transformation(mat, label, ax=ax, save_path=None)
    fig.suptitle(
        "2D Linear Transformations of Unit Circle & Determinant Area Scaling",
        fontsize=13,
        fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "linear_transforms_overview.png"), dpi=150)
    plt.close(fig)

    return results


# ---------------------------------------------------------------------------
# 2. Power Iteration for Dominant Eigenvalue & Eigenvector
# ---------------------------------------------------------------------------


def power_iteration(
    matrix: np.ndarray,
    num_iters: int = 1000,
    tol: float = 1e-6,
    seed: int = 42,
) -> Tuple[float, np.ndarray, List[float]]:
    """Estimate the dominant eigenvalue and eigenvector using Power Iteration.

    Algorithm:
        1. Initialize unit vector v^(0) (norm = 1).
        2. Iterate:
             w = A @ v^(t)
             v^(t+1) = w / ||w||_2
             lambda^(t+1) = (v^(t+1))^T @ A @ v^(t+1)   (Rayleigh quotient)
        3. Stop when |lambda^(t+1) - lambda^(t)| < tol.

    Note: Does NOT call np.linalg.eig; uses only matrix-vector products.

    Args:
        matrix: Square matrix A of shape (n, n).
        num_iters: Maximum number of iterations.
        tol: Convergence tolerance on successive eigenvalue estimates.
        seed: Random seed for reproducible initialization.

    Returns:
        Tuple (dominant_eigenvalue, dominant_eigenvector, eigenvalue_history).
    """
    A = np.asarray(matrix, dtype=np.float64)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError(f"Expected a square matrix, got shape {A.shape}.")

    rng = np.random.default_rng(seed)
    v = rng.standard_normal(A.shape[0])
    v = v / np.linalg.norm(v)

    eigenvalue = float(v @ A @ v)
    history: List[float] = [eigenvalue]

    for _ in range(num_iters):
        w = A @ v
        norm_w = float(np.linalg.norm(w))
        if norm_w < 1e-15:
            break
        v_next = w / norm_w

        # Keep sign consistent with previous iterate for smooth convergence
        if float(np.dot(v_next, v)) < 0:
            v_next = -v_next

        eig_next = float(v_next @ A @ v_next)
        history.append(eig_next)

        if abs(eig_next - eigenvalue) < tol:
            v = v_next
            eigenvalue = eig_next
            break

        v = v_next
        eigenvalue = eig_next

    # Canonicalize sign so first non-zero component is positive
    for val in v:
        if abs(val) > 1e-12:
            if val < 0:
                v = -v
            break

    return eigenvalue, v, history


def verify_power_iteration(
    matrix: np.ndarray,
    num_iters: int = 1000,
    tol: float = 1e-6,
    save_path: str | None = None,
) -> Dict[str, object]:
    """Compare Power Iteration result against np.linalg.eig (verification only).

    Args:
        matrix: Square matrix A of shape (n, n).
        num_iters: Maximum iterations for Power Iteration.
        tol: Convergence tolerance.
        save_path: Optional path to save the convergence plot.

    Returns:
        Dictionary with computed/reference eigenvalues, eigenvectors,
        relative error percentage, cosine similarity, and iteration count.
    """
    eigval_pi, eigvec_pi, history = power_iteration(
        matrix, num_iters=num_iters, tol=tol
    )

    # np.linalg.eig is strictly used here for verification only
    eigvals, eigvecs = np.linalg.eig(matrix)
    dom_idx = int(np.argmax(np.abs(eigvals)))
    eigval_ref = float(np.real(eigvals[dom_idx]))
    eigvec_ref = np.real(eigvecs[:, dom_idx]).astype(np.float64)
    eigvec_ref = eigvec_ref / np.linalg.norm(eigvec_ref)

    # Align eigenvector sign for comparison
    if float(np.dot(eigvec_pi, eigvec_ref)) < 0:
        eigvec_ref = -eigvec_ref

    denom = abs(eigval_ref) if abs(eigval_ref) > 1e-12 else 1.0
    rel_error_pct = abs(eigval_pi - eigval_ref) / denom * 100.0
    cos_sim = float(np.dot(eigvec_pi, eigvec_ref))

    if save_path is not None:
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        iters = np.arange(len(history))
        ax.plot(
            iters,
            history,
            marker="o",
            markersize=4,
            linewidth=1.8,
            color="#1f77b4",
            label="Power Iteration Estimate",
        )
        ax.axhline(
            eigval_ref,
            color="#d62728",
            linestyle="--",
            linewidth=1.8,
            label=f"np.linalg.eig Reference ({eigval_ref:.4f})",
        )
        ax.set_title("Power Iteration Convergence to Dominant Eigenvalue")
        ax.set_xlabel("Iteration")
        ax.set_ylabel("Eigenvalue Estimate (Rayleigh Quotient)")
        ax.legend()
        ax.grid(True, linestyle=":", alpha=0.5)
        fig.tight_layout()
        fig.savefig(save_path, dpi=150)
        plt.close(fig)

    return {
        "eigval_pi": eigval_pi,
        "eigvec_pi": eigvec_pi,
        "eigval_ref": eigval_ref,
        "eigvec_ref": eigvec_ref,
        "rel_error_pct": rel_error_pct,
        "cosine_similarity": cos_sim,
        "num_iters": len(history) - 1,
    }


# ---------------------------------------------------------------------------
# 3. SVD Image Compression & Reconstruction
# ---------------------------------------------------------------------------


def create_sample_grayscale_image(size: int = 64) -> np.ndarray:
    """Create a deterministic 64x64 (or size x size) structured grayscale image.

    Combines smooth radial gradients, geometric shapes, and fine grid patterns
    so low-rank SVD approximations (k=10, 50, 100) show clear visual differences.

    Args:
        size: Width and height of the square image (<= 64 recommended).

    Returns:
        2D float64 array of shape (size, size) normalized to [0.0, 1.0].
    """
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    cx, cy = size / 2.0, size / 2.0
    r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)

    # Smooth background gradient + concentric wave + sharp geometric blocks
    img = 0.35 * (x / size) + 0.25 * (y / size)
    img += 0.25 * (0.5 + 0.5 * np.cos(0.45 * r))

    # Crisp diagonal stripe & inner rectangle + circle for high-frequency detail
    rect_mask = (
        (x >= int(size * 0.15))
        & (x <= int(size * 0.42))
        & (y >= int(size * 0.15))
        & (y <= int(size * 0.42))
    )
    img[rect_mask] = 0.92

    inner_circle = ((x - size * 0.7) ** 2 + (y - size * 0.32) ** 2) <= (size * 0.16) ** 2
    img[inner_circle] = 0.12

    ring = (r >= size * 0.22) & (r <= size * 0.26)
    img[ring] = 0.95

    checker = ((x // 4 + y // 4) % 2 == 0) & (y >= int(size * 0.65)) & (x <= int(size * 0.5))
    img[checker] = 0.85

    return np.clip(img, 0.0, 1.0)


def svd_compress_reconstruct(
    image: np.ndarray, k: int
) -> Tuple[np.ndarray, Dict[str, float]]:
    """Compress and reconstruct a 2D grayscale image using rank-k SVD.

    Mathematical formula:
        A ≈ A_k = U[:, :k] @ diag(S[:k]) @ Vt[:k, :]
    where A = U @ diag(S) @ Vt is the Singular Value Decomposition.

    Args:
        image: 2D grayscale image array of shape (H, W).
        k: Target rank (number of singular values retained). Note that for an
            H x W matrix, effective rank is k_eff = min(k, min(H, W)).

    Returns:
        Tuple of (reconstructed_image, metrics_dict) where metrics_dict contains
        k_requested, k_effective, compression_ratio, mse, psnr, and energy_ratio.
    """
    img = np.asarray(image, dtype=np.float64)
    if img.ndim != 2:
        raise ValueError(f"Expected 2D grayscale image, got shape {img.shape}.")

    h, w = img.shape
    u, s, vt = np.linalg.svd(img, full_matrices=False)
    k_eff = min(k, len(s))

    reconstructed = (u[:, :k_eff] * s[:k_eff]) @ vt[:k_eff, :]
    reconstructed = np.clip(reconstructed, 0.0, 1.0)

    mse = float(np.mean((img - reconstructed) ** 2))
    psnr = float(10.0 * np.log10(1.0 / mse)) if mse > 1e-15 else float("inf")

    original_params = h * w
    compressed_params = k_eff * (h + w + 1)
    compression_ratio = original_params / compressed_params
    energy_ratio = float(np.sum(s[:k_eff] ** 2) / np.sum(s**2))

    return reconstructed, {
        "k_requested": k,
        "k_effective": k_eff,
        "compression_ratio": compression_ratio,
        "mse": mse,
        "psnr": psnr,
        "energy_ratio": energy_ratio,
    }


def visualize_svd_compression(
    image: np.ndarray | None = None,
    ks: Sequence[int] = (10, 50, 100),
    save_path: str = "outputs/svd_compression.png",
    spectrum_path: str = "outputs/svd_singular_values.png",
) -> Dict[int, Dict[str, float]]:
    """Compare SVD reconstructions at k=10, 50, 100 in a single Figure.

    Args:
        image: Optional 2D grayscale image; creates a 64x64 image if None.
        ks: Sequence of rank values k to evaluate.
        save_path: Output path for the comparison Figure.
        spectrum_path: Output path for the singular value spectrum Figure.

    Returns:
        Dictionary mapping each k in ks to its reconstruction metrics.
    """
    if image is None:
        image = create_sample_grayscale_image(64)

    _, s, _ = np.linalg.svd(image, full_matrices=False)

    num_panels = 1 + len(ks)
    fig, axes = plt.subplots(1, num_panels, figsize=(4.2 * num_panels, 4.5))

    axes[0].imshow(image, cmap="gray", vmin=0.0, vmax=1.0)
    axes[0].set_title(f"Original\n({image.shape[0]}x{image.shape[1]}, rank={len(s)})")
    axes[0].axis("off")

    metrics_by_k: Dict[int, Dict[str, float]] = {}
    for ax, k in zip(axes[1:], ks):
        recon, metrics = svd_compress_reconstruct(image, k)
        metrics_by_k[k] = metrics
        psnr_str = "inf" if np.isinf(metrics["psnr"]) else f"{metrics['psnr']:.1f} dB"
        ax.imshow(recon, cmap="gray", vmin=0.0, vmax=1.0)
        ax.set_title(
            f"k = {k} (eff={metrics['k_effective']})\n"
            f"Energy={metrics['energy_ratio']*100:.1f}%, PSNR={psnr_str}"
        )
        ax.axis("off")

    fig.suptitle(
        "SVD Image Compression & Reconstruction Comparison",
        fontsize=13,
        fontweight="bold",
    )
    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.90])
    fig.savefig(save_path, dpi=150)
    plt.close(fig)

    # Plot singular value decay and cumulative energy
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    idx = np.arange(1, len(s) + 1)
    ax1.semilogy(idx, s, color="#1f77b4", linewidth=2)
    ax1.set_title("Singular Values (Log Scale)")
    ax1.set_xlabel("Component Index i")
    ax1.set_ylabel("Singular Value sigma_i")
    ax1.grid(True, linestyle=":", alpha=0.5)

    cum_energy = np.cumsum(s**2) / np.sum(s**2) * 100.0
    ax2.plot(idx, cum_energy, color="#2ca02c", linewidth=2)
    for k in ks:
        k_eff = min(k, len(s))
        ax2.axvline(k_eff, linestyle="--", alpha=0.7, label=f"k={k} (eff={k_eff})")
    ax2.set_title("Cumulative Energy Retained (%)")
    ax2.set_xlabel("Number of Singular Values k")
    ax2.set_ylabel("Energy (%)")
    ax2.set_ylim(0, 105)
    ax2.legend()
    ax2.grid(True, linestyle=":", alpha=0.5)

    fig2.tight_layout()
    fig2.savefig(spectrum_path, dpi=150)
    plt.close(fig2)

    return metrics_by_k
