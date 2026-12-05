"""Unit tests for the OpenCV + NumPy Document Scanner and Bonus features."""

from __future__ import annotations

import os
import tempfile
import unittest

import cv2
import numpy as np

from src.filters import (
    benchmark_gaussian_blur,
    convolve_2d_loops,
    convolve_2d_vectorized,
    gaussian_kernel_2d,
)
from src.geometry import compute_target_dimensions, four_point_transform, order_points
from src.scanner import ScanConfig, export_to_pdf, scan_document


class TestDocumentScanner(unittest.TestCase):
    """Verify core scanner pipeline, pure-NumPy geometry, and bonus features."""

    def test_order_points_pure_numpy_various_rotations(self) -> None:
        base = np.array([[100, 50], [400, 60], [390, 500], [90, 490]], dtype=np.float32)
        shuffled = base[[2, 0, 3, 1]]
        ordered = order_points(shuffled)
        np.testing.assert_allclose(ordered, base)

    def test_aspect_ratio_preservation_and_warp(self) -> None:
        img = np.full((600, 800, 3), 40, dtype=np.uint8)
        # Draw tilted bright A4-like rectangle (width ~250, height ~360)
        pts = np.array([[220, 100], [470, 120], [450, 480], [200, 460]], dtype=np.int32)
        cv2.fillPoly(img, [pts], (245, 245, 245))
        cv2.putText(img, "SCAN TEST", (250, 290), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)

        res = scan_document(img, ScanConfig(blur_ksize=5, canny_low=50, canny_high=150))
        self.assertTrue(res.detected)
        self.assertIsNotNone(res.scanned)
        h, w = res.scanned.shape[:2]
        # Height should be greater than width for portrait document
        self.assertGreater(h, w)

        dims = compute_target_dimensions(order_points(pts))
        self.assertGreater(dims[1], dims[0])

    def test_numpy_gaussian_blur_loop_vs_vectorized(self) -> None:
        rng = np.random.default_rng(42)
        img = rng.integers(0, 256, size=(64, 64), dtype=np.uint8)
        kernel = gaussian_kernel_2d(5, 1.4)
        self.assertAlmostEqual(float(np.sum(kernel)), 1.0, places=12)

        out_l = convolve_2d_loops(img, kernel)
        out_v = convolve_2d_vectorized(img, kernel)
        np.testing.assert_allclose(out_l, out_v, atol=1e-10)

        bench = benchmark_gaussian_blur(img, 5, 1.4)
        self.assertLess(bench["max_abs_diff"], 1e-10)

    def test_pdf_export_bonus(self) -> None:
        img1 = np.full((120, 90), 255, dtype=np.uint8)
        img2 = np.full((120, 90, 3), 200, dtype=np.uint8)
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, "test_scan.pdf")
            export_to_pdf([img1, img2], pdf_path)
            self.assertTrue(os.path.exists(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 100)


if __name__ == "__main__":
    unittest.main()
