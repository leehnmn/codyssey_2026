"""Exploratory Data Analysis (EDA) for the 20 document test images.

Computes per-image grayscale brightness histograms, contrast metrics, and
edge-density statistics across Easy vs Hard cases and the 4 shooting conditions.
"""

from __future__ import annotations

import glob
import os
from typing import Dict, List

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.scanner import load_image_unicode

# Ground-truth condition mapping for the 20 standard cv19 test images
IMAGE_CONDITIONS: Dict[str, Dict[str, str]] = {
    "01_": {"category": "complex_bg", "label": "Complex Background", "difficulty": "Hard", "notes": "8-panel multi-document collage"},
    "02_": {"category": "tilted_45", "label": "Tilted >=45 deg", "difficulty": "Hard", "notes": "Glossy table specular reflection + strong perspective tilt"},
    "03_": {"category": "complex_bg", "label": "Complex Background", "difficulty": "Hard", "notes": "Crumpled form surrounded by pens, ruler, stationery"},
    "04_": {"category": "complex_bg", "label": "Complex Background", "difficulty": "Hard", "notes": "Desk with notebook, pen, and laptop edge"},
    "05_": {"category": "shadow", "label": "Shadow / Uneven Light", "difficulty": "Hard", "notes": "Crumpled paper with heavy fold shadows"},
    "06_": {"category": "simple_front", "label": "Simple BG + Front", "difficulty": "Easy", "notes": "Clean service application on uniform grey background"},
    "07_": {"category": "complex_bg", "label": "Complex Background", "difficulty": "Hard", "notes": "Receipt on wood-grain desk with pen, notepad, cup"},
    "08_": {"category": "shadow", "label": "Shadow / Uneven Light", "difficulty": "Hard", "notes": "Cast shadow across receipt on textured marble"},
    "09_": {"category": "shadow", "label": "Shadow / Uneven Light", "difficulty": "Hard", "notes": "Diagonal cast shadow across angled receipt"},
    "10_": {"category": "tilted_45", "label": "Tilted >=45 deg", "difficulty": "Hard", "notes": "Tilted medical form with clip on dark surface"},
    "11_": {"category": "complex_bg", "label": "Complex Background", "difficulty": "Hard", "notes": "Blue pen occluding document edge/interior + keyboard"},
    "12_": {"category": "simple_front", "label": "Simple BG + Front", "difficulty": "Easy", "notes": "Clean scanner test page on bright uniform background"},
    "13_": {"category": "simple_front", "label": "Simple BG + Front", "difficulty": "Easy", "notes": "Flat-lay receipt on uniform warm desk"},
    "14_": {"category": "shadow", "label": "Shadow / Uneven Light", "difficulty": "Hard", "notes": "Low-light dark scene (mean ~113) with diagonal shadow"},
    "15_": {"category": "tilted_45", "label": "Tilted >=45 deg", "difficulty": "Hard", "notes": "Extreme 3D perspective angle business card on dark wood"},
    "16_": {"category": "tilted_45", "label": "Tilted >=45 deg", "difficulty": "Hard", "notes": "Tilted shipping waybill on high-contrast patterned mat"},
    "17_": {"category": "tilted_45", "label": "Tilted >=45 deg", "difficulty": "Hard", "notes": "Strongly angled (~45 deg) form on wooden desk"},
    "18_": {"category": "simple_front", "label": "Simple BG + Front", "difficulty": "Easy", "notes": "White form on pure white background (low border contrast)"},
    "19_": {"category": "shadow", "label": "Shadow / Uneven Light", "difficulty": "Hard", "notes": "Uneven illumination + dark binder clip at corner"},
    "20_": {"category": "simple_front", "label": "Simple BG + Front", "difficulty": "Easy", "notes": "Uniform beige background, front-facing certificate"},
}


def get_image_metadata(filename: str) -> Dict[str, str]:
    """Lookup shooting condition metadata by filename prefix."""
    base = os.path.basename(filename)
    for prefix, meta in IMAGE_CONDITIONS.items():
        if base.startswith(prefix):
            return meta
    return {"category": "unknown", "label": "Unknown", "difficulty": "Unknown", "notes": ""}


def run_eda(data_dir: str = "data", output_dir: str = "outputs") -> List[Dict[str, object]]:
    """Compute brightness/histogram statistics and save Easy vs Hard EDA figures.

    Args:
        data_dir: Folder containing the 20 test PNG images.
        output_dir: Folder where EDA figures will be saved.

    Returns:
        List of per-image EDA statistic dictionaries.
    """
    os.makedirs(output_dir, exist_ok=True)
    paths = sorted(glob.glob(os.path.join(data_dir, "*.png")))
    if not paths:
        raise FileNotFoundError(f"No PNG images found in {data_dir}")

    records: List[Dict[str, object]] = []
    easy_hists: List[np.ndarray] = []
    hard_hists: List[np.ndarray] = []
    dark_hists: List[np.ndarray] = []

    bins = np.arange(257)
    for path in paths:
        img = load_image_unicode(path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        meta = get_image_metadata(path)

        hist, _ = np.histogram(gray.ravel(), bins=bins, density=True)
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        grad_mag = np.sqrt(sobel_x**2 + sobel_y**2)

        rec = {
            "filename": os.path.basename(path),
            "category": meta["category"],
            "label": meta["label"],
            "difficulty": meta["difficulty"],
            "notes": meta["notes"],
            "height": int(img.shape[0]),
            "width": int(img.shape[1]),
            "mean_brightness": float(np.mean(gray)),
            "std_brightness": float(np.std(gray)),
            "dark_ratio": float(np.mean(gray < 80)),
            "bright_ratio": float(np.mean(gray > 200)),
            "mean_grad_mag": float(np.mean(grad_mag)),
        }
        records.append(rec)

        if meta["difficulty"] == "Easy":
            easy_hists.append(hist)
        else:
            hard_hists.append(hist)
        if rec["mean_brightness"] < 130:
            dark_hists.append(hist)

    # 1. Plot Easy vs Hard vs Dark pixel intensity histograms
    x_vals = np.arange(256)
    avg_easy = np.mean(easy_hists, axis=0)
    avg_hard = np.mean(hard_hists, axis=0)
    avg_dark = np.mean(dark_hists, axis=0) if dark_hists else avg_hard

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 4.8))
    ax1.plot(x_vals, avg_easy, color="#1f77b4", linewidth=2.0, label="Easy Cases (n=5)")
    ax1.fill_between(x_vals, avg_easy, color="#1f77b4", alpha=0.16)
    ax1.plot(x_vals, avg_hard, color="#d62728", linewidth=2.0, label="Hard Cases (n=15)")
    ax1.fill_between(x_vals, avg_hard, color="#d62728", alpha=0.12)
    ax1.plot(x_vals, avg_dark, color="#2ca02c", linewidth=1.8, linestyle="--", label="Dark / Shadow Subset (mean < 130)")
    ax1.set_title("Grayscale Pixel Intensity Distribution: Easy vs Hard Cases")
    ax1.set_xlabel("Pixel Intensity (0=Black, 255=White)")
    ax1.set_ylabel("Probability Density")
    ax1.set_xlim(0, 255)
    ax1.legend(fontsize=8.5)
    ax1.grid(True, linestyle=":", alpha=0.5)

    # Representative single-image comparison: #06 (Easy) vs #14 (Dark Shadow) vs #15 (Dark Wood Tilted)
    rep_files = [
        ("06_깔끔한 서비스 이용 신청서-1.png", "#1f77b4", "Easy (#06, mean=195)"),
        ("14_코디세이 동료평가 운영 안내문-3.png", "#d62728", "Dark Shadow (#14, mean=113)"),
        ("15_코디세이 랩 홍길동 명함-3.png", "#9467bd", "Dark Wood Tilted (#15, mean=93)"),
    ]
    for fname, color, lbl in rep_files:
        fpath = os.path.join(data_dir, fname)
        if os.path.exists(fpath):
            g = cv2.cvtColor(load_image_unicode(fpath), cv2.COLOR_BGR2GRAY)
            h_rep, _ = np.histogram(g.ravel(), bins=bins, density=True)
            ax2.plot(x_vals, h_rep, color=color, linewidth=1.8, label=lbl)

    ax2.set_title("Representative Histograms: Clean Bright vs Low-Light Shadow")
    ax2.set_xlabel("Pixel Intensity (0=Black, 255=White)")
    ax2.set_ylabel("Probability Density")
    ax2.set_xlim(0, 255)
    ax2.legend(fontsize=8.5)
    ax2.grid(True, linestyle=":", alpha=0.5)

    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "eda_histograms_easy_vs_hard.png"), dpi=150)
    plt.close(fig)

    # 2. Plot Brightness Mean vs Std by Condition
    fig2, ax = plt.subplots(figsize=(8.5, 5.2))
    cat_styles = {
        "simple_front": ("#1f77b4", "o", "Simple BG + Front"),
        "shadow": ("#d62728", "s", "Shadow / Uneven Light"),
        "tilted_45": ("#ff7f0e", "^", "Tilted >=45 deg"),
        "complex_bg": ("#2ca02c", "D", "Complex Background"),
    }
    for cat, (color, marker, label) in cat_styles.items():
        sub = [r for r in records if r["category"] == cat]
        ax.scatter(
            [r["mean_brightness"] for r in sub],
            [r["std_brightness"] for r in sub],
            color=color,
            marker=marker,
            s=75,
            label=label,
            alpha=0.88,
        )
        for r in sub:
            ax.annotate(
                r["filename"][:2],
                (r["mean_brightness"] + 1.5, r["std_brightness"] + 0.8),
                fontsize=8,
            )

    ax.set_title("Brightness Mean vs Contrast (Std) Across 20 Test Images")
    ax.set_xlabel("Mean Grayscale Intensity")
    ax.set_ylabel("Intensity Standard Deviation (Contrast)")
    ax.legend(fontsize=8.5)
    ax.grid(True, linestyle=":", alpha=0.5)
    fig2.tight_layout()
    fig2.savefig(os.path.join(output_dir, "eda_brightness_by_condition.png"), dpi=150)
    plt.close(fig2)

    return records
