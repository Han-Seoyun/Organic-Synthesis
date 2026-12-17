---
name: organic-synthesis-evidence-audit
description: 유기합성 프로젝트 근거 manifest와 파일 해시, 최신성, 필수 누락, 수치 분모와 출처 연결을 검사해 검증된 근거 인덱스 및 차단 목록을 만든다.
---

# 책임

근거 파일의 출처·무결성·최신성·필수 항목 완결성·수치 재현 가능성을 감사한다. 화학 타당성, 질병 근거, 모델 성능 해석, 분자 다양성 계산, 그림 선택, 문서 문장 작성은 하지 않는다.

## 입력과 기준

`run_manifest.json`, 관련 원본 JSON/CSV/로그, 구조 파일, 모델 설정/버전, 검증 표, 사용자 제공 자료를 읽기 전용으로 검사한다. 원본을 수정하거나 정규화해 덮어쓰지 않는다. Manifest에는 최소 표적 ID, 구조 입력과 hash, 프로젝트 시각, 데이터·모델 입력 경로, 도구 버전, 결과 경로가 있어야 한다.

필수 모델 근거는 AiZynthFinder, SynthEx, ASKCOS context_recommender, Parrot, rxn_yields, DRFP에 대해 각각 실행 상태·저장소·revision/checkpoint·입력·출력·log다. 실행되지 않은 모델은 누락이 아니라 `not_run`과 근거가 명시되어야 한다. MOPAC/EPI Suite/Discovery Studio/하네스 비교는 요청되었거나 보고서에서 사용했을 때만 필수다.

## 감사 규칙

1. 파일 경로, 바이트 크기, SHA-256, 수정 시각(UTC), manifest 등재 여부를 계산한다. 선언 해시와 다르면 `hash_mismatch`로 차단한다. 실제 수행하지 않은 해시/수정 시각 검사를 완료라고 하지 않는다.
2. 동일 파일명이 여러 실행에 있으면 경로와 해시로 구별한다. 현재 입력 기준 시각보다 이후에 생성된 파일, 오래된 결과 재사용, 모델 revision 또는 설정 불일치를 탐지해 표시한다.
3. 필수 입력·출력·로그·검증표가 빠졌는지 확인한다. 모델의 `completed` 주장이 있어도 입력과 원본 출력/종료 로그가 없으면 `unsupported_status`로 분류한다.
4. 숫자 주장마다 원본 파일·행/JSON 경로·계산식을 확인한다. 건수는 분모, 제외 수, 결측 수, 필터 조건, 단계(입력/유효/고유/평가)를 구분한다. 동일 표의 분자·분모가 일치하지 않거나 denominator가 재계산 불가하면 차단한다.
5. 경로 수·해결 경로 수·조건 후보 수·유효/고유 분자 수·수율 검증 표본 수·MAE/RMSE/R²의 split 규모를 원본에서 재계산 가능할 때에만 검증 완료로 둔다. 모집단 정의가 다르면 합산/직접 비교를 차단한다.
6. 최신성은 고정 기준 시각 대비 시간으로 기록한다. 정보가 변할 수 있는 주장(모델 최신 버전, API 응답, 시판/stock)은 조회일이 없으면 최신성 미검증이라고 표기한다. 단순 파일 수정 시각을 자료 최신성의 증거로 쓰지 않는다.
7. 감사는 자동 품질 확인이지 과학적 사실성 보증이 아니다. 화학적/생물학적 해석은 해당 전문 스킬에 맡긴다.

## 차단 심각도

- `blocker`: 제출 보고서의 표적/분자/출처/숫자/재현 주장에 직접 영향. 해결 또는 명시적 제외 전 Solar 초안 승인 금지.
- `warning`: 영향은 있으나 출처와 한계를 투명하게 적으면 보고서 진행 가능.
- `info`: 보존/개선 권고.

## 고정 산출물

1. `01_evidence_audit/evidence_index.json`
2. `01_evidence_audit/blockers.json`

`evidence_index.json` 스키마:

```json
{
  "schema_version":"1.0","run_id":"","audited_at_utc":"","manifest_path":"","manifest_sha256":"",
  "status":"pass|pass_with_warnings|blocked",
  "evidence":[{"id":"E001","path":"","sha256":"","size_bytes":0,"mtime_utc":"","manifested":true,"source_type":"raw|log|model|structure|table|literature","freshness":"current|stale|unknown","claims_supported":[],"numeric_denominators":[],"audit_status":"verified|warning|blocked"}],
  "numeric_checks":[{"claim_id":"","numerator":null,"denominator":null,"exclusions":null,"formula":"","source_path":"","source_locator":"","recomputed_value":null,"reported_value":null,"status":"verified|warning|blocked"}],
  "missing_items":[],"warnings":[]
}
```

`blockers.json` 스키마:

```json
{"schema_version":"1.0","run_id":"","status":"clear|blocked","blockers":[{"id":"B001","severity":"blocker","code":"","artifact_or_claim":"","reason":"","evidence":"","resolution_required":""}]}
```

감사 중 계산하지 못한 값은 `null`로 두고 이유를 쓴다. 통과/차단은 과학적 품질의 승인을 뜻하지 않는다.
