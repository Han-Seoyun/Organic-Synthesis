---
name: organic-synthesis-target-model
description: 선택한 약물·표적 물질의 선정 이유와 질병-표적 근거(해당 시), 유기합성 모델의 역할·평가·선별 흐름을 출처와 함께 주장-근거 표로 정리한다.
---

# 책임

선정 물질의 정체와 선정 이유, 질병/치료 표적 근거가 필요한 경우의 제한된 근거, 합성 도구들이 담당한 모델 역할·평가·후보 선별 흐름을 근거별 주장으로 구조화한다. 새 합성경로를 예측하거나 수율/다양성을 계산하거나 보고서를 작성하지 않는다.

## 해석 범위

- 입력 약물/물질이 치료제면 승인 적응증, 생물학적 표적/기전, 선정 동기를 신뢰 가능한 1차 자료/공식 라벨/원 논문에서 확인한다. 자료가 없거나 표적이 불확실하면 미확인으로 표시한다.
- 질병-표적 설명은 약물의 생물학적 맥락이다. 해당 근거를 화학적 합성 가능성·조건·수율의 근거로 사용하지 않는다.
- 비약물/교육용 기질이면 질병-표적 항목을 `not_applicable`로 두고 구조의 반응성/교안 연결/모델 입력 적합성 등 실제 선정 이유만 출처와 함께 정리한다.
- 경로 도구의 자동 출력은 모델 역할의 증거다. 구조적으로 유효한 경로, 평가 성능, 재고 도달은 각각 별도 주장으로 검증한다.

## 주장 생성 및 평가

각 주장은 확인 가능한 단일 문장으로 만들고 주장 ID를 부여한다. 주장 유형: `compound_identity`, `selection_rationale`, `indication`, `biological_target`, `model_role`, `model_evaluation`, `screening_flow`, `failure_or_limit`.

각 행에는 정확한 근거 locator(파일과 JSON path/CSV 행/페이지/DOI 또는 URL), 근거 유형, 직접성, 자료 날짜, 모집단·분모, 불확실성, 과장 방지용 caveat를 넣는다. 검색 결과 요약만으로 원 논문 내용을 주장하지 않는다. 지원 자료를 읽지 못하면 주장을 쓰지 않고 gap으로 남긴다.

합성 모델 흐름은 다음 역할로 분리해 근거를 연결한다.

- AiZynthFinder: template/policy 기반 retrosynthesis와 stock/leaf 평가
- SynthEx: 도구·언어모델을 엮은 전략 기반 경로 제안/검증
- ASKCOS context recommender, Parrot: 반응 입력으로 조건 후보 생성
- rxn_yields: 해당 체크포인트가 지원하는 범위 내 수율 회귀
- DRFP: 반응 fingerprint 생성이며 회귀기 자체가 아님

설치/코드 저장소가 존재하는 사실을 예측 성능 근거로 삼지 않는다. 성능은 원 논문·공개 평가·프로젝트의 실제 검증 split을 구분한다. 분모와 benchmark가 다른 지표를 나란히 성능 우열로 결론 내리지 않는다. 선택 흐름은 실행된 후보 수 → 유효 출력 → 구조 검증 통과 → 후속 조건/수율 분석 도달 수로 이어질 때만 단계별 수치를 연결한다.

## 고정 산출물

`02_target_model/claim_evidence.csv`만 자체 산출물로 쓴다. UTF-8 CSV이며 다음 헤더와 순서를 고정한다.

```text
claim_id,claim_type,claim,entity,source_id,source_locator,source_date,evidence_type,directness,population,numerator,denominator,uncertainty,caveat,status
```

`status`는 `supported|partially_supported|not_supported|not_applicable|not_verified`. 지원되지 않는 주장을 `supported`로 둘 수 없다. `denominator`가 없는 일반 정성 주장은 빈 값이며 0으로 쓰지 않는다. 검토할 외부 출처 목록/조회 일자는 `source_locator`와 `source_date`에 기록한다.
