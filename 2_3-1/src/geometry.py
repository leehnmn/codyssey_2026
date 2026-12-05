"""Geometric utilities for document corner ordering and perspective transform.

Implements pure-NumPy 4-point ordering (without scipy.spatial or shapely),
automatic aspect-ratio dimension calculation (Bonus 2), and 4-point perspective
warping using OpenCV.
"""

from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np


def order_points(pts: np.ndarray) -> np.ndarray:
    """Order 4 corner coordinates as [top-left, top-right, bottom-right, bottom-left].

    Implemented strictly with pure NumPy geometric properties (no external
    geometry libraries):
        - Top-Left (TL): smallest sum (x + y)
        - Bottom-Right (BR): largest sum (x + y)
        - Top-Right (TR): smallest difference (y - x)
        - Bottom-Left (BL): largest difference (y - x)

    Args:
        pts: Array of shape (4, 2) or (4, 1, 2) containing 2D corner points.

    Returns:
        Ordered float32 array of shape (4, 2): [TL, TR, BR, BL].
    """
    pts_arr = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    rect = np.zeros((4, 2), dtype=np.float32)

    coord_sum = pts_arr.sum(axis=1)
    rect[0] = pts_arr[int(np.argmin(coord_sum))]  # Top-Left
    rect[2] = pts_arr[int(np.argmax(coord_sum))]  # Bottom-Right

    # np.diff computes (y - x) along axis=1 for [x, y] pairs
    coord_diff = np.diff(pts_arr, axis=1).ravel()
    rect[1] = pts_arr[int(np.argmin(coord_diff))]  # Top-Right
    rect[3] = pts_arr[int(np.argmax(coord_diff))]  # Bottom-Left
    return rect


def compute_target_dimensions(ordered_pts: np.ndarray) -> Tuple[int, int]:
    """Automatically compute output width and height preserving aspect ratio.

    Bonus 2 (Aspect-Ratio Auto-Correction):
        Computes Euclidean lengths of top/bottom edges and left/right edges so
        that the warped document is not squashed into an arbitrary fixed ratio.

    Args:
        ordered_pts: Ordered corners of shape (4, 2) as [TL, TR, BR, BL].

    Returns:
        Tuple (max_width, max_height) as positive integers.
    """
    tl, tr, br, bl = ordered_pts

    width_bottom = float(np.linalg.norm(br - bl))
    width_top = float(np.linalg.norm(tr - tl))
    max_width = max(int(round(max(width_bottom, width_top))), 1)

    height_right = float(np.linalg.norm(tr - br))
    height_left = float(np.linalg.norm(tl - bl))
    max_height = max(int(round(max(height_right, height_left))), 1)

    return max_width, max_height


def four_point_transform(
    image: np.ndarray, pts: np.ndarray
) -> Tuple[np.ndarray, np.ndarray, Tuple[int, int]]:
    """Warp a quadrilateral document region into a front-facing rectangle.

    Args:
        image: Input BGR or grayscale image of shape (H, W, C) or (H, W).
        pts: 4 corner coordinates of shape (4, 2) or (4, 1, 2).

    Returns:
        Tuple of (warped_image, ordered_pts, (target_width, target_height)).
    """
    rect = order_points(pts)
    max_width, max_height = compute_target_dimensions(rect)

    dst = np.array(
        [
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1],
        ],
        dtype=np.float32,
    )

    homography = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, homography, (max_width, max_height))
    return warped, rect, (max_width, max_height)
