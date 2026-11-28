"""Unit tests for the DataAnalyzer multi-modal EDA & RFM pipeline."""

from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline import DataAnalyzer


class TestDataAnalyzer(unittest.TestCase):
    """Verify core OOP pipeline methods and constraints."""

    def setUp(self) -> None:
        self.csv_path = PROJECT_ROOT / "data" / "ecommerce_orders.csv"
        self.npy_path = PROJECT_ROOT / "data" / "product_images.npy"
        self.analyzer = DataAnalyzer(self.csv_path, image_array_path=self.npy_path)
        self.analyzer.load_data()

    def test_load_data_dimensions_and_types(self) -> None:
        assert self.analyzer.df is not None
        self.assertGreaterEqual(len(self.analyzer.df), 1000)
        self.assertGreaterEqual(self.analyzer.df.shape[1], 8)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(self.analyzer.df["order_date"]))
        self.assertIsNotNone(self.analyzer.images)
        self.assertEqual(self.analyzer.images.shape, (80, 32, 32, 3))

    def test_vectorized_image_and_text_features(self) -> None:
        df = self.analyzer.extract_image_features(downsample_step=2, include_advanced=True)
        df = self.analyzer.extract_text_features()
        for col in [
            "img_mean",
            "img_std",
            "img_r_mean",
            "img_g_mean",
            "img_b_mean",
            "img_hist_dark",
            "img_hist_bright",
            "img_edge_mean",
            "word_count",
            "char_length",
        ]:
            self.assertIn(col, df.columns)
            self.assertFalse(df[col].isna().any())

        # Histogram probabilities must sum to ~1.0 per row
        hist_sum = (
            df["img_hist_dark"]
            + df["img_hist_mid_low"]
            + df["img_hist_mid_high"]
            + df["img_hist_bright"]
        )
        np.testing.assert_allclose(hist_sum.to_numpy(), 1.0, atol=1e-2)

    def test_groupby_missing_imputation(self) -> None:
        before_missing = int(self.analyzer.df[["unit_price", "discount_rate", "rating"]].isna().sum().sum())
        self.assertGreater(before_missing, 0)
        self.analyzer.handle_missing_values(
            strategy="group_median",
            group_col="category",
            target_cols=["unit_price", "discount_rate"],
        )
        self.analyzer.handle_missing_values(
            strategy="group_mean",
            group_col="category",
            target_cols=["rating"],
        )
        after_missing = int(self.analyzer.df[["unit_price", "discount_rate", "rating"]].isna().sum().sum())
        self.assertEqual(after_missing, 0)

    def test_iqr_outlier_detection_and_clip(self) -> None:
        outliers = self.analyzer.detect_outliers("amount", threshold=1.5)
        self.assertGreater(len(outliers), 0)
        self.analyzer.handle_outliers("amount", threshold=1.5, method="clip")
        remaining = self.analyzer.detect_outliers("amount", threshold=1.5)
        self.assertEqual(len(remaining), 0)

    def test_rfm_and_cohort(self) -> None:
        rfm = self.analyzer.calculate_rfm("customer_id", "order_date", "amount")
        self.assertGreaterEqual(rfm["Segment"].nunique(), 4)
        self.assertTrue({"VIP", "Loyal", "New", "Churned"}.issubset(set(rfm["Segment"].unique())))
        cohort = self.analyzer.calculate_cohort_retention()
        self.assertGreater(cohort.shape[0], 1)
        self.assertGreater(cohort.shape[1], 1)

    def test_parse_image_from_string(self) -> None:
        sample = np.arange(12, dtype=np.uint8)
        recovered = DataAnalyzer.parse_image_from_string(" ".join(map(str, sample)), shape=(2, 2, 3))
        self.assertEqual(recovered.shape, (2, 2, 3))
        self.assertEqual(int(recovered[1, 1, 2]), 11)


if __name__ == "__main__":
    unittest.main(verbosity=2)
