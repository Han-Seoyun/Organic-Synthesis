# 그림과 표의 통합 근거 목록

그림 13종과 표 7종의 근거를 자료 이름별로 찾는다. 그림과 표가 같은 이름을 써도 서로 다른 자료다.
새 실행의 visual_sources.json에서 실제 번호와 캡션을 찾고, tables/visual_sources.json에서 각 파일의 SHA-256을 확인한다.
경로는 이 문서 기준 상대 링크다. [문헌 번호](lidocaine/references.json)는 방법이나 문헌값의 출처다. 자체 계산은 연결한 실행 파일에서 확인한다.
표의 전체 원자료와 발행용 행은 구별한다. 실제 인쇄한 행은 해당 실행의 evidence.json 안에 있는 tables에서 확인한다.

## 그림

### 표적의 두 결합 (target)

유리염기에서 ① 아마이드 C–N, ② 메틸렌과 3차 아민 질소 사이 C–N. 두 위치는 결합 형성 단계에 대응한다.

- 관련 문헌 1
- [inputs/steps.json](lidocaine/inputs/steps.json)
- [references.json](lidocaine/references.json)

### 문헌 두 단계와 Ugi (route)

전통 아마이드 형성 후 치환과 별도 네 성분 Ugi의 주생성물 중심 반응식. Ugi는 3단계가 아니다.

- 관련 문헌 2, 3
- [inputs/steps.json](lidocaine/inputs/steps.json)
- [chemistry/summary.json](lidocaine/chemistry/summary.json)
- [references.json](lidocaine/references.json)

### 대안 네 경로 (alternatives)

AiZynthFinder 추출 5개 중 첫 치환을 제외한 네 후보. 세 성분 총괄식은 단일 단계의 실험 근거가 아니다. 환원은 지방족 아마이드의 C–N을 보존한다.

- 관련 문헌 4
- [inputs/steps.json](lidocaine/inputs/steps.json)
- [chemistry/summary.json](lidocaine/chemistry/summary.json)
- [inputs/routes.json](lidocaine/inputs/routes.json)
- [inputs/forward_checks.json](lidocaine/inputs/forward_checks.json)

### 주경로 전자 이동 (mechanism)

기전 해석. 친핵성 아실 치환에서의 사면체 중간체, SN2 동시 결합 형성·절단과 별도 탈양성자화. 관측 중간체로 단정하지 않는다.

- [chemistry/summary.json](lidocaine/chemistry/summary.json)
- [inputs/steps.json](lidocaine/inputs/steps.json)
- [inputs/run_manifest.json](lidocaine/inputs/run_manifest.json)

### 전구체 유사도와 재고 (stock)

추출 다섯 경로의 전구체 집합 Morgan 유사도와 한 종씩 제외한 일곱 재고 시나리오. 같은 잔여 경로 수의 다섯 시나리오만 묶는다. 재탐색이나 실시간 구매 정보가 아니다.

- 관련 문헌 4
- [stock/similarity.csv](lidocaine/stock/similarity.csv)
- [stock/summary.json](lidocaine/stock/summary.json)
- [inputs/routes.json](lidocaine/inputs/routes.json)

### 모델별 추천 성분과 온도 (conditions)

상위 1위 추가 성분과 FP·Graph 온도. 역할 미지정 성분은 용매로 확정하지 않는다. 1단계 물과 산 염화물 충돌은 FP 3위이고 2단계 휘발 검토와 구별한다.

- 관련 문헌 6, 7
- [inputs/comparison.csv](lidocaine/inputs/comparison.csv)
- [inputs/conditions/raw/askcos_v2_fp_S1.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_S1.json)
- [bonus/epi/summary.csv](lidocaine/bonus/epi/summary.csv)
- [inputs/conditions/raw/parrot.csv](lidocaine/inputs/conditions/raw/parrot.csv)
- [inputs/conditions/raw/askcos_v2_graph_S1.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_S1.json)
- [inputs/conditions/raw/askcos_v2_fp_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_S2.json)
- [inputs/conditions/raw/askcos_v2_graph_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_S2.json)
- [inputs/conditions/raw/askcos_v2_fp_U1.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_U1.json)
- [inputs/conditions/raw/askcos_v2_graph_U1.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_U1.json)
- [inputs/conditions/raw/askcos_v2_fp_A2.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_A2.json)
- [inputs/conditions/raw/askcos_v2_graph_A2.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_A2.json)
- [inputs/conditions/raw/askcos_v2_fp_A3.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_A3.json)
- [inputs/conditions/raw/askcos_v2_graph_A3.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_A3.json)
- [inputs/conditions/raw/askcos_v2_fp_A4.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_A4.json)
- [inputs/conditions/raw/askcos_v2_graph_A4.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_A4.json)
- [inputs/conditions/raw/askcos_v2_fp_A5.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_A5.json)
- [inputs/conditions/raw/askcos_v2_graph_A5.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_A5.json)

### 성분 추가와 검증 분포 (yields)

조건 성분 추가에 따른 DRFP + ExtraTrees 점 추정치 변화(%p)와 별도 검증 3,199건의 관측·예측 분포다. Parrot과 FP는 입력 성분을 공급한다. Ugi의 FP 값은 미기재다. 검증 오차로 개별 순위나 유의성을 판단하지 않는다.

- 관련 문헌 9, 10
- [inputs/comparison.csv](lidocaine/inputs/comparison.csv)
- [inputs/drfp_yield/evaluation.csv](lidocaine/inputs/drfp_yield/evaluation.csv)
- [quant/summary.json](lidocaine/quant/summary.json)
- [inputs/yields/summary.csv](lidocaine/inputs/yields/summary.csv)
- [inputs/yields/raw/drfp_predictions_baseline.json](lidocaine/inputs/yields/raw/drfp_predictions_baseline.json)
- [inputs/yields/raw/drfp_parrot_top.json](lidocaine/inputs/yields/raw/drfp_parrot_top.json)
- [inputs/yields/raw/drfp_askcos_fp_top.json](lidocaine/inputs/yields/raw/drfp_askcos_fp_top.json)

### 검증 오차와 적용 범위 (domain)

DRFP와 중앙값 기준의 전체 MAE 차이는 반올림 전 두 값으로 계산한다. 최대 학습 Tanimoto 구간별 MAE 변화는 비단조다. 별도의 Morgan·DRFP 대조를 이 그림에 귀속하지 않는다.

- 관련 문헌 9, 10
- [quant/summary.json](lidocaine/quant/summary.json)
- [inputs/drfp_yield/evaluation.csv](lidocaine/inputs/drfp_yield/evaluation.csv)
- [inputs/drfp_yield/metrics.json](lidocaine/inputs/drfp_yield/metrics.json)
- [inputs/yields/summary.csv](lidocaine/inputs/yields/summary.csv)

### 문헌 수율과 단계별 추정 (literature_yield)

Ugi 모델 추정과 문헌 분리수율 [3], 전통 경로 단계별 모델 추정, [2]가 재인용한 기존 연구의 전체 수율. 조건이 다른 사례의 서술 비교이며 검증 오차 그래프가 아니다.

- 관련 문헌 2, 3
- [quant/summary.json](lidocaine/quant/summary.json)
- [quant/literature_yield.csv](lidocaine/quant/literature_yield.csv)
- [references.json](lidocaine/references.json)

### 전이점과 부분전하 (properties)

EPI Suite 순물질 전이점과 2단계 FP 에탄올·Graph DCM 성분의 온도 [6], 중간체와 리도카인의 치환 전후 PM7 부분전하를 비교한다. [6]은 ASKCOS 예측에만 해당한다. PM6 O–H pKa는 별도 표에 둔다.

- 관련 문헌 6
- [bonus/epi/summary.csv](lidocaine/bonus/epi/summary.csv)
- [inputs/comparison.csv](lidocaine/inputs/comparison.csv)
- [bonus/mopac/results/reactive_center.csv](lidocaine/bonus/mopac/results/reactive_center.csv)
- [inputs/conditions/raw/askcos_v2_fp_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_S2.json)
- [inputs/conditions/raw/askcos_v2_graph_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_S2.json)

### 중간체의 접근 방향 (access)

Discovery Studio 단일 중간체의 측면, 염소 반대편, 염소 방향. 같은 구조의 공간채움 모형과 접근 방향.

- [bonus/discovery/profile.png](lidocaine/bonus/discovery/profile.png)
- [bonus/discovery/back.png](lidocaine/bonus/discovery/back.png)
- [bonus/discovery/front.png](lidocaine/bonus/discovery/front.png)
- [bonus/discovery/xyz.csv](lidocaine/bonus/discovery/xyz.csv)

### 가상점과 원자 거리 (distance)

C12에서 C–Cl 반대쪽 3.0 Å 가상점과 인근 원자 사이의 거리 및 계수 민감도. 중심과 직접 결합 원자를 제외한다. 디에틸아민 질소 위치는 측정하지 않았다.

- [bonus/discovery/distance.json](lidocaine/bonus/discovery/distance.json)
- [bonus/discovery/xyz.csv](lidocaine/bonus/discovery/xyz.csv)

### 다중 초기 구조의 접근성 (ensemble)

별도 RDKit·MMFF94 최적화 구조 27개가 사실상 같은 최소점에 수렴. 축 여유와 40° 원뿔의 97개 표본 방향 비율을 비교한다. 독립 콘포머 27종이나 반응 확률로 표현하지 않는다.

- [ensemble/summary.json](lidocaine/ensemble/summary.json)
- [ensemble/conformers.csv](lidocaine/ensemble/conformers.csv)
- [ensemble/README.md](lidocaine/ensemble/README.md)

## 표

### 전자 이동과 형식전하 (electron_flow)

선정한 두 단계의 결합 변화·전자쌍·형식전하와 시약 역할을 구조에서 해석한다. 중간체의 직접 관측과 구분한다.

- 관련 문헌 2
- [inputs/run_manifest.json](lidocaine/inputs/run_manifest.json)
- [inputs/steps.json](lidocaine/inputs/steps.json)
- [chemistry/summary.json](lidocaine/chemistry/summary.json)

### 주경로 상위 조건 후보 (condition_candidates)

두 단계에서 FP·Graph·Parrot별 세 후보씩 18행. 화학 검토는 후보에 대한 해석이다. 점수는 각 모델 안에서 읽는다.

- 관련 문헌 6, 7
- [inputs/conditions/detail.json](lidocaine/inputs/conditions/detail.json)
- [inputs/conditions/raw/askcos_v2_fp_S1.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_S1.json)
- [inputs/conditions/raw/askcos_v2_graph_S1.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_S1.json)
- [inputs/conditions/raw/askcos_v2_fp_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_fp_S2.json)
- [inputs/conditions/raw/askcos_v2_graph_S2.json](lidocaine/inputs/conditions/raw/askcos_v2_graph_S2.json)
- [inputs/conditions/raw/parrot.csv](lidocaine/inputs/conditions/raw/parrot.csv)
- [inputs/yields/summary.csv](lidocaine/inputs/yields/summary.csv)
- [bonus/epi/summary.csv](lidocaine/bonus/epi/summary.csv)

### 입력에 따른 수율 추정과 원시 출력 (yields)

주경로 두 단계와 Ugi에 대해 반응만 넣은 값과 성분을 추가한 값을 나란히 둔다. 같은 입력만 합치고 Yield-BERT 원시값은 %로 환산하지 않는다.

- 관련 문헌 8, 9, 10
- [inputs/comparison.csv](lidocaine/inputs/comparison.csv)
- [inputs/yields/summary.csv](lidocaine/inputs/yields/summary.csv)
- [inputs/yields/run_manifest.json](lidocaine/inputs/yields/run_manifest.json)
- [inputs/yields/raw/drfp_predictions_baseline.json](lidocaine/inputs/yields/raw/drfp_predictions_baseline.json)
- [inputs/yields/raw/drfp_parrot_top.json](lidocaine/inputs/yields/raw/drfp_parrot_top.json)
- [inputs/yields/raw/drfp_askcos_fp_top.json](lidocaine/inputs/yields/raw/drfp_askcos_fp_top.json)
- [inputs/yields/raw/yieldbert_predictions_baseline.json](lidocaine/inputs/yields/raw/yieldbert_predictions_baseline.json)
- [inputs/yields/raw/yieldbert_parrot_top.json](lidocaine/inputs/yields/raw/yieldbert_parrot_top.json)
- [inputs/yields/raw/yieldbert_askcos_fp_top.json](lidocaine/inputs/yields/raw/yieldbert_askcos_fp_top.json)

### 모델별 설정과 기존 실행 기록 (model_settings)

여섯 과학 모델의 원실행 설정과 결과를 보존한다. 초기 SynthEx 검산과 후속 독립 생성을 구분한다. 재현 시에는 모두 저장 결과를 읽는다.

- 관련 문헌 4, 5, 6, 7, 8, 9, 10
- [inputs/run_manifest.json](lidocaine/inputs/run_manifest.json)
- [inputs/search.log](lidocaine/inputs/search.log)
- [inputs/synthex/status.json](lidocaine/inputs/synthex/status.json)
- [inputs/synthex/comparison.json](lidocaine/inputs/synthex/comparison.json)
- [bonus/synthex/attempts.json](lidocaine/bonus/synthex/attempts.json)
- [bonus/synthex/live-20261215T073751Z/routes.json](lidocaine/bonus/synthex/live-20261215T073751Z/routes.json)
- [bonus/synthex/live-20261215T073751Z/manifest.json](lidocaine/bonus/synthex/live-20261215T073751Z/manifest.json)
- [bonus/synthex/7f412cab4f722e71-comparison.json](lidocaine/bonus/synthex/7f412cab4f722e71-comparison.json)
- [inputs/conditions/provenance.json](lidocaine/inputs/conditions/provenance.json)
- [inputs/conditions/raw/askcos_summary.json](lidocaine/inputs/conditions/raw/askcos_summary.json)
- [inputs/conditions/raw/parrot.csv](lidocaine/inputs/conditions/raw/parrot.csv)
- [inputs/yields/run_manifest.json](lidocaine/inputs/yields/run_manifest.json)
- [inputs/yields/raw/yieldbert_predictions.json](lidocaine/inputs/yields/raw/yieldbert_predictions.json)
- [inputs/drfp_yield/metrics.json](lidocaine/inputs/drfp_yield/metrics.json)
- [inputs/drfp_yield/README.md](lidocaine/inputs/drfp_yield/README.md)
- [DRFP 회귀 설정](../scripts/drfp_yield/model.py)

### 동일 스킬 하네스 비교 (harness)

과거 Solar Pro 4로 동일한 스킬을 전달한 17항목 검토. 16항목 추출, 전체 원고 비교, 현행 재현과 구분한다.

- [bonus/harness/w13/summary.json](lidocaine/bonus/harness/w13/summary.json)
- [bonus/harness/w13/scores.csv](lidocaine/bonus/harness/w13/scores.csv)
- [bonus/harness/w13/comparison.csv](lidocaine/bonus/harness/w13/comparison.csv)
- [bonus/harness/w13/input.txt](lidocaine/bonus/harness/w13/input.txt)
- [bonus/harness/w13/opencode.json](lidocaine/bonus/harness/w13/opencode.json)
- [bonus/harness/w13/pi.json](lidocaine/bonus/harness/w13/pi.json)
- [bonus/harness/w13/feynman.json](lidocaine/bonus/harness/w13/feynman.json)

### 순물질 상과 판정 기준 (phase)

실제 두 단계에 맞춘 16행 중 한쪽이라도 기체나 고체인 물질을 모델별로 묶어 5행으로 제시한다. 별표는 추정 전이점이다.

- 관련 문헌 6
- [inputs/comparison.csv](lidocaine/inputs/comparison.csv)
- [bonus/epi/summary.csv](lidocaine/bonus/epi/summary.csv)
- [bonus/epi/condition_assessment.csv](lidocaine/bonus/epi/condition_assessment.csv)
- [ensemble/epi_temperature_matrix.csv](lidocaine/ensemble/epi_temperature_matrix.csv)

### 양성자 이동과 산성도 (acid_base)

디에틸암모늄의 문헌 pKa에서 비교 산의 pKa를 뺀다. 양성자화 리도카인은 문헌값, Ugi 두 O–H는 PM6 계산값이다.

- 관련 문헌 11, 12, 13
- [bonus/mopac/acid_base/summary.json](lidocaine/bonus/mopac/acid_base/summary.json)
- [bonus/mopac/acid_base/u1_oh_pka.csv](lidocaine/bonus/mopac/acid_base/u1_oh_pka.csv)
- [bonus/mopac/acid_base/raw/u1_acid_pka.out](lidocaine/bonus/mopac/acid_base/raw/u1_acid_pka.out)
- [references.json](lidocaine/references.json)
