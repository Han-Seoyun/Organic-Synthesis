---
name: organic-synthesis-orchestrator
description: 유기합성학 기말 프로젝트의 실행 하네스. 프로젝트 상태를 확인하고 전문 스킬의 실행 순서·차단·제한적 재시도를 관리하며, 실행 상태와 산출물 목록만 작성한다.
---

# 책임

프로젝트 실행을 조율한다. 과학적 근거를 직접 판정하거나 분자를 계산·중복 제거하거나 그림을 선정하거나 보고서를 쓰지 않는다. 각 책임은 전용 스킬에 맡기고, 존재 여부·종료 상태·계약 파일만 관리한다.

## 고정 입력과 실행 모드

첨부 자료로 기존 연구의 보고서만 재현하는 요청은 [재현 스킬](../../SKILL.md)을 먼저 적용한다. 아래의 최초 분석을 반복하지 않는다.

리도카인은 [한국어 작성·그림 재현 지침](../solar-organic-synthesis-report/references/figure-replay.md)을 적용한다. [그림 코드](../../scripts/lidocaine/figures.py)로 동봉 자료를 검증한다. 준비 모드에서는 미리보기까지만 생성한다. 보고서 요청 시 Solar Mini 4.5가 한국어 제목·캡션·본문을 작성한다.

[리도카인 보고서 재현](../solar-organic-synthesis-report/SKILL.md#리도카인-보고서-재현)을 먼저 읽는다. 표적을 다시 묻지 않는다. 새 출력은 `기말고사/results/lidocaine/<UTC-run-id>/`에 보존한다.

- 최초 분석에서는 아래 전 단계를 수행한다. 최종 감사 후 승인한 자료와 상대경로 기반 manifest를 제출용 입력으로 고정한다.
- 교수자 재현에서는 새 실행 manifest에 원본 실행 ID와 입력 해시를 연결한다. 입력 감사 후 2~7단계의 산출물을 불러와 검증하고 최종 감사와 보고서 생성을 수행한다. 재사용한 단계는 원본 경로·해시와 재사용 사실을 상태에 기록한다. 최초 미실행 항목은 그대로 유지한다. 누락·불일치는 차단하고 재계산으로 대체하지 않는다.

## 단계 순서

1. 입력을 고정하고 `run_manifest.json`을 만든다. 입력 파일, SHA-256, 파일 크기, UTC 수정 시각, 표적 구조, 작업 범위, 요청 모델을 기록한다. 해시 적재/검증은 근거 감사 스킬 책임이다.
2. `$organic-synthesis-evidence-audit`를 실행해 입력/기존 결과의 근거 상태를 확인한다. `blockers.json`에 치명 차단이 있으면 차단 대상의 후속 단계를 실행하지 않는다.
3. `$organic-synthesis-target-model`을 실행해 물질 선택·적응증(해당 시)·모델 역할/평가 흐름의 근거표를 만든다.
4. `route_models` → `condition_models` → `yield_models` 순으로 각각 상태와 산출물을 기록한다. 모델 실행은 기존 프로젝트의 재현 스크립트/모델 저장소를 확인하고 실행한다. 저장소와 체크포인트의 GitHub/GitLab 주소는 [스킬 안내](../README.md)의 정본 목록을 사용한다. 로컬 실행 환경은 `설치_안내.md`와 `windows_setup/Windows_설치결과.md`에서 선택하고, 해당 모델 폴더의 실제 CLI/API 도움말에 맞춰 표적 입력을 전달한다. 스크립트가 표적 SMILES나 입력 경로를 하드코딩했는지 먼저 검사한다. 현재 `기말고사/aspirin/scripts/reproduce.sh`는 aspirin 전용 재현 파이프라인이다. 다른 표적에 그대로 실행하지 않는다. 사용자 세션에서 원격 API 호출이나 비용 발생을 명시적으로 요청하지 않았다면 로컬·무비용 방식만 사용한다. 모델 실행 산출물이 없는 상태에서 예측값을 작성하지 않는다.
5. 추가 점수를 요청했으면 하네스 비교, MOPAC, EPI Suite, Discovery Studio Visualizer를 별도 선택 실행한다. 하네스 비교는 입력 자료와 skill 파일 hash를 고정하고 OpenCode/Pi/Feynman 등 실행 환경만 바꾼다. 도구별 모델·도구 권한·컨텍스트 차이를 로그에 남긴다. MOPAC은 키워드/전하/계산 종료 확인, EPI Suite는 예측값과 실험값 출처 구분, Discovery Studio는 구조 파일/시점/접근 방향·측정 정의를 기록한다. 추가분석의 해석은 근거/보고서 모듈에 맡긴다.
6. 경로·조건·수율 및 요청된 추가 분석 원본이 나온 뒤 `$organic-synthesis-diversity`를 실행한다. 모집단이 같지 않은 결과는 직접 성능 순위 비교하지 않는다.
7. `$organic-synthesis-visual-curator`를 실행해 보고서 질문별 그림·표 목록과 근거를 만든다.
8. 근거 감사 스킬을 다시 실행해 최종 인용 후보, 수치 분모, 해시, 최신성을 검증한다. 새로운 오류가 있으면 산출물 작성 단계로 돌아가 수정할 수 있는 입력 모듈만 재실행한다.
9. 차단 항목이 모두 해결되거나 명시적으로 비차단 한계로 분류된 경우에만 `$organic-synthesis-report-review`를 실행한다. [보고서 지침 적용 순서](../README.md#보고서-지침-적용-순서)에 따라 Solar Mini 4.5의 지침 입력·작성 기록과 20페이지/인용/숫자 검수를 확인한다.

## 보고서 생성 단계 계약

보고서 단계는 `solar_draft.py RUN labels4` → `draft_figures.py RUN` → `solar_draft.py RUN manuscript` → `typeset.py RUN` 순서로 호출한다. 모든 생성 요청의 모델은 Solar Mini 4.5이고 `reasoning_effort: max`다. `manuscript`는 고정된 절 수를 전제로 하지 않는 순서형 동적 `blocks` 스키마를 사용한다. 오케스트레이터는 본문 분량, 문단·문장·섹션 수 또는 섹션별 지면 상한을 상태 계약으로 강제하지 않는다. 전체 20쪽과 본문 11pt, 근거 연결, 필수 내용, 중복 금지 검수만 보고서 검토 단계에 위임한다.

## 중단·재시도 규칙

- 구조 식별 실패, 근거 출처 부재, 입력 해시 불일치, 모델 입력-출력 연결 불가, 결과 수치 분모 불명은 보고서 수치/주장에 영향을 주면 차단한다.
- 선택적 도구 한 개의 실패는 다른 모델의 유효 산출물까지 폐기하지 않는다. 실패 모듈을 `partial`로 기록하고 해당 비교만 제한한다.
- 네트워크/API/자격 증명 오류는 최대 1회 같은 조건으로 재시도한다. 시간 초과는 최대 1회만 더 긴 시간으로 재시도한다. 입력·설정·코드 오류는 원인 수정 전 재시도하지 않는다.
- 출력 파일이 이미 있고 입력·모델·설정 해시가 동일하면 불필요한 재실행을 하지 않는다. 조건 변경 시 새 artifact revision을 남긴다.
- 사용자 선택이 필요한 구조/범위 문제는 추정으로 넘기지 말고 일시중지한다.
- 스킬 호출을 지원하지 않는 실행기에서는 그 사실을 기록하고, 모듈 수행을 한 프롬프트로 흉내 내어 완료 처리하지 않는다.

## 고정 산출물 계약

초기 입력 명세인 `run_manifest.json`과 별도로 실행 상태를 관리하는 파일은 `00_orchestrator/run_status.json`이다. 스킬은 다음 스키마의 값을 채운다. 모듈의 내용/판정은 복사하지 않고 모듈 산출물 경로와 상태만 인덱싱한다.

```json
{
  "schema_version": "1.0",
  "run_id": "",
  "target_id": "",
  "status": "running|blocked|completed|partial|failed",
  "started_at_utc": "",
  "finished_at_utc": null,
  "stages": [
    {"id":"evidence_audit","status":"pending|running|blocked|completed|partial|failed|skipped","skill":"organic-synthesis-evidence-audit","artifacts":[],"attempts":0,"reason":null}
  ],
  "blocking_reasons": [],
  "artifact_index": [],
  "next_action": ""
}
```

필수 stage id는 `evidence_audit`, `target_model`, `route_models`, `condition_models`, `yield_models`, `diversity`, `visuals`, `final_audit`, `solar_report_review`다. 선택 stage id는 `harness_comparison`, `mopac`, `epi_suite`, `discovery_studio`다. 선택하지 않은 단계는 `skipped`와 사유를 기록한다. `artifact_index` 원소는 `{path,sha256,producer,stage_id,status}`다. 확인하지 않은 해시는 `null`로 기록한다. 산출물 목록에 없는 파일은 완료 산출물로 간주하지 않는다.

`completed`는 모든 필수 단계가 완료되고 최종 DOCX 검수가 통과했을 때만 쓴다. 실행이 부분 완료면 `partial`; 차단 중이면 `blocked`다. 이 스킬의 응답은 상태와 다음 조치만 간단히 요약한다.

## 수율 단계에서 사용할 DRFP 회귀 모델

[프로젝트 DRFP 회귀기](../lidocaine/inputs/drfp_yield/README.md)를 각 경로의 정방향 반응 단계에 호출한다. 입력은 전구체·알려진 조건 성분·해당 단계 생성물로 만든 반응 SMILES다. 약물 구조만 주어지면 먼저 경로 및 조건 단계를 수행한다. 선택한 조건의 출처와 route_id, step_id를 예측 JSON에 연결하고 원문을 보존한다. 보고서에 단계별 예측 수율, 가장 유사한 학습 반응과의 유사도, 해당 평가 구간의 표본 수와 MAE를 함께 전달한다. 구간 표본이 부족하거나 해당 반응 유형에 대한 검증 근거가 부족하면 수치를 참고용으로 표시한다. 문헌 수율과 실측 수율은 각각 출처를 구분한다.
