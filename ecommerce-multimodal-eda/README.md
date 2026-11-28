# E-Commerce Multi-Modal EDA & RFM Customer Segmentation

이커머스 플랫폼의 **멀티모달 데이터**(수치형·범주형·날짜형·텍스트·이미지 배열)를 객체 지향 파이프라인(`DataAnalyzer`)으로 통합 전처리하고, **탐색적 데이터 분석(EDA)**·**통계/상관분석**·**RFM 고객 세분화**·**코호트 리텐션 분석**까지 수행한 데이터 분석 프로젝트입니다.

---

## 1. 프로젝트 개요

- **목표**:
  1. 반복문 없는 **NumPy 벡터 연산**으로 상품 이미지(`32×32×3`)의 통계·히스토그램·엣지 피처를 추출하고 텍스트 파생 변수와 결합합니다.
  2. **객체 지향(OOP) 설계** 기반의 `DataAnalyzer` 클래스(`src/pipeline.py`)로 로드·결측치 대치(GroupBy)·이상치 탐지(IQR)·기술통계·RFM·코호트 로직을 모듈화합니다.
  3. 6종 필수 차트 및 보너스 3종(고급 이미지 피처, 코호트 히트맵, Plotly 인터랙티브 3D 시각화)을 통해 데이터 근거 기반의 **비즈니스 전략 인사이트**를 도출합니다.
- **기술 스택 및 제약 준수**:
  - Python 3.8+ (`numpy`, `pandas`, `matplotlib`, 보너스 3에 한해 `plotly` 허용)
  - 이미지 처리 전용 라이브러리(`OpenCV`, `Pillow`), ML/NLP 라이브러리(`Scikit-learn`, `NLTK`), 자동 EDA 라이브러리(`pandas-profiling`, `sweetviz`) **일체 미사용**

---

## 2. 프로젝트 구조

```text
ecommerce-multimodal-eda/
├── data/
│   ├── generate_dataset.py        # 재현 가능한 멀티모달 데이터셋 생성 스크립트 (Seed=42)
│   ├── ecommerce_orders.csv       # 거래·상품·고객 정형 데이터 (1,951건 × 14컬럼)
│   ├── product_images.npy         # 상품 이미지 4D NumPy 배열 (80, 32, 32, 3), uint8
│   └── product_images/            # 개별 상품 PNG 이미지 80장 (matplotlib.image.imread 호환)
├── notebooks/
│   └── analysis_report.ipynb      # 실행 완료된 전체 EDA · 시각화 · RFM · 코호트 분석 리포트
├── outputs/
│   └── figures/                   # 고해상도 시각화 PNG 산출물 (fig0 ~ fig7)
├── src/
│   ├── __init__.py
│   └── pipeline.py                # DataAnalyzer OOP 분석 파이프라인 모듈
├── tests/
│   └── test_pipeline.py           # 파이프라인 단위 테스트 (unittest 6종)
├── requirements.txt
└── README.md
```

---

## 3. 데이터 설명 및 출처

- **출처 및 라이선스**: 본 저장소의 `data/generate_dataset.py`를 통해 **MIT License** 하에 재현 가능하도록 구축한 멀티모달 이커머스 벤치마크 데이터셋입니다(공개 이커머스 스키마인 Olist / Amazon Retail 구조를 참고하여 5개 카테고리, 80개 상품, 460명 고객의 2025년 연간 1,951건 거래 및 32×32×3 RGB 상품 이미지를 생성).
- **데이터 규모**: `1,951`행 × `14`열 (고객 `460`명, 상품 `80`개, 거래 기간 `2025-01-01` ~ `2025-12-31`)
- **Recency 산정 기준일**: 데이터셋 내 최종 거래일인 **`2025-12-31`**

| 컬럼명 | 데이터 유형 | 설명 | 비고 |
|---|---|---|---|
| `order_id` | 범주/식별자 | 주문 고유 ID (`ORD-00001` ~) | 1,951건 |
| `customer_id` | 범주/식별자 | 고객 고유 ID (`CUST-0001` ~ `CUST-0460`) | RFM 기준 키 |
| `signup_date` | 날짜형 | 고객 가입일 (`2025-01-01` ~ `2025-12-21`) | 코호트 참고 정보 |
| `order_date` | 날짜형 | 주문 발생일 (`2025-01-01` ~ `2025-12-31`) | 시계열·RFM·코호트 기준 |
| `product_id` | 범주/식별자 | 상품 고유 ID (`PROD-001` ~ `PROD-080`) | 80개 상품 |
| `product_name` | **텍스트** | 상품명 (`"프로 무선 헤드폰 시그니처 에디션"` 등) | `word_count`, `char_length` 추출 |
| `category` | **범주형** | 상품군 (`Electronics`, `Fashion`, `Home & Living`, `Beauty`, `Sports`) | 5개 그룹 |
| `unit_price` | **수치형** | 상품 단가 (KRW) | 결측 77건(3.95%) · IQR 이상치 포함 |
| `quantity` | **수치형** | 주문 수량 | 대량 주문 이상치 포함 |
| `discount_rate` | **수치형** | 할인율 (`0.0` ~ `0.30`) | 결측 58건(2.97%) |
| `amount` | **수치형** | 최종 결제 금액 (`unit_price * quantity * (1 - discount_rate)`) | IQR 이상치 142건(7.28%) |
| `rating` | **수치형** | 고객 평점 (`1.0` ~ `5.0`) | 결측 97건(4.97%) |
| `image_idx` / `image_file` | **이미지(배열)** | `product_images.npy` 인덱스 및 PNG 파일명 | `(80, 32, 32, 3)` RGB 배열 매핑 |

---

## 4. 비즈니스 인사이트 (RFM · 코호트 · 멀티모달 분석 기반)

### [인사이트 1] 핵심 충성 고객(VIP·Loyal) 집중 매출 구조 및 전용 락인 전략
- **(근거)** RFM 분석 결과(`outputs/figures/fig3_bar_category_rfm.png`), 전체 고객 460명 중 **`VIP`(85명, 18.5%)**는 평균 구매 빈도 **8.2회**, 평균 누적 구매액 **1,669,834원**으로 전체 매출의 **41.4%**를 차지하며, **`Loyal`(90명, 19.6%)**과 합산할 경우 상위 **38.1%의 고객이 전체 매출의 69.7%**를 견인하고 있습니다.
- **(실행)** **`VIP` 및 `Loyal` 세그먼트(175명)**를 대상으로 → 무료 익일 배송, 분기별 전용 멤버십 시크릿 할인(10~15%), 고단가 `Electronics`·`Sports` 신상품 선공개 혜택을 제공하는 **VIP 티어 락인 프로그램**을 운영 → 상위 세그먼트의 연간 이탈률을 5%p 이상 낮추고 객단가(AOV) **12% 추가 상승**을 기대할 수 있습니다.
- **(검증)** VIP·Loyal 고객 이탈 시 실제 순이익 감소 규모를 정밀 산출하기 위해서는 상품별 원가율(마진율) 데이터와 고객별 반품/교환 이력 데이터가 추가로 필요하며, 현재의 매출액 기준만으로는 순수 생애가치(Net LTV) 과대 추정 가능성이 존재합니다.

### [인사이트 2] 전체 40%를 차지하는 이탈 위험군(Churned) 재활성화 및 신규 고객 전환 전략
- **(근거)** **`Churned` 세그먼트**는 전체 고객의 **40.0%(184명)**로 가장 큰 비중을 차지하고 있으며 평균 미구매 경과일(Recency)이 **170.2일**(약 5.7개월)에 달합니다. 또한 코호트 분석(`outputs/figures/fig7_cohort_retention_heatmap.png`)에서 초기 코호트의 익월(M+1) 재구매율이 **27.0%~56.2%**로 변동폭이 크고, **`New` 세그먼트(101명, 22.0%)**의 평균 구매 빈도가 **1.5회**에 머물러 있습니다.
- **(실행)** **`Churned`(184명)** 대상으로는 마지막 구매 카테고리 맞춤형 **컴백 15% 할인 쿠폰 + 7일 한정 무료배송** 리타게팅 캠페인을 집행하고, **`New`(101명)** 대상으로는 첫 구매 후 **14일·30일 시점 연관 상품 추천 자동화 메시지**를 발송 → `Churned`의 **10% 재활성화** 및 `New`의 2차 구매 전환율 **15%p 향상**을 기대할 수 있습니다.
- **(검증)** 미구매 고객의 이탈 원인이 가격 민감도 때문인지 품질·배송 불만(`rating` 저하) 또는 경쟁사 이탈 때문인지 구분하려면 이탈 설문 데이터, 장바구니 이탈 로그, 채널별 유입(CAC) 데이터가 추가로 필요합니다.

### [인사이트 3] 연말 성수기 수요 집중 및 멀티모달(이미지·텍스트) 상품 티어링 최적화
- **(근거)** 월별 시계열 분석(`outputs/figures/fig6_line_monthly_trend.png`)에서 매출은 1월 **5.29백만 원(30건)**에서 11월 **37.34백만 원(215건)**, 12월 **71.19백만 원(412건)**으로 연말 Q4에 폭발적 성수기 패턴을 보였습니다. 또한 멀티모달 상관행렬(`outputs/figures/fig4_heatmap_correlation.png`)에서 상품 단가(`unit_price`)는 이미지 대비(`img_std`, **r = +0.648**)·엣지 강도(`img_edge_mean`, **r = +0.612**)·상품명 길이(`char_length`, **r = +0.318**)와 양의 상관을, 이미지 평균 밝기(`img_mean`, **r = -0.667**)와는 음의 상관을 보였습니다.
- **(실행)** **`Electronics`(총매출 128.3백만 원, 전체 1위) 및 `Sports`(70.5백만 원, 2위)** 카테고리 머천다이저(MD) 팀을 대상으로 → Q4(10~12월) 성수기 직전 고대비 스튜디오 썸네일 교체 및 스펙 중심의 상세 상품명(4단어·20자 이상) 표준화 가이드를 적용 → 고단가 상품군의 상세 페이지 클릭률(CTR) **10% 이상 개선** 및 성수기 객단가 상승을 기대할 수 있습니다.
- **(검증)** 현재 데이터에서는 이미지 통계(`img_mean`, `img_std`)와 단가의 상관이 카테고리 간 가격 차이(예: `Electronics` vs `Beauty`)에 의한 교락 효과(Confounding)일 수 있으므로, 동일 카테고리 내 노출 대비 클릭률(CTR)·전환율(CVR) A/B 테스트 데이터가 추가로 필요합니다.

---

## 5. 실행 방법

### 1) 의존성 설치
```bash
pip install -r requirements.txt
```

### 2) 단위 테스트 실행 (6개 핵심 검증)
```bash
python -m unittest discover -s tests -v
```

### 3) 파이프라인 단독 실행 (Python OOP 모듈)
```python
from src.pipeline import DataAnalyzer

analyzer = DataAnalyzer(
    data_path="data/ecommerce_orders.csv",
    image_array_path="data/product_images.npy",
    image_dir="data/product_images",
)
analyzer.load_data()
analyzer.extract_image_features(downsample_step=1, include_advanced=True)
analyzer.extract_text_features(text_col="product_name")
analyzer.handle_missing_values(strategy="group_median", group_col="category", target_cols=["unit_price", "discount_rate"])
analyzer.handle_missing_values(strategy="group_mean", group_col="category", target_cols=["rating"])
analyzer.handle_outliers(column="amount", threshold=1.5, method="clip")

rfm = analyzer.calculate_rfm(customer_col="customer_id", date_col="order_date", amount_col="amount")
cohort = analyzer.calculate_cohort_retention()
print(analyzer.get_summary())
```

### 4) 전체 분석 리포트 노트북 실행
```bash
jupyter notebook notebooks/analysis_report.ipynb
```
> `notebooks/analysis_report.ipynb`에는 모든 코드 셀의 실행 결과와 시각화 차트가 이미 저장되어 있어 별도 실행 없이도 GitHub에서 바로 열람할 수 있습니다.
