"""
Object-Oriented Multi-Modal E-Commerce Analysis Pipeline.

Implements the `DataAnalyzer` class using only NumPy, Pandas, and Matplotlib
(image I/O via `matplotlib.image.imread` when reading PNGs). Zero image-processing
libraries (OpenCV/Pillow) or ML/NLP libraries (Scikit-learn/NLTK) are used.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import matplotlib.image as mpimg
import numpy as np
import pandas as pd


class DataAnalyzer:
    """End-to-end OOP pipeline for multi-modal e-commerce EDA and RFM segmentation."""

    def __init__(
        self,
        data_path: str | Path,
        image_array_path: str | Path | None = None,
        image_dir: str | Path | None = None,
    ) -> None:
        self.data_path = Path(data_path)
        self.image_array_path = Path(image_array_path) if image_array_path else None
        self.image_dir = Path(image_dir) if image_dir else None

        self.df: pd.DataFrame | None = None
        self.raw_df: pd.DataFrame | None = None
        self.images: np.ndarray | None = None
        self.rfm_df: pd.DataFrame | None = None
        self.cohort_retention: pd.DataFrame | None = None
        self.cohort_counts: pd.DataFrame | None = None

        self.imputation_report: dict[str, dict[str, Any]] = {}
        self.outlier_bounds: dict[str, dict[str, float]] = {}

    @staticmethod
    def parse_image_from_string(
        array_str: str,
        shape: tuple[int, ...] = (32, 32, 3),
        dtype: np.dtype[Any] | type = np.uint8,
    ) -> np.ndarray:
        """Recover a serialized NumPy image array from CSV string representation."""
        stripped = array_str.strip()
        if stripped.startswith("["):
            arr = np.asarray(ast.literal_eval(stripped), dtype=dtype)
        else:
            arr = np.fromstring(stripped, sep=" ", dtype=dtype)
        return arr.reshape(shape)

    def load_data(
        self,
        date_cols: list[str] | None = None,
        image_file_col: str = "image_file",
    ) -> pd.DataFrame:
        """Load tabular CSV data and accompanying product image arrays."""
        if not self.data_path.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_path}")

        self.df = pd.read_csv(self.data_path)
        target_date_cols = date_cols if date_cols is not None else ["order_date", "signup_date"]
        for col in target_date_cols:
            if col in self.df.columns:
                self.df[col] = pd.to_datetime(self.df[col])

        self.raw_df = self.df.copy(deep=True)

        # Load image batch as a single 4D NumPy array (M, H, W, C)
        if self.image_array_path is not None and self.image_array_path.exists():
            self.images = np.load(self.image_array_path)
        elif self.image_dir is not None and self.image_dir.exists() and image_file_col in self.df.columns:
            unique_files = self.df[image_file_col].drop_duplicates().tolist()
            loaded = [mpimg.imread(self.image_dir / fname) for fname in unique_files]
            self.images = np.stack(loaded, axis=0)

        return self.df

    def _require_df(self) -> pd.DataFrame:
        if self.df is None:
            raise RuntimeError("Data is not loaded. Call load_data() first.")
        return self.df

    def extract_image_features(
        self,
        image_idx_col: str = "image_idx",
        downsample_step: int = 1,
        include_advanced: bool = True,
    ) -> pd.DataFrame:
        """
        Extract statistical and structural image features via pure NumPy vectorization.

        No Python loops are used over images or pixels.
        """
        df = self._require_df()
        if self.images is None:
            raise RuntimeError("Image array is not loaded. Provide image_array_path or image_dir.")
        if downsample_step < 1:
            raise ValueError("downsample_step must be >= 1.")

        # Vectorized spatial downsampling via NumPy slicing: arr[:, ::n, ::n, :]
        imgs = self.images[:, ::downsample_step, ::downsample_step, :].astype(np.float32)

        # Normalize to [0, 255] if PNG imread returned [0.0, 1.0] floats
        if imgs.max() <= 1.0:
            imgs = imgs * 255.0

        # Handle optional RGBA images by slicing RGB channels only
        if imgs.shape[-1] > 3:
            imgs = imgs[:, :, :, :3]

        # Compute per-catalog-image statistics in one vectorized pass
        # Shape: (M, H, W, 3) -> (M,)
        cat_mean = np.mean(imgs, axis=(1, 2, 3))
        cat_std = np.std(imgs, axis=(1, 2, 3))
        cat_channel_mean = np.mean(imgs, axis=(1, 2))  # (M, 3)

        idx = df[image_idx_col].to_numpy(dtype=np.int64)
        df["img_mean"] = np.round(cat_mean[idx], 3)
        df["img_std"] = np.round(cat_std[idx], 3)
        df["img_r_mean"] = np.round(cat_channel_mean[idx, 0], 3)
        df["img_g_mean"] = np.round(cat_channel_mean[idx, 1], 3)
        df["img_b_mean"] = np.round(cat_channel_mean[idx, 2], 3)

        if include_advanced:
            # Vectorized ITU-R BT.601 grayscale luminance: (M, H, W)
            luma_weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
            gray = np.tensordot(imgs, luma_weights, axes=([3], [0]))

            # Bonus 1A: 4-bin brightness histogram distribution ratios (pure NumPy masks)
            bin_dark = np.mean(gray < 64.0, axis=(1, 2))
            bin_mid_low = np.mean((gray >= 64.0) & (gray < 128.0), axis=(1, 2))
            bin_mid_high = np.mean((gray >= 128.0) & (gray < 192.0), axis=(1, 2))
            bin_bright = np.mean(gray >= 192.0, axis=(1, 2))

            df["img_hist_dark"] = np.round(bin_dark[idx], 4)
            df["img_hist_mid_low"] = np.round(bin_mid_low[idx], 4)
            df["img_hist_mid_high"] = np.round(bin_mid_high[idx], 4)
            df["img_hist_bright"] = np.round(bin_bright[idx], 4)

            # Bonus 1B: 2D spatial gradient edge intensity via np.diff
            dx = np.abs(np.diff(gray, axis=2))[:, :-1, :]
            dy = np.abs(np.diff(gray, axis=1))[:, :, :-1]
            edge_mag = np.sqrt(dx ** 2 + dy ** 2)

            cat_edge_mean = np.mean(edge_mag, axis=(1, 2))
            cat_edge_std = np.std(edge_mag, axis=(1, 2))
            df["img_edge_mean"] = np.round(cat_edge_mean[idx], 3)
            df["img_edge_std"] = np.round(cat_edge_std[idx], 3)

        return df

    def extract_text_features(self, text_col: str = "product_name") -> pd.DataFrame:
        """Derive word count and character length features from product text."""
        df = self._require_df()
        if text_col not in df.columns:
            raise KeyError(f"Column '{text_col}' not found in DataFrame.")

        series = df[text_col].fillna("").astype(str).str.strip()
        df["word_count"] = series.str.split().str.len()
        df["char_length"] = series.str.len()
        df["char_length_no_space"] = series.str.replace(r"\s+", "", regex=True).str.len()
        return df

    def get_missing_summary(self) -> pd.DataFrame:
        """Return a table summarizing missing counts and percentages per column."""
        df = self._require_df()
        missing_count = df.isna().sum()
        missing_pct = (missing_count / len(df) * 100.0).round(2)
        summary = pd.DataFrame(
            {"missing_count": missing_count, "missing_pct": missing_pct, "dtype": df.dtypes.astype(str)}
        )
        return summary[summary["missing_count"] > 0].sort_values("missing_count", ascending=False)

    def handle_missing_values(
        self,
        strategy: str = "group_mean",
        group_col: str | None = "category",
        target_cols: list[str] | None = None,
    ) -> pd.DataFrame:
        """
        Impute missing values using group-wise or global statistical strategies.

        Supported strategies: 'group_mean', 'group_median', 'group_mode', 'mean', 'median', 'drop'.
        """
        df = self._require_df()
        valid_strategies = {"group_mean", "group_median", "group_mode", "mean", "median", "drop"}
        if strategy not in valid_strategies:
            raise ValueError(f"Unsupported strategy '{strategy}'. Choose from {sorted(valid_strategies)}.")

        if strategy == "drop":
            before_rows = len(df)
            self.df = df.dropna(subset=target_cols).reset_index(drop=True)
            self.imputation_report["__drop__"] = {
                "strategy": "drop",
                "rows_removed": before_rows - len(self.df),
            }
            return self.df

        if target_cols is None:
            target_cols = [col for col in df.columns if df[col].isna().any()]

        if strategy.startswith("group_") and (group_col is None or group_col not in df.columns):
            raise ValueError(f"Valid group_col is required for strategy '{strategy}'.")

        for col in target_cols:
            n_missing = int(df[col].isna().sum())
            if n_missing == 0:
                continue

            if strategy == "group_mean":
                filled = df.groupby(group_col)[col].transform("mean")
                df[col] = df[col].fillna(filled).fillna(df[col].mean())
            elif strategy == "group_median":
                filled = df.groupby(group_col)[col].transform("median")
                df[col] = df[col].fillna(filled).fillna(df[col].median())
            elif strategy == "group_mode":
                filled = df.groupby(group_col)[col].transform(
                    lambda s: s.mode().iloc[0] if not s.mode().empty else np.nan
                )
                global_mode = df[col].mode().iloc[0] if not df[col].mode().empty else np.nan
                df[col] = df[col].fillna(filled).fillna(global_mode)
            elif strategy == "mean":
                df[col] = df[col].fillna(df[col].mean())
            elif strategy == "median":
                df[col] = df[col].fillna(df[col].median())

            self.imputation_report[col] = {
                "strategy": strategy,
                "group_col": group_col if strategy.startswith("group_") else None,
                "imputed_count": n_missing,
                "remaining_missing": int(df[col].isna().sum()),
            }

        return df

    def detect_outliers(self, column: str, threshold: float = 1.5) -> pd.DataFrame:
        """
        Detect outliers in a numeric column using the Interquartile Range (IQR) rule.

        Bounds: [Q1 - threshold * IQR, Q3 + threshold * IQR].
        """
        df = self._require_df()
        if column not in df.columns:
            raise KeyError(f"Column '{column}' not found in DataFrame.")

        series = df[column].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - threshold * iqr
        upper = q3 + threshold * iqr

        self.outlier_bounds[column] = {
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "threshold": threshold,
            "lower": lower,
            "upper": upper,
        }

        mask = (df[column] < lower) | (df[column] > upper)
        return df[mask].copy()

    def handle_outliers(
        self,
        column: str,
        threshold: float = 1.5,
        method: str = "clip",
        save_raw_col: bool = True,
    ) -> pd.DataFrame:
        """
        Treat IQR outliers by either clipping (Winsorizing) or removing rows.

        Optionally preserves `<column>_raw` so before/after distributions can be compared.
        """
        df = self._require_df()
        if method not in {"clip", "remove"}:
            raise ValueError("method must be 'clip' or 'remove'.")

        outliers = self.detect_outliers(column, threshold=threshold)
        bounds = self.outlier_bounds[column]

        if save_raw_col and f"{column}_raw" not in df.columns:
            df[f"{column}_raw"] = df[column].copy()

        if method == "clip":
            df[column] = df[column].clip(lower=bounds["lower"], upper=bounds["upper"])
        else:
            df = df[(df[column] >= bounds["lower"]) & (df[column] <= bounds["upper"])].reset_index(drop=True)
            self.df = df

        bounds["outlier_count"] = int(len(outliers))
        bounds["outlier_pct"] = round(len(outliers) / max(len(df), 1) * 100.0, 2)
        return self.df

    def compute_descriptive_stats(self, columns: list[str] | None = None) -> pd.DataFrame:
        """Compute mean, median, std, quartiles (Q1, Q2, Q3), IQR, min, and max."""
        df = self._require_df()
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()

        stats_rows = []
        for col in columns:
            s = df[col].dropna()
            q1 = float(s.quantile(0.25))
            q2 = float(s.quantile(0.50))
            q3 = float(s.quantile(0.75))
            stats_rows.append(
                {
                    "feature": col,
                    "count": int(s.count()),
                    "mean": round(float(s.mean()), 3),
                    "median": round(q2, 3),
                    "std": round(float(s.std()), 3),
                    "min": round(float(s.min()), 3),
                    "q1": round(q1, 3),
                    "q3": round(q3, 3),
                    "iqr": round(q3 - q1, 3),
                    "max": round(float(s.max()), 3),
                }
            )
        return pd.DataFrame(stats_rows).set_index("feature")

    def compute_correlations(
        self,
        columns: list[str] | None = None,
        method: str = "pearson",
    ) -> pd.DataFrame:
        """Compute pairwise correlation matrix across selected numeric features."""
        df = self._require_df()
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()
        return df[columns].corr(method=method)

    @staticmethod
    def _score_quantile(series: pd.Series, n_bins: int = 5, ascending: bool = True) -> pd.Series:
        """Assign 1..n_bins quantile scores safely even when ties exist."""
        ranked = series.rank(method="first", ascending=ascending)
        labels = list(range(1, n_bins + 1))
        return pd.qcut(ranked, q=n_bins, labels=labels).astype(int)

    @staticmethod
    def _assign_rfm_segment(row: pd.Series) -> str:
        """Map (R, F, M) scores to 4 mutually exclusive business segments."""
        r, f, m = int(row["R_score"]), int(row["F_score"]), int(row["M_score"])
        if r >= 4 and f >= 4 and m >= 4:
            return "VIP"
        if r >= 3 and f >= 3:
            return "Loyal"
        if r >= 3 and f <= 2:
            return "New"
        return "Churned"

    def calculate_rfm(
        self,
        customer_col: str = "customer_id",
        date_col: str = "order_date",
        amount_col: str = "amount",
        reference_date: str | pd.Timestamp | None = None,
        n_bins: int = 5,
    ) -> pd.DataFrame:
        """
        Calculate customer-level Recency, Frequency, Monetary metrics, scores, and segments.

        Recency reference date defaults to the latest transaction date in the dataset.
        """
        df = self._require_df().copy()
        df[date_col] = pd.to_datetime(df[date_col])

        ref_ts = pd.to_datetime(reference_date) if reference_date is not None else df[date_col].max()

        rfm = (
            df.groupby(customer_col)
            .agg(
                last_order_date=(date_col, "max"),
                Frequency=(date_col, "count"),
                Monetary=(amount_col, "sum"),
            )
            .reset_index()
        )
        rfm["Recency"] = (ref_ts - rfm["last_order_date"]).dt.days.astype(int)

        # Lower Recency days -> higher score (5 = most recent)
        rfm["R_score"] = self._score_quantile(rfm["Recency"], n_bins=n_bins, ascending=False)
        rfm["F_score"] = self._score_quantile(rfm["Frequency"], n_bins=n_bins, ascending=True)
        rfm["M_score"] = self._score_quantile(rfm["Monetary"], n_bins=n_bins, ascending=True)
        rfm["RFM_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]
        rfm["Segment"] = rfm.apply(self._assign_rfm_segment, axis=1)

        self.rfm_df = rfm
        return rfm

    def calculate_cohort_retention(
        self,
        customer_col: str = "customer_id",
        date_col: str = "order_date",
        cohort_by: str = "first_order",
        signup_col: str = "signup_date",
    ) -> pd.DataFrame:
        """
        Bonus 2: Compute monthly cohort retention rates (%) across purchase months.

        Defaults to first-purchase month ('first_order') so Month 0 equals 100.0%
        and subsequent months represent true repeat purchase retention (<= 100%).
        """
        df = self._require_df().copy()
        df[date_col] = pd.to_datetime(df[date_col])
        if cohort_by == "signup" and signup_col in df.columns:
            df[signup_col] = pd.to_datetime(df[signup_col])
            cohort_period = df[signup_col].dt.to_period("M")
        else:
            first_order = df.groupby(customer_col)[date_col].transform("min")
            cohort_period = first_order.dt.to_period("M")

        order_period = df[date_col].dt.to_period("M")
        df["cohort_month"] = cohort_period
        df["cohort_index"] = (order_period - cohort_period).apply(lambda p: p.n)
        df = df[df["cohort_index"] >= 0]

        cohort_counts = (
            df.groupby(["cohort_month", "cohort_index"])[customer_col]
            .nunique()
            .unstack(fill_value=0)
        )
        cohort_sizes = cohort_counts.iloc[:, 0].replace(0, np.nan)
        retention = cohort_counts.divide(cohort_sizes, axis=0) * 100.0

        # Mask cells beyond the dataset's latest observed period as NaN
        max_period = order_period.max()
        for c_period in retention.index:
            months_available = (max_period - c_period).n
            future_cols = [col for col in retention.columns if col > months_available]
            if future_cols:
                retention.loc[c_period, future_cols] = np.nan

        retention.index = retention.index.astype(str)
        cohort_counts.index = cohort_counts.index.astype(str)
        self.cohort_counts = cohort_counts
        self.cohort_retention = retention.round(1)
        return self.cohort_retention

    def get_summary(self) -> dict[str, Any]:
        """Return a structured summary of dataset dimensions, imputation, outliers, and RFM."""
        df = self._require_df()
        summary: dict[str, Any] = {
            "n_rows": int(len(df)),
            "n_cols": int(df.shape[1]),
            "n_customers": int(df["customer_id"].nunique()) if "customer_id" in df.columns else None,
            "n_products": int(df["product_id"].nunique()) if "product_id" in df.columns else None,
            "imputation_report": self.imputation_report,
            "outlier_bounds": self.outlier_bounds,
        }
        if self.rfm_df is not None:
            seg_summary = (
                self.rfm_df.groupby("Segment")
                .agg(
                    customers=("customer_id", "count"),
                    avg_recency=("Recency", "mean"),
                    avg_frequency=("Frequency", "mean"),
                    avg_monetary=("Monetary", "mean"),
                    total_monetary=("Monetary", "sum"),
                )
                .round(1)
            )
            summary["rfm_segments"] = seg_summary.to_dict(orient="index")
        return summary
