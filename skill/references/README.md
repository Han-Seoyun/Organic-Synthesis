# AI 신약 유기합성 기말 프로젝트 스킬 모음

## 보고서 재현

폴더 구조를 유지한 채 `skill` 전체를 첨부하고 다음과 같이 요청한다. 압축 파일이라면 내부 파일을 열 수 있는 환경에서 사용한다.

> 첨부한 skill을 읽고 리도카인 기말보고서를 재현해 줘. 원고 작성과 검토는 Upstage Solar Mini 4.5 MAX로 진행하고, 완성된 한국어 DOCX를 반환해 줘.

표적은 리도카인 유리염기다. 실험 자료, 구조 그림, 모델 정보와 작성 기준이 포함되어 있어 이전 보고서나 별도 물질 입력은 필요하지 않다. 기존 연구 결과로 새 원고를 작성하며 합성 모델을 다시 학습하지 않는다.

실행 환경은 첨부 파일 읽기, 코드 실행, DOCX 저장과 Upstage API 접속을 지원해야 한다. 사용자 본인의 Upstage 인증 정보는 환경의 비밀 설정에만 등록한다. API 이용료가 발생할 수 있다. 키를 대화나 제출 자료에 넣지 않는다.

[보고서 재현 스킬](../SKILL.md)에서 시작한다. 아래 연구 절차는 최초 분석의 기록이다.

## 실행 순서

[오케스트레이터](organic-synthesis-orchestrator/SKILL.md)를 호출하면 [리도카인 고정 표적과 재현 기준](solar-organic-synthesis-report/SKILL.md#리도카인-보고서-재현)을 적용한다. 아래는 최초 분석 순서다. 교수자 재현에서는 승인된 분석 자료를 재사용한다. 실행 폴더에 `run_manifest.json`을 만들고 전 단계의 상태를 `00_orchestrator/run_status.json`에 기록한다. 아래 순서는 실행 순서이며 폴더 번호는 담당 모듈을 나타낸다.

| 순서 | 단계 ID | 담당 및 인계 자료 |
|---|---|---|
| 1 | `evidence_audit` | [근거 감사](organic-synthesis-evidence-audit/SKILL.md)에서 입력·기존 결과의 해시와 누락을 확인한다. 계획 중인 모델은 `planned`로 구분한다. |
| 2 | `target_model` | [표적·모델 검토](organic-synthesis-target-model/SKILL.md)에서 선정 이유와 모델 역할을 `claim_evidence.csv`에 연결한다. |
| 3 | `route_models` | AiZynthFinder·SynthEx의 경로, 단계별 구조와 실패 기록을 보존한다. |
| 4 | `condition_models` | ASKCOS·Parrot의 조건 후보와 순위·단위를 경로 및 단계 ID에 연결한다. |
| 5 | `yield_models` | rxn_yields·[DRFP 회귀기 검증](lidocaine/quant/README.md)의 예측 수율과 적용 한계를 같은 단계에 연결한다. |
| 선택 | `harness_comparison` | 동일한 입력과 스킬로 OpenCode·Pi·Feynman 등의 결과 차이를 비교한다. |
| 선택 | `mopac` | 양자 계산 결과를 근거로 추가 분석한다. |
| 선택 | `epi_suite` | 녹는점·끓는점과 반응 온도로 물질 상태를 검토한다. |
| 선택 | `discovery_studio` | Visualizer에서 3차원 구조와 반응물 접근성을 검토한다. |
| 6 | `diversity` | [다양성 검토](organic-synthesis-diversity/SKILL.md)에서 출처별 유효·고유 구조와 평가 도달 수를 집계한다. |
| 7 | `visuals` | [시각자료 선정](organic-synthesis-visual-curator/SKILL.md)에서 경로별 구조 이미지와 표·캡션을 선정한다. |
| 8 | `final_audit` | 근거 감사를 다시 수행해 수치·인용·분모·해시와 남은 차단 사유를 확인한다. |
| 9 | `solar_report_review` | [보고서 작성·검수](organic-synthesis-report-review/SKILL.md)에서 Solar Mini 4.5 작성 기록과 최종 문서를 검수한다. |

선택 단계는 추가 점수 항목이다. 실행하지 않은 항목에는 `skipped`와 사유를 기록한다. 모델별 입력·출력은 [실행 지침](solar-organic-synthesis-report/references/models.md)을 따르고 원본과 로그를 산출물 목록에 등록한다.

## 보고서 지침 적용 순서

1. [기말 과제와 제출 기준](../SKILL.md)을 우선한다.
2. [프로젝트 보고서 검수 스킬](organic-synthesis-report-review/SKILL.md)이 승인 자료, 작성 모델, 재작성과 발행 여부를 관리한다.
3. [유기합성학 Solar 지침](solar-organic-synthesis-report/SKILL.md)은 과목별 내용과 모델 해석을 정한다.
4. [공통 Solar 지침](solar-report/SKILL.md)은 문체·서식·그림·재현 기록에 적용한다.

충돌하면 위 순서를 따른다. 공통 지침의 OpenCode는 이 과제에서 사용할 수 있는 하네스 중 하나다. 어떤 하네스에서도 작성 모델은 Solar Mini 4.5로 고정한다. 과목 지침의 3차원 분석 절은 해당 추가 분석을 수행할 때 적용한다.

## 실행 입력

`run_manifest.json` 최소 계약:

```json
{
  "schema_version":"1.0","run_id":"","created_at_utc":"","target":{"name":"","input_type":"smiles|inchi|sdf|mol|name","input_value":"","canonical_isomeric_smiles":"","formal_charge":null,"stereochemistry":"","selection_rationale":""},
  "scope":{"core_stages":["route","conditions","yield"],"bonus_stages":[]},
  "inputs":[{"path":"","sha256":"","size_bytes":null,"mtime_utc":null,"role":"raw|model|config|reference|structure|script"}],
  "models":[{"name":"","repository":"","revision":"","checkpoint":"","config":"","status":"planned|used|not_run|failed"}],
  "environment":{"os":"","python":"","tools":{}},"cutoff_at_utc":""
}
```

해시를 실제 계산하지 않았다면 임의 값을 쓰지 않는다. 기존 경로의 출력을 현재 실행 증거로 재사용할 때는 원본 시각과 해시를 기록하고, 재실행 결과와 분리한다.

## 실행 디렉터리 규약

각 실행은 새 폴더에서 수행한다. 예: `기말고사/results/<표적-slug>/<UTC-run-id>/`. 과거 실행 결과를 덮어쓰지 않는다. `run_manifest.json`은 표적 입력, 구조, 입력 파일 목록, SHA-256, 실행 모델/버전, 기준 시각을 담는다. 모든 산출물은 이 실행 폴더 안에 생성한다.

```text
<run>/
  run_manifest.json
  00_orchestrator/run_status.json
  01_evidence_audit/evidence_index.json
  01_evidence_audit/blockers.json
  02_target_model/claim_evidence.csv
  03_diversity/diversity_summary.json
  04_visuals/visual_manifest.json
  05_report/solar_instruction.md
  05_report/report_draft.docx
  05_report/report.docx
  05_report/review.json
  05_report/failed_items.md
```

## 과제 맥락과 적용 원칙

- 핵심 실험은 선택한 표적 약물의 합성 경로, 반응 조건, 적용 가능한 수율 분석을 취합해 실험 검토 결론을 내는 것이다.
- 경로 저장소: [AiZynthFinder](https://github.com/MolecularAI/aizynthfinder), [SynthEx submission](https://github.com/schwallergroup/synthex/tree/submission).
- 조건 저장소: [ASKCOS context_recommender](https://gitlab.com/mlpds_mit/askcosv2/context_recommender), [Parrot](https://github.com/wangxr0526/Parrot).
- 수율/지문 저장소: [rxn_yields](https://github.com/rxn4chemistry/rxn_yields), [DRFP](https://github.com/reymond-group/drfp). DRFP 자체는 수율 회귀기가 아니다.
- 보고서는 Solar Mini 4.5가 생성한다. Solar가 쓸 수 없는 경우 다른 모델로 대신 초안을 쓰지 말고 차단 사유를 기록한다.
- 보고서는 최대 20페이지이며 DOCX 한 개만 제출한다. 각 경로는 분자 구조 이미지로 보여주고, AI 추론·문헌값·실측값을 구분한다.
- 모델 예측 실패, 화학적으로 부적절한 후보, 적용 범위 밖 수율, 미실행 도구는 삭제하지 않고 결과와 한계를 기록한다.
- 추가 분석은 하네스별 결과 비교, MOPAC, EPI Suite, Discovery Studio Visualizer다. 해당 도구가 실제 수행되지 않으면 완료로 표기하지 않는다.
- 질병-표적 근거는 선정 약물의 적응증/표적을 설명할 때만 다룬다. 그 근거는 합성 가능성이나 반응 조건의 증거가 아니다.

## 연구 재검증
- skill/scripts/lidocaine/chemistry/analyze_reactions.py는 inputs/steps.json에서 반응물과 생성물의 원자수 및 전하를 확인한다. mechanism.png는 교안 9주차 PDF 83쪽의 전자쌍·전하·결합·조건 역할을 반영한다.
- skill/scripts/solar-organic-synthesis-report/route_study.py는 inputs/routes.json의 children, metadata, in_stock 및 forward_checks.json의 products, scores를 사용한다. 추출 순서를 유지해 5개 전구체 집합의 Morgan Tanimoto와 7개 단일 제외 시나리오를 계산한다. stock/similarity.csv, summary.json, stock.png에 저장한다. 맑은 고딕, 11×4.4인치, 300 DPI, Blues와 청록색을 사용한다.
- lidocaine/quant/figure_manifest.json 및 ensemble/README.md에 입력 열, 정렬, 단위와 재계산법을 기록했다. PM7 재실행은 별도 MOPAC 실행 파일이 필요하다. 보고서 재현은 저장된 결과를 사용한다.
- lidocaine/paper는 세 하네스의 동일 입력 원고 실험 원본 및 필드 검사 결과다. 기존 bonus/harness의 16개 사실 추출과 분리한다. 하네스 재실험은 별도 유료 작업이며 보고서 재현 범위에서 제외한다. 동봉된 실험 당시 입력은 paper/input.txt다. 스킬 변경 후 재실행 시 입력 해시를 구별한다.
- 모든 추가 연구 경로는 skill/references/lidocaine 기준이다. 보관 원본 comparison.csv의 마지막 반응명은 역사적 오류이며 공개용 해석은 chemistry/summary.json과 evidence_data.py의 아마이드 환원으로 고정한다.

## 동결 자료와 경로

- 모델 추론을 다시 하는 경우에만 [DRFP 별도 환경](lidocaine/inputs/drfp_yield/README.md)이 필요하다. 최상위 보고서 재현은 모델 가중치를 로드하지 않는다.
- 과거 하네스 입력과 원응답에 포함된 `skill/lidocaine/`은 당시 파일 이름이다. 현재 데이터는 `skill/references/lidocaine/`, 코드는 `skill/scripts/lidocaine/`에 있다. 당시 입력 문자열은 세 하네스의 공통 해시를 검증하기 위해 보존한다.
- [기존 EPI 목록](provenance/epi/manifest.json)과 [기존 Discovery Studio 목록](provenance/discovery/hashes.json)은 이전 경로의 기록이다. 현재 검증 목록은 코드 위치와 안내문 변경을 반영했다. 원시 응답·구조 좌표·그림·결과표는 유지했다.
- 재현 환경에서는 `--check`로 확인한 뒤 필요한 경우에만 `--generate`를 호출한다. 초기 분석 도구의 재실행은 동결 자료가 변경될 수 있으므로 별도 복사본에서 수행한다.

## 현재 리도카인 원자료 검사

[08번 대조 기록](08-audit.md)과 [근거표 구성](../scripts/solar-organic-synthesis-report/course_tables.py)을 참조한다. 프로젝트 루트에서 `python -B skill/scripts/reproduce.py --export-evidence`를 실행하면 모델을 호출하지 않고 `results/lidocaine/evidence-*/tables/`에 표 10종, 전체 후보 CSV·JSON, 반응식과 설정 근거, 수율 적용 범위, SHA-256 목록을 만든다. 기존 실행 기록을 덮어쓰지 않는다. 전체 근거표 10종은 보존한다. 본문에는 선별한 표 7종과 필수 그림 13개를 넣는다. 과목의 일괄 수량 제한으로 해석하지 않는다.
