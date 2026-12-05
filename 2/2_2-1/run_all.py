"""Main entry point to run all math experiments, verify tolerances, and save PNGs."""

from __future__ import annotations

import os
import numpy as np

from src.linear_algebra import (
    visualize_all_transformations,
    verify_power_iteration,
    visualize_svd_compression,
)
from src.calculus import (
    verify_numerical_diff,
    visualize_gradient_contours,
)
from src.optimizer import run_all_optimizer_experiments
from src.probability_info import visualize_distributions


def main() -> None:
    """Execute all modules with fixed random seed (42) and print verification summaries."""
    np.random.seed(42)
    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)

    print("=== 1. Linear Algebra: Matrix Transformations & Determinant Check ===")
    tf_stats = visualize_all_transformations(output_dir=output_dir)
    for name, stats in tf_stats.items():
        assert stats["rel_error_pct"] < 1.0, f"{name} area error >= 1%: {stats}"
        print(
            f"  [{name:8s}] det(A)={stats['det_A']:.4f}, "
            f"area_ratio={stats['area_ratio']:.4f}, error={stats['rel_error_pct']:.6f}% (< 1%)"
        )

    print("\n=== 2. Linear Algebra: Power Iteration vs np.linalg.eig ===")
    A_sym = np.array([[4.0, 1.0], [1.0, 3.0]], dtype=np.float64)
    pi_stats = verify_power_iteration(
        A_sym,
        num_iters=1000,
        tol=1e-8,
        save_path=os.path.join(output_dir, "power_iteration_convergence.png"),
    )
    assert pi_stats["rel_error_pct"] < 5.0
    print(
        f"  Power Iteration ({pi_stats['num_iters']} iters): "
        f"lambda={pi_stats['eigval_pi']:.4f}, v={np.round(pi_stats['eigvec_pi'], 4)}"
    )
    print(
        f"  np.linalg.eig reference: "
        f"lambda={pi_stats['eigval_ref']:.4f}, v={np.round(pi_stats['eigvec_ref'], 4)}"
    )
    print(f"  Relative Error = {pi_stats['rel_error_pct']:.6f}% (< 5%)")

    print("\n=== 3. Linear Algebra: SVD Image Compression (64x64) ===")
    svd_stats = visualize_svd_compression(
        ks=(10, 50, 100),
        save_path=os.path.join(output_dir, "svd_compression.png"),
        spectrum_path=os.path.join(output_dir, "svd_singular_values.png"),
    )
    for k, m in svd_stats.items():
        print(
            f"  k={k:3d} (eff={m['k_effective']:2d}): "
            f"energy={m['energy_ratio']*100:.2f}%, MSE={m['mse']:.6f}, PSNR={m['psnr']:.2f} dB"
        )

    print("\n=== 4. Calculus: Numerical Diff & Gradient Contours ===")
    diff_stats = verify_numerical_diff(x=3.0)
    assert diff_stats["abs_error"] < 1e-4
    grad_stats = visualize_gradient_contours(
        save_path=os.path.join(output_dir, "gradient_visualization.png")
    )
    print(
        f"  f(x)=x^2 at x=3: numerical={diff_stats['numerical_value']:.6f}, "
        f"analytical={diff_stats['analytical_value']:.6f}, error={diff_stats['abs_error']:.2e} (< 1e-4)"
    )
    print(
        f"  Contour-Gradient max |unit_grad . tangent| = {grad_stats['max_unit_dot_product']:.2e}"
    )

    print("\n=== 5. Optimization: VanillaGD, Momentum, Adam & Newton ===")
    opt_stats = run_all_optimizer_experiments(output_dir=output_dir)
    assert opt_stats["gd_circle_final_norm"] < 0.1
    assert opt_stats["div_circle_final_norm"] > 10.0
    assert opt_stats["div_ellipse_final_norm"] > 10.0
    print(
        f"  VanillaGD (lr=0.1, 100 steps) final={np.round(opt_stats['gd_circle_final'], 6)}, "
        f"radius={opt_stats['gd_circle_final_norm']:.2e} (< 0.1)"
    )
    print(
        f"  Momentum  (lr=0.1, 100 steps) final={np.round(opt_stats['mom_circle_final'], 6)}, "
        f"radius={opt_stats['mom_circle_final_norm']:.2e}"
    )
    print(
        f"  Ellipse final loss -> GD: {opt_stats['gd_ellipse_final_loss']:.4f}, "
        f"Momentum: {opt_stats['mom_ellipse_final_loss']:.6f}, "
        f"Adam: {opt_stats['adam_ellipse_final_loss']:.6f}"
    )
    print(
        f"  Newton's Method (quartic valley): converged in {opt_stats['newton_steps']} steps, "
        f"final loss={opt_stats['newton_final_loss']:.2e}"
    )

    print("\n=== 6. Probability & Information Theory ===")
    prob_stats = visualize_distributions(output_dir=output_dir)
    assert prob_stats["softmax_sum_diff"] < 1e-6
    assert prob_stats["kl_identity_diff"] < 1e-10
    print(f"  Softmax |sum - 1.0| = {prob_stats['softmax_sum_diff']:.2e} (< 1e-6)")
    print(f"  H(P,Q) - (H(P) + D_KL) = {prob_stats['kl_identity_diff']:.2e}")
    print("\nAll experiments and verifications completed successfully.")


if __name__ == "__main__":
    main()
