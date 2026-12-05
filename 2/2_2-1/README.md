# AI가 어떻게 학습하는지 수학으로 직접 풀어보기 (AI Math Foundations)

NumPy와 Matplotlib만을 사용하여 AI 학습의 수학적 기반(**선형대수, 미적분, 역전파, 최적화, 확률·통계, 정보이론**)을 직접 수식으로 유도하고 코드 및 시각화로 검증한 프로젝트입니다.

> **제약 사항 준수**: PyTorch/TensorFlow/JAX 및 scikit-learn(PCA, 최적화) 없이 순수 NumPy로 모든 알고리즘을 구현하였으며, `np.linalg.eig`는 Power Iteration 결과 검증 용도로만 사용하였습니다. 모든 실험은 `np.random.seed(42)`로 재현 가능하게 고정되어 있습니다.

---

## 1. 프로젝트 구조

```text
ai-math-foundations/
├── src/
│   ├── __init__.py
│   ├── linear_algebra.py       # 회전/스케일링/전단 변환, 행렬식 면적비 검증, Power Iteration, SVD 이미지 압축
│   ├── calculus.py             # 중심차분법 수치 미분/Gradient/Hessian, 등고선-Gradient 수직 시각화
│   ├── optimizer.py            # VanillaGD, Momentum, Adam, NewtonMethod 및 수렴/발산 경로 시각화
│   └── probability_info.py     # 정규분포 PDF, 베르누이 PMF, Softmax, Entropy/KL/Cross-Entropy
├── notebooks/
│   ├── backprop_derivation.ipynb   # 2층 신경망 순전파/역전파 수식 유도, 손계산, NumPy 소수점 4자리 검증
│   └── probability_loss.ipynb      # 확률 분포 비교, Softmax 검증, MSE/CE-MLE 수식 유도, 정보 이론 보너스
├── tests/
│   └── test_all.py             # 전 요구사항 정량 기준 단위 테스트 (7개 테스트)
├── outputs/                    # 모든 시각화 PNG 결과물
├── run_all.py                  # 전체 실험 실행 및 정량 검증 스크립트
├── requirements.txt            # Python 패키지 및 버전 명시
└── README.md
```

---

## 2. 실행 방법

### 환경 준비
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 전체 실험 실행 및 시각화 생성
```bash
python run_all.py
```

### 단위 테스트 실행
```bash
python -m unittest discover -s tests -v
```

### Jupyter Notebook 확인
`notebooks/backprop_derivation.ipynb` 및 `notebooks/probability_loss.ipynb`는 모든 셀 실행 결과와 그래프가 이미 저장되어 있으며, Jupyter로 열어 직접 재실행할 수 있습니다.
```bash
jupyter notebook
```

---

## 3. 요구사항 및 주요 결과 요약

### (1) 선형대수 (`src/linear_algebra.py`)
| 항목 | 구현 내용 | 검증 결과 | 시각화 |
|---|---|---|---|
| **행렬 변환 & 행렬식** | 단위 원(`100`점)과 `meshgrid` 격자에 $R(\pi/4)$, $S(2, 0.5)$, $Sh(1.2)$ 적용 | $\det(A) = 1.0000$, 면적 비율 `1.0000` (오차 `0.000000%`, 기준 `< 1%`) | `outputs/linear_transforms_overview.png`, `transform_*.png` |
| **Power Iteration** | $A = [[4, 1], [1, 3]]$의 최대 고유값·고유벡터 직접 계산 | 18회 수렴 (`tol=1e-8`): $\lambda = 4.6180$, $v = [0.8506, 0.5258]$, `np.linalg.eig` 대비 오차 `0.000000%` (`< 5%`) | `outputs/power_iteration_convergence.png` |
| **SVD 이미지 압축** | $64 \times 64$ Grayscale 이미지에 `k = 10, 50, 100` 저계수 근사 비교 | `k=10`: 에너지 `98.99%` / PSNR `24.92 dB`, `k=50`: `100.00%` / `104.74 dB`, `k=100` (`eff_rank=64`): 무손실 복원 (`MSE=0`) | `outputs/svd_compression.png`, `svd_singular_values.png` |

![Linear Transforms Overview](outputs/linear_transforms_overview.png)
![SVD Compression](outputs/svd_compression.png)

### (2) 미적분 (`src/calculus.py`)
* **수치 미분(중심차분법)**: $f(x) = x^2$, $x = 3$에서 수치 미분 `6.000000` vs 해석적 미분 `6.000000` (절대 오차 `3.93e-11`, 기준 `< 1e-4`).
* **등고선 & Gradient 수직성**: $f(x, y) = x^2 + y^2$의 등고선 위 점들에서 $\nabla f$ 화살표가 등고선 접선에 수직임을 시각적·수치적($\max |\hat{\nabla f} \cdot \hat{t}| = 7.85 \times 10^{-12}$)으로 확인 (`outputs/gradient_visualization.png`).

![Gradient Visualization](outputs/gradient_visualization.png)

### (3) 역전파 수식 유도 및 검증 (`notebooks/backprop_derivation.ipynb`)
* **구조**: 입력 `(2,)` $\to$ 은닉 `(2,)` (Sigmoid) $\to$ 출력 `scalar` (Sigmoid, BCE Loss), 고정 입력 $x=[1, 0]$, $y_{\text{true}}=1$.
* **순전파 검증**: $z_1 = [0.1, 0.3]$, $a_1 = [0.5250, 0.5744]$, $z_2 = 0.6072$, $y_{\text{pred}} = 0.6473$, $L = 0.4350$.
* **역전파 검증**:
  * $\frac{\partial L}{\partial y_{\text{pred}}} = -1.5449$ (`scalar`)
  * $\frac{\partial L}{\partial z_2} = -0.3527$ (`scalar`, 체크포인트)
  * $\frac{\partial L}{\partial W_2} = [-0.1852, -0.2026]$ (`(2,)`)
  * $\frac{\partial L}{\partial a_1} = [-0.1764, -0.2116]$ (`(2,)`)
  * $\frac{\partial L}{\partial z_1} = [-0.0440, -0.0517]$ (`(2,)`, 체크포인트)
  * $\frac{\partial L}{\partial W_1} = [[-0.0440, 0.0], [-0.0517, 0.0]]$ (`(2, 2)`)
* **NumPy 일치 확인**: 모든 중간값 및 기울기가 손계산과 `1e-4` 이내로 일치하며, 수치 미분(중심차분법)과도 `1e-7` 이내로 일치합니다.

### (4) 최적화 (`src/optimizer.py`)
* **수렴 검증 ($f(x,y) = x^2+y^2$, 초기점 `(5, 5)`, `lr=0.1`, 100회)**: Vanilla GD 최종 반경 `1.44e-09` (`< 0.1` 원점 도달 확인, `outputs/gd_convergence.png`).
* **발산 검증 (`lr >= 0.5`)**: $f(x,y) = x^2+y^2$에서 `lr=1.0`은 주기 진동, `lr=1.2`는 발산하며, $f(x,y) = x^2+10y^2$에서는 `lr=0.5`에서 즉시 발산함 확인 (`outputs/gd_divergence.png`).
* **Momentum 비교 (`beta=0.9`)**: 타원형 함수 $f(x, y) = x^2 + 10y^2$ (`lr=0.012`, 60회)에서 Vanilla GD 최종 손실 `1.3549` vs Momentum `0.1936`으로 가속 수렴 확인 (`outputs/gd_vs_momentum_ellipse.png`).
* **[보너스] Adam & Newton's Method**:
  * `Adam(lr=0.25)`은 80회 만에 손실 `0.0044`로 가장 안정적이고 빠르게 수렴 (`outputs/optimizer_comparison_bonus.png`).
  * Hessian 기반 `NewtonMethod`는 4차 항이 포함된 계곡 함수에서 7회 만에 손실 `4.35e-24`의 이차 수렴(Quadratic Convergence) 달성 (`outputs/newton_vs_gd_bonus.png`).

![GD vs Momentum vs Adam](outputs/optimizer_comparison_bonus.png)

### (5) 확률/통계 & 정보 이론 (`notebooks/probability_loss.ipynb`, `src/probability_info.py`)
* **확률 분포 비교**: $\mathcal{N}(0, 1)$ vs $\mathcal{N}(2, 0.5)$ PDF (`outputs/normal_pdf_comparison.png`), $\text{Bernoulli}(0.3)$ vs $\text{Bernoulli}(0.7)$ PMF (`outputs/bernoulli_pmf_comparison.png`).
* **Softmax 검증**: 오버플로우 방지(`z - max(z)`) 적용 후 출력 합과 `1.0`의 차이 `0.00e+00` (`< 1e-6`).
* **MLE 연결 수식 유도**: 가우시안 노이즈 가정 하의 MLE $\equiv$ MSE 최소화, 베르누이/카테고리 분포 가정 하의 MLE $\equiv$ Binary/Categorical Cross-Entropy 최소화 증명 완료.
* **[보너스] 정보 이론**: Shannon Entropy $H(P)$, Cross-Entropy $H(P, Q)$, KL-Divergence $D_{\text{KL}}(P \| Q)$ 직접 구현 및 $H(P, Q) = H(P) + D_{\text{KL}}(P \| Q)$ 검증 (`outputs/information_theory_bonus.png`).
