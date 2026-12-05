"""Unit tests verifying all mathematical requirements and tolerances."""

from __future__ import annotations

import os
import tempfile
import unittest

import numpy as np

from src.linear_algebra import (
    rotation_matrix,
    scaling_matrix,
    shear_matrix,
    verify_determinant_area,
    verify_power_iteration,
    create_sample_grayscale_image,
    svd_compress_reconstruct,
)
from src.calculus import (
    numerical_diff,
    numerical_gradient,
    verify_numerical_diff,
    quadratic_bowl,
)
from src.optimizer import (
    VanillaGD,
    Momentum,
    Adam,
    NewtonMethod,
    f_circle,
    grad_circle,
    f_ellipse,
    grad_ellipse,
    f_quartic_valley,
    grad_quartic_valley,
    run_optimizer,
)
from src.probability_info import (
    normal_pdf,
    bernoulli_pmf,
    softmax,
    entropy,
    cross_entropy,
    kl_divergence,
)


class TestAIMathFoundations(unittest.TestCase):
    """Comprehensive verification suite for all mission requirements."""

    def setUp(self) -> None:
        np.random.seed(42)

    def test_determinant_matches_area_ratio_within_1pct(self) -> None:
        for mat in [
            rotation_matrix(np.pi / 4),
            scaling_matrix(2.0, 0.5),
            shear_matrix(1.2, 0.0),
        ]:
            stats = verify_determinant_area(mat)
            self.assertLess(stats["rel_error_pct"], 1.0)

    def test_power_iteration_within_5pct_of_eig(self) -> None:
        A = np.array([[4.0, 1.0], [1.0, 3.0]], dtype=np.float64)
        stats = verify_power_iteration(A, num_iters=1000, tol=1e-6)
        self.assertLess(stats["rel_error_pct"], 5.0)
        self.assertGreater(stats["cosine_similarity"], 0.999)

    def test_svd_compression_reconstruction_monotonic(self) -> None:
        img = create_sample_grayscale_image(64)
        self.assertEqual(img.shape, (64, 64))
        _, m10 = svd_compress_reconstruct(img, 10)
        _, m50 = svd_compress_reconstruct(img, 50)
        _, m100 = svd_compress_reconstruct(img, 100)
        self.assertGreater(m10["mse"], m50["mse"])
        self.assertGreater(m50["mse"], m100["mse"])
        self.assertLess(m100["mse"], 1e-12)

    def test_numerical_diff_and_gradient_orthogonality(self) -> None:
        diff_res = verify_numerical_diff(3.0)
        self.assertLess(diff_res["abs_error"], 1e-4)

        pt = np.array([1.5, -2.0])
        grad = numerical_gradient(quadratic_bowl, pt)
        np.testing.assert_allclose(grad, np.array([3.0, -4.0]), atol=1e-7)

    def test_vanilla_gd_convergence_and_divergence(self) -> None:
        init = np.array([5.0, 5.0])
        traj, _ = run_optimizer(VanillaGD(lr=0.1), f_circle, grad_circle, init, n_iters=100)
        self.assertLess(np.linalg.norm(traj[-1]), 0.1)

        div_traj, _ = run_optimizer(
            VanillaGD(lr=1.2), f_circle, grad_circle, np.array([0.5, 0.5]), n_iters=10
        )
        self.assertGreater(np.linalg.norm(div_traj[-1]), 10.0)

        div_ell, _ = run_optimizer(
            VanillaGD(lr=0.5), f_ellipse, grad_ellipse, np.array([2.0, 0.2]), n_iters=5
        )
        self.assertGreater(np.linalg.norm(div_ell[-1]), 10.0)

    def test_momentum_adam_and_newton(self) -> None:
        init = np.array([5.0, 5.0])
        gd_traj, gd_losses = run_optimizer(
            VanillaGD(lr=0.012), f_ellipse, grad_ellipse, init, n_iters=60
        )
        mom_traj, mom_losses = run_optimizer(
            Momentum(lr=0.012, beta=0.9), f_ellipse, grad_ellipse, init, n_iters=60
        )
        adam_traj, adam_losses = run_optimizer(
            Adam(lr=0.25), f_ellipse, grad_ellipse, init, n_iters=80
        )
        self.assertLess(mom_losses[-1], gd_losses[-1])
        self.assertLess(adam_losses[-1], 1e-2)
        self.assertLess(np.linalg.norm(mom_traj[-1]), np.linalg.norm(gd_traj[-1]))

        newton_traj, newton_losses = NewtonMethod(lr=1.0).optimize(
            f_quartic_valley, grad_quartic_valley, init, n_iters=15
        )
        self.assertLess(newton_losses[-1], 1e-10)
        self.assertLess(np.linalg.norm(newton_traj[-1]), 1e-5)

    def test_softmax_and_information_theory(self) -> None:
        for z in [np.array([1.0, 2.0, 3.0]), np.array([1000.0, 1002.0, 998.0])]:
            p = softmax(z)
            self.assertLess(abs(float(np.sum(p)) - 1.0), 1e-6)

        p = np.array([0.7, 0.2, 0.1])
        q = np.array([0.5, 0.3, 0.2])
        self.assertAlmostEqual(cross_entropy(p, q), entropy(p) + kl_divergence(p, q), places=10)
        self.assertGreaterEqual(kl_divergence(p, q), 0.0)
        self.assertAlmostEqual(kl_divergence(p, p), 0.0, places=10)

        self.assertAlmostEqual(float(np.sum(bernoulli_pmf(np.array([0, 1]), 0.3))), 1.0)
        self.assertGreater(float(normal_pdf(np.array([2.0]), 2.0, 0.5)[0]), float(normal_pdf(np.array([0.0]), 0.0, 1.0)[0]))


if __name__ == "__main__":
    unittest.main()
