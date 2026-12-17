# 동일 검증 반응을 이용한 모델 비교

> 실행 위치는 `skill/scripts/lidocaine/holdout/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

오프라인 보고서 재현은 동봉한 evaluation.csv와 summary.json을 사용한다. 원래 DRFP 평가와 새 Morgan 평가의 reaction 문자열과 observed_pct가 3,199행 모두 일치해야 한다. paired.py는 각 행의 절대오차 차이를 생성물 SMILES로 묶고 생성물 3,194개 그룹을 5,000회 복원추출한다. 각 추출에서 반응 수로 가중해 두 모델의 MAE 차이를 계산한다. 시드 3676, 2.5 및 97.5 백분위 사용. 검증셋 변동에 관한 구간이며 재학습 변동은 포함하지 않는다.

- python paired.py 실행 시 paired.json과 paired.png 생성. Matplotlib 맑은 고딕, 10 × 3.4인치, 300 DPI. 기준값은 inputs/drfp_yield/metrics.json, 모델값은 summary.json, 점과 구간은 두 평가 CSV의 observed_pct와 predicted_pct에서 나온다.
- 선택적 재학습은 scikit-learn 1.8.0과 https://github.com/reymond-group/drfp 의 data에 있는 uspto_yields_above.csv, uspto_yields_below.csv가 필요하다. 원본 SHA-256을 먼저 검사한다. python independent.py 데이터폴더 실행. 보고서 동결 자료를 유지하려면 복사본에서 실행한다.
- 정규화 전 SHA-256 순서 첫 16,000종 선택, 유효 범위 확인, 정규화 후 중복 중앙값, 표적 및 중간체 생성물 제외, 제품군 분리. 탈락 3건, 표적 제외 조건 해당 0건. train 12,798, test 3,199. 동일 반응 검증셋을 공유한 별도 지문 모델이다.
