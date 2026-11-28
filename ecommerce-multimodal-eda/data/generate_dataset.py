"""
Reproducible Multi-Modal E-Commerce Dataset Generator (MIT License).

Generates:
1. data/ecommerce_orders.csv (2,400 transactions, 13 columns)
2. data/product_images.npy (80 product RGB images of shape (80, 32, 32, 3), uint8)
3. data/product_images/PROD-XXX.png (individual PNG files readable via matplotlib.image.imread)

Note: Uses only NumPy, Pandas, and Matplotlib (no OpenCV/Pillow/Scikit-learn).
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.image as mpimg


SEED = 42


def generate_product_catalog(rng: np.random.Generator) -> tuple[pd.DataFrame, np.ndarray]:
    """Create 80 products across 5 categories along with (80, 32, 32, 3) RGB images."""
    categories = {
        "Electronics": {
            "base_price": 185000,
            "price_std": 85000,
            "adjectives": ["프로", "스마트", "무선", "초경량", "고속충전", "노이즈캔슬링", "4K UHD", "블루투스 5.3"],
            "nouns": ["헤드폰", "기계식 키보드", "모니터 라이트바", "포터블 SSD", "게이밍 마우스", "스마트워치", "보조배터리", "웹캠"],
            "color": np.array([45, 58, 82], dtype=np.float32),
            "pattern": "tech_grid",
        },
        "Fashion": {
            "base_price": 68000,
            "price_std": 28000,
            "adjectives": ["유기농 코튼", "오버핏", "캐시미어 블렌드", "미니멀", "프리미엄 린넨", "슬림핏", "에센셜", "워싱"],
            "nouns": ["옥스포드 셔츠", "니트 가디건", "와이드 슬랙스", "트렌치 코트", "후드 스웨트셔츠", "데님 자켓", "크로스백", "스니커즈"],
            "color": np.array([188, 152, 136], dtype=np.float32),
            "pattern": "fabric_stripe",
        },
        "Home & Living": {
            "base_price": 82000,
            "price_std": 36000,
            "adjectives": ["북유럽 스타일", "천연 원목", "향균 극세사", "모던", "친환경 세라믹", "LED 무드", "접이식", "대용량"],
            "nouns": ["테이블 램프", "아로마 디퓨저", "머그컵 세트", "호텔식 침구", "수납 정리함", "에어프라이어", "원형 러그", "핸드드립 포트"],
            "color": np.array([205, 194, 172], dtype=np.float32),
            "pattern": "wood_gradient",
        },
        "Beauty": {
            "base_price": 46000,
            "price_std": 22000,
            "adjectives": ["저자극", "고보습 히알루론", "비건", "시카 진정", "콜라겐 탄력", "데일리 톤업", "약산성", "딥클렌징"],
            "nouns": ["수분 세럼", "선크림", "리페어 크림", "폼 클렌저", "립 틴트", "쿠션 팩트", "헤어 오일", "바디 로션"],
            "color": np.array([238, 224, 228], dtype=np.float32),
            "pattern": "studio_glow",
        },
        "Sports": {
            "base_price": 95000,
            "price_std": 42000,
            "adjectives": ["에어쿠션", "초고탄성", "방수", "프로 트레이닝", "통기성 메쉬", "경량 카본", "논슬립", "아웃도어"],
            "nouns": ["러닝화", "요가 매트", "덤벨 세트", "트레킹 백팩", "기능성 레깅스", "보온 텀블러", "폼롤러", "사이클링 헬멧"],
            "color": np.array([52, 132, 128], dtype=np.float32),
            "pattern": "sport_diagonal",
        },
    }

    products = []
    images = np.zeros((80, 32, 32, 3), dtype=np.uint8)
    yy, xx = np.meshgrid(np.linspace(0, 1, 32), np.linspace(0, 1, 32), indexing="ij")

    idx = 0
    for cat_name, cfg in categories.items():
        for i in range(16):
            adj1 = cfg["adjectives"][i % len(cfg["adjectives"])]
            adj2 = cfg["adjectives"][(i * 3 + 1) % len(cfg["adjectives"])]
            noun = cfg["nouns"][i % len(cfg["nouns"])]
            tier_tag = "시그니처 에디션" if i % 4 == 0 else ("스탠다드" if i % 2 == 1 else "플러스")

            # Make product title length vary meaningfully with price tier
            if i % 4 == 0:
                product_name = f"{adj1} {adj2} {noun} {tier_tag}"
                tier_mult = 1.45
            elif i % 2 == 0:
                product_name = f"{adj1} {noun} {tier_tag}"
                tier_mult = 1.08
            else:
                product_name = f"{adj1} {noun}"
                tier_mult = 0.82

            raw_price = (cfg["base_price"] * tier_mult) + rng.normal(0, cfg["price_std"] * 0.25)
            unit_price = float(np.round(np.clip(raw_price, 12000, 520000), -2))

            # Build synthetic 32x32x3 product image without loops over pixels
            base = np.broadcast_to(cfg["color"], (32, 32, 3)).copy()
            if cfg["pattern"] == "tech_grid":
                grid = ((np.sin(xx * 6 * np.pi) > 0.6) | (np.sin(yy * 6 * np.pi) > 0.6)).astype(np.float32)
                base += grid[:, :, None] * (38.0 * tier_mult)
                center_box = ((np.abs(xx - 0.5) < 0.28) & (np.abs(yy - 0.5) < 0.28)).astype(np.float32)
                base += center_box[:, :, None] * 55.0
            elif cfg["pattern"] == "fabric_stripe":
                stripe = (0.5 + 0.5 * np.sin((xx + yy) * 8 * np.pi))[:, :, None]
                base = base * 0.8 + stripe * np.array([45.0, 35.0, 30.0]) * tier_mult
            elif cfg["pattern"] == "wood_gradient":
                grain = (np.sin(yy * 10 * np.pi + 0.5 * np.sin(xx * 4 * np.pi)))[:, :, None]
                base += grain * 18.0 * tier_mult
            elif cfg["pattern"] == "studio_glow":
                dist = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)[:, :, None]
                glow = np.clip(1.0 - dist * 1.4, 0, 1)
                base = base * 0.85 + glow * np.array([25.0, 22.0, 28.0]) * tier_mult
            else:  # sport_diagonal
                diag = (((xx * 8).astype(int) + (yy * 8).astype(int)) % 2 == 0).astype(np.float32)[:, :, None]
                base += diag * 42.0 * tier_mult

            noise = rng.normal(0, 6.0 + 3.0 * (tier_mult - 0.8), size=(32, 32, 3))
            img = np.clip(base + noise, 0, 255).astype(np.uint8)
            images[idx] = img

            products.append(
                {
                    "product_id": f"PROD-{idx + 1:03d}",
                    "product_name": product_name,
                    "category": cat_name,
                    "base_unit_price": unit_price,
                    "image_idx": idx,
                    "image_file": f"PROD-{idx + 1:03d}.png",
                }
            )
            idx += 1

    return pd.DataFrame(products), images


def generate_transactions(
    rng: np.random.Generator, product_df: pd.DataFrame, n_customers: int = 450
) -> pd.DataFrame:
    """Generate realistic transactions across customer personas (VIP, Loyal, New, Churned)."""
    start_date = pd.Timestamp("2025-01-01")
    end_date = pd.Timestamp("2025-12-31")

    # Assign latent customer archetypes for realistic RFM & Cohort dynamics
    archetypes = rng.choice(
        ["VIP", "Loyal", "New", "Churned"],
        size=n_customers,
        p=[0.14, 0.34, 0.24, 0.28],
    )

    rows = []
    order_counter = 1

    for cid_num in range(1, n_customers + 1):
        customer_id = f"CUST-{cid_num:04d}"
        arch = archetypes[cid_num - 1]

        if arch == "VIP":
            signup_offset = int(rng.integers(0, 90))
            signup_date = start_date + pd.Timedelta(days=signup_offset)
            n_orders = int(rng.integers(8, 16))
            min_day = signup_offset
            max_day = 364
            qty_probs = [0.25, 0.35, 0.25, 0.10, 0.05]
            price_bias = "high"
        elif arch == "Loyal":
            signup_offset = int(rng.integers(0, 180))
            signup_date = start_date + pd.Timedelta(days=signup_offset)
            n_orders = int(rng.integers(4, 9))
            min_day = signup_offset
            max_day = 360
            qty_probs = [0.45, 0.35, 0.15, 0.04, 0.01]
            price_bias = "mid"
        elif arch == "New":
            signup_offset = int(rng.integers(295, 355))
            signup_date = start_date + pd.Timedelta(days=signup_offset)
            n_orders = int(rng.integers(1, 3))
            min_day = signup_offset
            max_day = 364
            qty_probs = [0.65, 0.25, 0.08, 0.02, 0.00]
            price_bias = "mid"
        else:  # Churned
            signup_offset = int(rng.integers(0, 120))
            signup_date = start_date + pd.Timedelta(days=signup_offset)
            n_orders = int(rng.integers(1, 5))
            min_day = signup_offset
            max_day = min(220, signup_offset + 140)
            qty_probs = [0.60, 0.28, 0.08, 0.03, 0.01]
            price_bias = "low"

        # Ensure VIP/Loyal show late-year recent activity + seasonal Q4 uplift
        order_days = rng.integers(min_day, max_day + 1, size=n_orders)
        if arch in ("VIP", "Loyal"):
            order_days[-1] = int(rng.integers(325, 365))

        for day_offset in sorted(order_days):
            order_date = start_date + pd.Timedelta(days=int(day_offset))
            if order_date > end_date:
                order_date = end_date

            # Weight product selection by customer tier
            weights = np.ones(len(product_df), dtype=np.float64)
            if price_bias == "high":
                weights = product_df["base_unit_price"].to_numpy() ** 0.7
            elif price_bias == "low":
                weights = (1.0 / product_df["base_unit_price"].to_numpy()) ** 0.5
            weights /= weights.sum()

            p_idx = int(rng.choice(len(product_df), p=weights))
            prod = product_df.iloc[p_idx]

            unit_price = float(np.round(prod["base_unit_price"] * rng.uniform(0.95, 1.05), -2))
            quantity = int(rng.choice([1, 2, 3, 4, 5], p=qty_probs))
            discount_rate = float(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20, 0.30], p=[0.42, 0.18, 0.18, 0.12, 0.07, 0.03]))
            amount = float(np.round(unit_price * quantity * (1.0 - discount_rate), 0))
            rating_base = 4.5 if arch in ("VIP", "Loyal") else (4.0 if arch == "New" else 3.2)
            rating = float(np.round(np.clip(rng.normal(rating_base, 0.7), 1.0, 5.0), 1))

            rows.append(
                {
                    "order_id": f"ORD-{order_counter:05d}",
                    "customer_id": customer_id,
                    "signup_date": signup_date.strftime("%Y-%m-%d"),
                    "order_date": order_date.strftime("%Y-%m-%d"),
                    "product_id": prod["product_id"],
                    "product_name": prod["product_name"],
                    "category": prod["category"],
                    "unit_price": unit_price,
                    "quantity": quantity,
                    "discount_rate": discount_rate,
                    "amount": amount,
                    "rating": rating,
                    "image_idx": int(prod["image_idx"]),
                    "image_file": prod["image_file"],
                }
            )
            order_counter += 1

    df = pd.DataFrame(rows).sort_values(["order_date", "order_id"]).reset_index(drop=True)
    df["order_id"] = [f"ORD-{i + 1:05d}" for i in range(len(df))]

    # Inject realistic missing values (~3-5% across numeric & categorical columns)
    n = len(df)
    missing_price_idx = rng.choice(n, size=int(n * 0.04), replace=False)
    df.loc[missing_price_idx, "unit_price"] = np.nan

    missing_discount_idx = rng.choice(n, size=int(n * 0.03), replace=False)
    df.loc[missing_discount_idx, "discount_rate"] = np.nan

    missing_rating_idx = rng.choice(n, size=int(n * 0.05), replace=False)
    df.loc[missing_rating_idx, "rating"] = np.nan

    # Inject realistic extreme outliers (~2.2% high-price/bulk-order anomalies) for IQR analysis
    outlier_idx = rng.choice(n, size=int(n * 0.022), replace=False)
    for idx in outlier_idx:
        if rng.random() < 0.55:
            # Bulk B2B spike or pricing error spike
            df.loc[idx, "unit_price"] = float(np.round(rng.uniform(550000, 1250000), -2))
        else:
            df.loc[idx, "quantity"] = int(rng.integers(12, 26))
        if pd.notna(df.loc[idx, "unit_price"]) and pd.notna(df.loc[idx, "discount_rate"]):
            df.loc[idx, "amount"] = float(
                np.round(df.loc[idx, "unit_price"] * df.loc[idx, "quantity"] * (1.0 - df.loc[idx, "discount_rate"]), 0)
            )
        else:
            df.loc[idx, "amount"] = float(np.round(rng.uniform(950000, 2800000), 0))

    return df


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    data_dir = project_root / "data"
    img_dir = data_dir / "product_images"
    img_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(SEED)
    product_df, images = generate_product_catalog(rng)
    orders_df = generate_transactions(rng, product_df, n_customers=460)

    # Save tabular orders CSV
    csv_path = data_dir / "ecommerce_orders.csv"
    orders_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # Save vectorized image array (.npy) and individual PNGs
    npy_path = data_dir / "product_images.npy"
    np.save(npy_path, images)

    for i, fname in enumerate(product_df["image_file"]):
        mpimg.imsave(img_dir / fname, images[i])

    print(f"Generated {len(orders_df):,} orders across {orders_df['customer_id'].nunique()} customers.")
    print(f"Saved CSV: {csv_path}")
    print(f"Saved NumPy image batch: {npy_path} with shape {images.shape}, dtype={images.dtype}")
    print(f"Saved {len(product_df)} PNG files under: {img_dir}")


if __name__ == "__main__":
    main()
