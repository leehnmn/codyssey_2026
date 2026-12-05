"""Custom NumPy-only convolution and Gaussian blur filters (Bonus 1).

Implements 2D Gaussian kernel generation and 2D convolution using both
a naive nested-loop implementation and a vectorized NumPy implementation,
along with a speed and accuracy benchmark.
"""

from __future__ import annotations

import time
from typing import Dict

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def gaussian_kernel_2d(kernel_size: int = 5, sigma: float = 1.4) -> np.ndarray:
    """Create a normalized 2D Gaussian filter kernel using NumPy only.

    Mathematical formula:
        G(x, y) = (1 / (2 * pi * sigma^2)) * exp(-(x^2 + y^2) / (2 * sigma^2))

    Args:
        kernel_size: Odd positive integer size of the square kernel.
        sigma: Standard deviation of the Gaussian distribution.

    Returns:
        Normalized 2D float64 kernel of shape (kernel_size, kernel_size).
    """
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError(f"kernel_size must be a positive odd integer, got {kernel_size}.")
    if sigma <= 0:
        raise ValueError(f"sigma must be positive, got {sigma}.")

    radius = kernel_size // 2
    ax = np.arange(-radius, radius + 1, dtype=np.float64)
    xx, yy = np.meshgrid(ax, ax)
    kernel = np.exp(-(xx**2 + yy**2) / (2.0 * sigma**2))
    kernel /= np.sum(kernel)
    return kernel


def convolve_2d_loops(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Apply 2D convolution (cross-correlation for symmetric Gaussian) via nested loops.

    Demonstrates explicitly that convolution computes the dot product between
    the filter kernel and each local image patch.

    Args:
        image: 2D grayscale image array of shape (H, W).
        kernel: 2D square filter kernel of shape (K, K).

    Returns:
        Filtered 2D float64 image of shape (H, W).
    """
    img = np.asarray(image, dtype=np.float64)
    k_h, k_w = kernel.shape
    pad_h, pad_w = k_h // 2, k_w // 2
    padded = np.pad(img, ((pad_h, pad_h), (pad_w, pad_w)), mode="edge")

    out = np.zeros_like(img, dtype=np.float64)
    h, w = img.shape
    for i in range(h):
        for j in range(w):
            patch = padded[i : i + k_h, j : j + k_w]
            out[i, j] = float(np.sum(patch * kernel))
    return out


def convolve_2d_vectorized(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Apply 2D convolution using vectorized NumPy sliding windows (no pixel loops).

    Args:
        image: 2D grayscale image array of shape (H, W).
        kernel: 2D square filter kernel of shape (K, K).

    Returns:
        Filtered 2D float64 image of shape (H, W).
    """
    img = np.asarray(image, dtype=np.float64)
    k_h, k_w = kernel.shape
    pad_h, pad_w = k_h // 2, k_w // 2
    padded = np.pad(img, ((pad_h, pad_h), (pad_w, pad_w)), mode="edge")

    windows = sliding_window_view(padded, (k_h, k_w))
    return np.einsum("ijab,ab->ij", windows, kernel)


def benchmark_gaussian_blur(
    image: np.ndarray, kernel_size: int = 5, sigma: float = 1.4
) -> Dict[str, float]:
    """Compare execution speed and numerical agreement of loop vs vectorized blur.

    Args:
        image: 2D grayscale image array.
        kernel_size: Gaussian kernel size (odd).
        sigma: Gaussian standard deviation.

    Returns:
        Dictionary with loop_time_sec, vec_time_sec, speedup, and max_abs_diff.
    """
    kernel = gaussian_kernel_2d(kernel_size=kernel_size, sigma=sigma)

    t0 = time.perf_counter()
    out_loops = convolve_2d_loops(image, kernel)
    loop_time = time.perf_counter() - t0

    t1 = time.perf_counter()
    out_vec = convolve_2d_vectorized(image, kernel)
    vec_time = time.perf_counter() - t1

    max_diff = float(np.max(np.abs(out_loops - out_vec)))
    speedup = loop_time / max(vec_time, 1e-9)

    return {
        "image_h": float(image.shape[0]),
        "image_w": float(image.shape[1]),
        "kernel_size": float(kernel_size),
        "loop_time_sec": loop_time,
        "vec_time_sec": vec_time,
        "speedup": speedup,
        "max_abs_diff": max_diff,
    }
