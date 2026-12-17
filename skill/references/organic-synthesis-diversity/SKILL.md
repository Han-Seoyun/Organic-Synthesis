---
name: organic-synthesis-diversity
description: AiZynthFinder, SynthEx 및 관련 경로 산출물에서 출처별 유효·고유 분자, 골격 다양성, 비교 가능 범위와 후속 평가 도달 수를 계산하고 신규성 한계를 기록한다.
---

# 책임

경로/후보 산출물의 화학 구조 모집단과 비교 범위를 정량화한다. 새로운 경로·조건을 예측하거나, 모델 성능·생물학적 타당성을 판정하거나, 보고서 서술을 작성하지 않는다.

## 입력과 고정 정의

입력은 manifest에 등록된 AiZynthFinder/SynthEx 원본 경로, 조건 모델 후보의 반응 성분 구조, 구조 검증 결과와 뒤 단계의 평가 도달 로그다. 각 출처별로 단위를 나눈다: `target_product`, `route_precursors`, `reaction_products`, `condition_agents`, `route_candidates`. 서로 다른 유형을 하나의 분자 모집단으로 합치지 않는다.

가능하면 RDKit을 사용한다. canonical isomeric SMILES는 비교용으로만 기록하고 원본 구조를 보존한다. 먼저 sanitization/parse 성공을 유효 구조로 정의한다. 염/용매 분리, 중성화, tautomer 정규화는 각각 원본 구조를 대체하지 않는 별도 보조 키로만 수행하고 규칙/버전을 기록한다. 오류를 수정해 유효 구조로 세지 않는다.

고유성은 같은 비교 집합 안에서 (1) 원본 분자 단위의 canonical isomeric SMILES, (2) salt-stripped parent가 계산 가능한 경우, (3) Bemis–Murcko scaffold 기준을 구분한다. 비고리/acyclic scaffold는 `ACYCLIC`으로 집계하고 빠뜨리지 않는다. framework/scaffold의 구조적 의미를 혼용하지 않는다.

## 지표와 비교

각 source×population에서 다음을 계산한다.

- 제안 레코드 수, 구조 누락 수, 파싱 실패 수, 유효 구조 수
- 고유 분자 수, 고유 parent 수(가능 시), 고유 Murcko scaffold 수 및 acyclic 수
- 중복률 = 1 − unique valid molecules / valid structure records. 분모 0이면 null.
- route-level은 경로 수와 고유 전구체/중간체 구조를 따로 집계한다.
- 조건 후보의 agent 분자 다양성은 route diversity와 별도 집계한다.
- 모델별 동일 입력/탐색 설정 여부와 비교 가능성, 다른 검색 예산·재고·필터·프롬프트에 따른 범위 차이를 기록한다.
- 경로 후보가 조건 모델, 적용 범위 판정된 수율 모델, 구조 화학 검토 등 각 평가 단계까지 실제 도달한 수를 source별로 센다. 중복 경로의 집계 규칙과 분모를 명시한다.
- 신규성은 내부 산출물끼리의 구조 중복/유사성에 한정한다. 특허 신규성, 문헌상 최초성, 시장 독점성을 주장하지 않는다. 외부 선행기술 검색을 수행하지 않았다면 그 한계를 명시한다.

사용자 지시가 없으면 분자 유사도는 RDKit Morgan fingerprint radius 2, 2048 bits, Tanimoto로 사용하고 파라미터를 고정 기록한다. 평균 pairwise similarity는 유효 고유 분자가 2개 이상일 때만 산출한다. 지표가 계산 불가능하면 `null`과 사유를 둔다.

## 고정 산출물

`03_diversity/diversity_summary.json`만 자체 산출물이다.

```json
{
  "schema_version":"1.0","run_id":"","tool":{"name":"RDKit","version":""},
  "normalization":{"validity":"RDKit sanitization pass","identity_key":"canonical isomeric SMILES","parent_rule":"","scaffold":"Bemis-Murcko; acyclic=ACYCLIC","similarity":{"fingerprint":"Morgan","radius":2,"n_bits":2048,"metric":"Tanimoto"}},
  "populations":[{"source":"","population":"","records_total":0,"missing_structure":0,"parse_failures":0,"valid_records":0,"unique_molecules":0,"unique_parents":null,"unique_scaffolds":0,"acyclic_scaffolds":0,"duplicate_rate":null,"mean_pairwise_similarity":null,"denominator_definition":"","artifacts":[]}],
  "evaluation_reach":[{"source":"","stage":"condition|yield_applicability|chemical_validation|other","reached":0,"eligible_denominator":0,"excluded":0,"deduplication_rule":"","source_artifact":""}],
  "comparability":[{"sources":[],"comparable":false,"reason":"","scope_differences":[]}],
  "novelty_limits":[],
  "warnings":[]
}
```

정수 필드는 실제 재계산한 값만 쓴다. 분모를 정의할 수 없으면 수치 비율은 null이다. 결과 표·구조별 목록은 JSON artifact path로 참조하고 계약 JSON에 대량 구조 목록을 복사하지 않는다.
