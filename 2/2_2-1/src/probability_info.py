"""Probability, Loss Functions, and Information Theory module.

Implements Normal PDF, Bernoulli PMF, numerically stable Softmax,
Binary/Categorical Cross-Entropy, and Information Theory metrics
(Shannon Entropy, Cross-Entropy, and KL-Divergence).
"""

from __future__ import annotations

import os
from typing import Dict

import matplotlib.pyplot as plt
import numpy as np


def normal_pdf(x: np.ndarray, mu: float = 0.0, sigma: float = 1.0) -> np.ndarray:
    """Compute the Gaussian (Normal) probability density function.

    Mathematical formula:
        p(x | mu, sigma) = (1 / (sqrt(2 * pi) * sigma)) * exp(-((x - mu)^2) / (2 * sigma^2))

    Args:
        x: Input array of evaluation points.
        mu: Mean of the distribution.
        sigma: Standard deviation (must be > 0).

    Returns:
        Array of PDF values with the same shape as x.
    """
    if sigma <= 0:
        raise ValueError(f"Standard deviation sigma must be positive, got {sigma}.")
    x_arr = np.asarray(x, dtype=np.float64)
    coeff = 1.0 / (np.sqrt(2.0 * np.pi) * sigma)
    exponent = -((x_arr - mu) ** 2) / (2.0 * sigma**2)
    return coeff * np.exp(exponent)


def bernoulli_pmf(k: np.ndarray, p: float) -> np.ndarray:
    """Compute the Bernoulli probability mass function for k in {0, 1}.

    Mathematical formula:
        P(X = k | p) = p^k * (1 - p)^(1 - k),  for k in {0, 1}

    Args:
        k: Array of binary outcomes (0 or 1).
        p: Success probability in [0, 1].

    Returns:
        Array of probabilities corresponding to each entry in k.
    """
    if not (0.0 <= p <= 1.0):
        raise ValueError(f"Probability p must be in [0, 1], got {p}.")
    k_arr = np.asarray(k, dtype=np.int64)
    return np.where(k_arr == 1, p, np.where(k_arr == 0, 1.0 - p, 0.0))


def softmax(logits: np.ndarray, axis: int = -1) -> np.ndarray:
    """Compute the numerically stable Softmax probability vector.

    Mathematical formula:
        softmax(z)_i = exp(z_i - max(z)) / sum_j exp(z_j - max(z))

    Subtracting max(z) prevents floating-point overflow while leaving
    the mathematical ratio unchanged.

    Args:
        logits: Input array of raw unnormalized scores.
        axis: Axis along which to apply Softmax. Defaults to -1.

    Returns:
        Probability array of the same shape as logits summing to 1 along axis.
    """
    z = np.asarray(logits, dtype=np.float64)
    z_shifted = z - np.max(z, axis=axis, keepdims=True)
    exp_z = np.exp(z_shifted)
    return exp_z / np.sum(exp_z, axis=axis, keepdims=True)


# ---------------------------------------------------------------------------
# Bonus: Information Theory Functions
# ---------------------------------------------------------------------------


def entropy(p: np.ndarray, eps: float = 1e-12) -> float:
    """Compute Shannon Entropy H(P) in nats (natural logarithm).

    Mathematical formula:
        H(P) = -sum_i P_i * log(P_i)

    Args:
        p: Discrete probability distribution summing to 1.
        eps: Small floor for numerical safety on zero entries.

    Returns:
        Non-negative scalar entropy H(P).
    """
    p_arr = np.asarray(p, dtype=np.float64)
    mask = p_arr > 0
    return float(-np.sum(p_arr[mask] * np.log(p_arr[mask] + eps)))


def cross_entropy(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """Compute Cross-Entropy H(P, Q) between true distribution P and model Q.

    Mathematical formula:
        H(P, Q) = -sum_i P_i * log(Q_i)

    Args:
        p: True probability distribution.
        q: Predicted probability distribution.
        eps: Small floor to avoid log(0).

    Returns:
        Scalar cross-entropy H(P, Q).
    """
    p_arr = np.asarray(p, dtype=np.float64)
    q_arr = np.clip(np.asarray(q, dtype=np.float64), eps, 1.0)
    return float(-np.sum(p_arr * np.log(q_arr)))


def kl_divergence(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """Compute Kullback-Leibler Divergence D_KL(P || Q) in nats.

    Mathematical formula:
        D_KL(P || Q) = sum_i P_i * log(P_i / Q_i) = H(P, Q) - H(P) >= 0

    Args:
        p: True probability distribution.
        q: Approximating probability distribution.
        eps: Small floor to avoid division by zero or log(0).

    Returns:
        Non-negative scalar KL divergence D_KL(P || Q).
    """
    p_arr = np.asarray(p, dtype=np.float64)
    q_arr = np.clip(np.asarray(q, dtype=np.float64), eps, 1.0)
    mask = p_arr > 0
    return float(np.sum(p_arr[mask] * np.log(p_arr[mask] / q_arr[mask])))


# ---------------------------------------------------------------------------
# Visualization Helpers
# ---------------------------------------------------------------------------


def visualize_distributions(output_dir: str = "outputs") -> Dict[str, float]:
    """Plot Normal PDFs, Bernoulli PMFs, and Information Theory decomposition.

    Generates:
        - outputs/normal_pdf_comparison.png: N(0, 1) vs N(2, 0.5)
        - outputs/bernoulli_pmf_comparison.png: B(0.3) vs B(0.7)
        - outputs/information_theory_bonus.png: Entropy, KL-Divergence, Cross-Entropy

    Args:
        output_dir: Output directory for PNG files.

    Returns:
        Dictionary of verification numbers (softmax sum diff, KL identity diff).
    """
    os.makedirs(output_dir, exist_ok=True)

    # 1. Normal distributions N(0, 1) and N(2, 0.5) (mu=2, sigma=0.5)
    x = np.linspace(-4.0, 5.0, 500)
    y_n1 = normal_pdf(x, mu=0.0, sigma=1.0)
    y_n2 = normal_pdf(x, mu=2.0, sigma=0.5)

    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(x, y_n1, color="#1f77b4", linewidth=2.2, label="N(mu=0, sigma=1.0)")
    ax.fill_between(x, y_n1, color="#1f77b4", alpha=0.12)
    ax.plot(x, y_n2, color="#d62728", linewidth=2.2, label="N(mu=2, sigma=0.5)")
    ax.fill_between(x, y_n2, color="#d62728", alpha=0.12)
    ax.set_title("Normal Distribution PDF Comparison: N(0, 1) vs N(2, 0.5)")
    ax.set_xlabel("x")
    ax.set_ylabel("Probability Density p(x)")
    ax.legend()
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "normal_pdf_comparison.png"), dpi=150)
    plt.close(fig)

    # 2. Bernoulli distributions B(0.3) and B(0.7)
    outcomes = np.array([0, 1])
    pmf_03 = bernoulli_pmf(outcomes, p=0.3)
    pmf_07 = bernoulli_pmf(outcomes, p=0.7)

    fig, ax = plt.subplots(figsize=(7, 4.6))
    width = 0.32
    ax.bar(outcomes - width / 2, pmf_03, width=width, color="#1f77b4", alpha=0.85, label="Bernoulli(p=0.3)")
    ax.bar(outcomes + width / 2, pmf_07, width=width, color="#ff7f0e", alpha=0.85, label="Bernoulli(p=0.7)")
    for idx, val in enumerate(pmf_03):
        ax.text(outcomes[idx] - width / 2, val + 0.02, f"{val:.1f}", ha="center", fontsize=9.5)
    for idx, val in enumerate(pmf_07):
        ax.text(outcomes[idx] + width / 2, val + 0.02, f"{val:.1f}", ha="center", fontsize=9.5)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["0 (Failure)", "1 (Success)"])
    ax.set_ylim(0, 0.9)
    ax.set_title("Bernoulli Distribution PMF Comparison: B(0.3) vs B(0.7)")
    ax.set_xlabel("Outcome k")
    ax.set_ylabel("Probability P(X = k)")
    ax.legend()
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "bernoulli_pmf_comparison.png"), dpi=150)
    plt.close(fig)

    # 3. Softmax check
    sample_logits = np.array([2.5, 1.0, -0.5, 4.2])
    probs = softmax(sample_logits)
    softmax_sum_diff = abs(float(np.sum(probs)) - 1.0)

    # 4. Bonus: Information Theory visualization (H(P, Q) = H(P) + D_KL(P || Q))
    p_true = np.array([0.7, 0.2, 0.1])
    qs = np.linspace(0.05, 0.90, 50)
    ce_vals, kl_vals = [], []
    h_p = entropy(p_true)
    for q0 in qs:
        rem = 1.0 - q0
        q_dist = np.array([q0, rem * 0.67, rem * 0.33])
        ce_vals.append(cross_entropy(p_true, q_dist))
        kl_vals.append(kl_divergence(p_true, q_dist))

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.plot(qs, ce_vals, label="Cross-Entropy H(P, Q)", linewidth=2.2, color="#1f77b4")
    ax.plot(qs, kl_vals, label="KL-Divergence D_KL(P || Q)", linewidth=2.2, color="#d62728")
    ax.axhline(h_p, color="#2ca02c", linestyle="--", linewidth=1.8, label=f"Entropy H(P) = {h_p:.3f}")
    ax.axvline(p_true[0], color="#666666", linestyle=":", label=f"True P[0] = {p_true[0]}")
    ax.set_title("Information Theory: H(P, Q) = H(P) + D_KL(P || Q)")
    ax.set_xlabel("Model Probability Q[0]")
    ax.set_ylabel("Nats")
    ax.legend(fontsize=8.5)
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "information_theory_bonus.png"), dpi=150)
    plt.close(fig)

    q_sample = np.array([0.4, 0.4, 0.2])
    kl_identity_diff = abs(cross_entropy(p_true, q_sample) - (entropy(p_true) + kl_divergence(p_true, q_sample)))

    return {
        "softmax_sum_diff": softmax_sum_diff,
        "kl_identity_diff": kl_identity_diff,
    }
