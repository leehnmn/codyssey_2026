"""Quantitative evaluation, parameter dilemma sweep, and bonus benchmarks."""

from __future__ import annotations

import glob
import os
from typing import Dict, List, Tuple

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.eda import get_image_metadata, run_eda
from src.filters import benchmark_gaussian_blur
from src.scanner import (
    ScanConfig,
    create_pipeline_strip,
    export_to_pdf,
    load_image_unicode,
    save_image_unicode,
    scan_document,
)


def evaluate_baseline(
    data_dir: str = "data",
    output_dir: str = "outputs",
    config: ScanConfig | None = None,
) -> List[Dict[str, object]]:
    """Run the scanner across all 20 images and save strips, scans, and grids.

    Args:
        data_dir: Directory containing the 20 test PNGs.
        output_dir: Output directory for strips, scans, and summary grids.
        config: Optional ScanConfig; uses baseline (blur=5, Canny 50/150) if None.

    Returns:
        List of per-image evaluation result dicts.
    """
    cfg = config or ScanConfig(blur_ksize=5, canny_low=50, canny_high=150)
    strips_dir = os.path.join(output_dir, "eval_strips")
    scans_dir = os.path.join(output_dir, "eval_scans")
    os.makedirs(strips_dir, exist_ok=True)
    os.makedirs(scans_dir, exist_ok=True)

    paths = sorted(glob.glob(os.path.join(data_dir, "*.png")))
    results: List[Dict[str, object]] = []
    pdf_pages: List[np.ndarray] = []

    contour_thumbs: List[Tuple[str, np.ndarray]] = []
    scan_thumbs: List[Tuple[str, Optional[np.ndarray]]] = []

    for path in paths:
        fname = os.path.basename(path)
        meta = get_image_metadata(fname)
        img = load_image_unicode(path)
        res = scan_document(img, cfg)

        strip = create_pipeline_strip(res, panel_height=260)
        save_image_unicode(os.path.join(strips_dir, f"strip_{fname}"), strip)

        aspect_ratio = None
        if res.scanned is not None:
            save_image_unicode(os.path.join(scans_dir, f"scanned_{fname}"), res.scanned)
            pdf_pages.append(res.scanned)
            sh, sw = res.scanned.shape[:2]
            aspect_ratio = float(sw) / float(sh)

        results.append(
            {
                "filename": fname,
                "category": meta["category"],
                "label": meta["label"],
                "difficulty": meta["difficulty"],
                "detected": res.detected,
                "area_ratio": res.area_ratio,
                "output_aspect_ratio": aspect_ratio,
                "notes": meta["notes"],
            }
        )
        contour_thumbs.append((fname[:2], res.contour_vis))
        scan_thumbs.append((fname[:2], res.scanned))

    if pdf_pages:
        export_to_pdf(pdf_pages, os.path.join(output_dir, "scanned_documents_collection.pdf"))

    # Save 4x5 visual inspection grid of Contours and Scanned Results
    for title, items, out_name in [
        ("Baseline Contour Detection Across 20 Test Images", contour_thumbs, "eval_contours_grid_20.png"),
        ("Baseline Scanned Results Across 20 Test Images", scan_thumbs, "eval_scans_grid_20.png"),
    ]:
        fig, axes = plt.subplots(4, 5, figsize=(20, 15))
        for ax, (tag, thumb), rec in zip(axes.flat, items, results):
            if thumb is None:
                ax.text(0.5, 0.5, "NOT DETECTED", ha="center", va="center", color="red", fontsize=12, fontweight="bold")
                ax.set_facecolor("#f3f3f3")
            else:
                if thumb.ndim == 2:
                    ax.imshow(thumb, cmap="gray")
                else:
                    ax.imshow(cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB))
            status = f"det ({rec['area_ratio']*100:.0f}%)" if rec["detected"] else "MISS"
            ax.set_title(f"#{tag} [{rec['category']}] {status}", fontsize=9)
            ax.set_xticks([])
            ax.set_yticks([])
        fig.suptitle(title, fontsize=14, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.97])
        fig.savefig(os.path.join(output_dir, out_name), dpi=120)
        plt.close(fig)

    return results


def run_parameter_dilemma_experiment(
    data_dir: str = "data", output_dir: str = "outputs"
) -> Dict[str, object]:
    """Demonstrate the parameter dilemma across diverse test images.

    Tests multiple (blur_ksize, canny_low, canny_high) configurations across all
    20 images and highlights pairs where Image A's best parameters fail on Image B.
    """
    configs = [
        ("Sensitive (B3, 20/60)", ScanConfig(blur_ksize=3, canny_low=20, canny_high=60)),
        ("Default (B5, 50/150)", ScanConfig(blur_ksize=5, canny_low=50, canny_high=150)),
        ("Strict (B7, 80/200)", ScanConfig(blur_ksize=7, canny_low=80, canny_high=200)),
        ("HeavyBlur (B11, 40/120)", ScanConfig(blur_ksize=11, canny_low=40, canny_high=120)),
        ("MorphClose (B5, 50/150+C)", ScanConfig(blur_ksize=5, canny_low=50, canny_high=150, use_morph_close=True)),
    ]
    paths = sorted(glob.glob(os.path.join(data_dir, "*.png")))

    matrix = np.zeros((len(paths), len(configs)), dtype=np.float64)
    labels_y = [
        f"#{os.path.basename(p)[:2]} ({get_image_metadata(p)['label']})"
        for p in paths
    ]
    labels_x = [name for name, _ in configs]

    for i, path in enumerate(paths):
        img = load_image_unicode(path)
        for j, (_, cfg) in enumerate(configs):
            res = scan_document(img, cfg)
            matrix[i, j] = res.area_ratio if res.detected else 0.0

    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.imshow(matrix > 0, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(np.arange(len(labels_x)))
    ax.set_xticklabels(labels_x, rotation=20, ha="right", fontsize=9)
    ax.set_yticks(np.arange(len(labels_y)))
    ax.set_yticklabels(labels_y, fontsize=8.5)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            txt = f"{val*100:.0f}%" if val > 0 else "FAIL"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8, color="black")

    ax.set_title("Parameter Sensitivity Matrix Across 20 Images (Detected Quad Area % vs FAIL)")
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "parameter_dilemma_heatmap.png"), dpi=140)
    plt.close(fig)

    # Also save contour comparison grids for Sensitive and MorphClose configs
    for tag, cfg_tune in [
        ("sensitive", configs[0][1]),
        ("morph", configs[4][1]),
    ]:
        fig_g, axes_g = plt.subplots(4, 5, figsize=(20, 15))
        for ax_g, path in zip(axes_g.flat, paths):
            fname = os.path.basename(path)
            meta = get_image_metadata(fname)
            res = scan_document(load_image_unicode(path), cfg_tune)
            ax_g.imshow(cv2.cvtColor(res.contour_vis, cv2.COLOR_BGR2RGB))
            status = f"det ({res.area_ratio*100:.0f}%)" if res.detected else "MISS"
            ax_g.set_title(f"#{fname[:2]} [{meta['category']}] {status}", fontsize=9)
            ax_g.set_xticks([])
            ax_g.set_yticks([])
        fig_g.suptitle(f"Contour Detection Grid ({tag})", fontsize=14, fontweight="bold")
        fig_g.tight_layout(rect=[0, 0, 1, 0.97])
        fig_g.savefig(os.path.join(output_dir, f"eval_contours_{tag}_20.png"), dpi=110)
        plt.close(fig_g)

    return {
        "configs": labels_x,
        "detection_counts": [int(np.sum(matrix[:, j] > 0)) for j in range(len(configs))],
        "matrix": matrix,
    }


def run_bonus_convolution_benchmark(
    data_dir: str = "data", output_dir: str = "outputs"
) -> Dict[str, float]:
    """Benchmark NumPy-only Gaussian Blur (loop vs vectorized) and plot comparison."""
    paths = sorted(glob.glob(os.path.join(data_dir, "*.png")))
    sample = load_image_unicode(paths[5])  # #06 clean document
    gray_small = cv2.cvtColor(
        cv2.resize(sample, (240, 320), interpolation=cv2.INTER_AREA),
        cv2.COLOR_BGR2GRAY,
    )
    stats = benchmark_gaussian_blur(gray_small, kernel_size=5, sigma=1.4)

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    methods = ["Nested Loops\n(Python for)", "Vectorized NumPy\n(sliding_window + einsum)"]
    times = [stats["loop_time_sec"], stats["vec_time_sec"]]
    bars = ax.bar(methods, times, color=["#d62728", "#1f77b4"], width=0.5)
    for bar, t in zip(bars, times):
        ax.text(bar.get_x() + bar.get_width() / 2, t + max(times) * 0.02, f"{t:.4f}s", ha="center", fontsize=10)
    ax.set_title(
        f"NumPy Gaussian Blur (5x5 on 320x240): {stats['speedup']:.1f}x Speedup\n"
        f"(Max Numerical Diff = {stats['max_abs_diff']:.2e})"
    )
    ax.set_ylabel("Execution Time (seconds)")
    ax.set_ylim(0, max(times) * 1.18)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "bonus_convolution_benchmark.png"), dpi=150)
    plt.close(fig)
    return stats


def main() -> None:
    """Run full EDA, baseline evaluation, parameter dilemma sweep, and bonus benchmarks."""
    eda_records = run_eda()
    eval_results = evaluate_baseline()
    dilemma = run_parameter_dilemma_experiment()
    conv_stats = run_bonus_convolution_benchmark()

    print("=== EDA Summary (Easy vs Hard) ===")
    easy_means = [r["mean_brightness"] for r in eda_records if r["difficulty"] == "Easy"]
    hard_means = [r["mean_brightness"] for r in eda_records if r["difficulty"] == "Hard"]
    print(f"  Easy mean brightness avg: {np.mean(easy_means):.1f}")
    print(f"  Hard mean brightness avg: {np.mean(hard_means):.1f}")

    print("\n=== Baseline Detection Summary (Before Visual Inspection) ===")
    for r in eval_results:
        print(
            f"  {r['filename'][:28]:28s} | {r['category']:12s} | "
            f"detected={str(r['detected']):5s} | area={r['area_ratio']*100:5.1f}%"
        )

    print("\n=== Parameter Sweep Detection Counts ===")
    for name, cnt in zip(dilemma["configs"], dilemma["detection_counts"]):
        print(f"  {name:26s}: {cnt}/20 detected")

    print("\n=== Bonus 1: NumPy Gaussian Blur Benchmark ===")
    print(
        f"  Loop={conv_stats['loop_time_sec']:.4f}s, "
        f"Vec={conv_stats['vec_time_sec']:.4f}s, "
        f"Speedup={conv_stats['speedup']:.1f}x, "
        f"MaxDiff={conv_stats['max_abs_diff']:.2e}"
    )


if __name__ == "__main__":
    main()
