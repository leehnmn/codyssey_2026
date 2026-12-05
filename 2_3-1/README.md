# 휴대폰으로 찍은 종이를 똑바르게 펴서 스캔하게 만들기 (Document Scanner)

OpenCV와 NumPy만을 활용하여 비스듬하게 촬영된 문서를 자동으로 검출하고 투시 변환(Perspective Transform) 및 적응형 이진화(Adaptive Thresholding)로 깔끔하게 스캔하는 애플리케이션 및 성능 분석 프로젝트입니다.

> **제약 사항 준수**: PyTorch/TensorFlow/Keras 및 Tesseract OCR을 사용하지 않고 OpenCV·NumPy만으로 구현하였으며, 4꼭짓점 좌표 정렬(`order_points`)은 `scipy.spatial`/`shapely` 없이 순수 NumPy 기하 원리로 직접 구현했습니다.

---

## 1. 프로젝트 구조

```text
document-scanner/
├── main.py                     # CLI / GUI / 웹캠 실행 엔트리포인트
├── src/
│   ├── __init__.py
│   ├── geometry.py             # 순수 NumPy 4꼭짓점 정렬, 종횡비 자동 보정(보너스 2), 투시 변환
│   ├── filters.py              # NumPy 전용 Gaussian Blur (이중 for문 vs 벡터화 벤치마크, 보너스 1)
│   ├── scanner.py              # 5단계 스캔 파이프라인, 트랙바 GUI, 웹캠 모드, PDF 내보내기(보너스 3)
│   ├── eda.py                  # 20장 밝기·히스토그램 탐색적 데이터 분석(EDA)
│   └── evaluate.py             # 20장 일괄 평가, 파라미터 딜레마 스윕, 보너스 벤치마크
├── data/                       # 표준 테스트 이미지 20장 (cv19_test_images)
├── outputs/                    # EDA, 평가 그리드, 파라미터 히트맵, 스캔 PDF 결과물
├── tests/
│   └── test_all.py             # 단위 테스트 (좌표 정렬, 종횡비, NumPy 블러, PDF 내보내기)
├── REPORT.md                   # 20장 정량 평가 및 규칙 기반 한계 분석 보고서
├── requirements.txt
└── README.md
```

---

## 2. 실행 방법

### 환경 설정
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### (1) 대화형 GUI 모드 (5단계 윈도우 + 실시간 트랙바)
이미지 경로를 입력하면 원본 → 전처리 → 엣지 → 윤곽선 → 변환 결과 5개 윈도우와 `Blur Kernel`, `Canny Low/High`, `Adapt Block/C` 트랙바가 실행됩니다.
* **`s` 키**: 현재 스캔 결과(PNG + PDF) 저장
* **`q` 또는 `ESC` 키**: 종료
```bash
python main.py --input "data/06_깔끔한 서비스 이용 신청서-1.png"
# 경로 인자 없이 실행하면 터미널에서 경로 입력 프롬프트 제공
python main.py
```

### (2) 웹캠 실시간 스캔 모드 (선택 기능)
```bash
python main.py --webcam
# 's': 프레임 캡처 및 스캔 PNG/PDF 저장, 'q': 종료
```

### (3) Headless CLI 모드 (GUI 불가 환경 / Colab 대안)
```bash
python main.py --input "data/06_깔끔한 서비스 이용 신청서-1.png" --headless --pdf
```

### (4) 20장 전체 EDA · 정량 평가 · 파라미터 실험 & 테스트 실행
```bash
python -m src.evaluate
python -m unittest discover -s tests -v
```

---

## 3. 핵심 결과 요약

* **20장 정량 평가(기본 설정 `Blur=5, Canny=50/150`)**:
  * 단순 배경+정면 `80%` (4/5), 그림자 `0%` (0/5), 45° 이상 기울어짐 `0%` (0/5), 복잡한 배경 `20%` (1/5) → **전체 25% (5/20)**
  * 상세 원인 분석, 파라미터 딜레마 히트맵, 규칙 기반의 한계 및 학습 기반 접근 가설은 [REPORT.md](REPORT.md)에 정리되어 있습니다.
* **보너스 과제 모두 완료**:
  1. NumPy-only Gaussian Blur 벡터화 **`155.1x` 속도 향상** (`0.4469s -> 0.0029s`, 오차 `8.53e-14`)
  2. 원본 좌표 유클리드 거리 기반 **종횡비 자동 보정**
  3. Pillow 기반 **스캔 PDF 내보내기** (`outputs/scanned_documents_collection.pdf`)
