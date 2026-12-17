---
name: organic-synthesis-visual-curator
description: 유기합성 보고서의 핵심 질문마다 가장 읽기 쉬운 기존 그림·표를 선택하고, 중복 제거 및 근거가 연결된 캡션 자료를 고정 manifest로 만든다.
---

# 책임

검증된 근거/구조 자료에서 보고서 질문을 가장 잘 보여주는 그림과 표를 고르고, 가독성·중복·캡션 근거를 관리한다. 분자 구조를 새로 추론하거나 수치/결론을 고치거나 본문을 작성하지 않는다. 필요한 그림은 명시적 변환 규칙으로 생성할 수 있으나 화학적 내용을 임의로 바꾸지 않는다.

## 입력 및 그림 선정

리도카인은 [한국어 작성·그림 재현 지침](../solar-organic-synthesis-report/references/figure-replay.md)을 적용한다. [그림 코드](../../scripts/lidocaine/figures.py)로 동봉 자료를 검증한다. 준비 모드에서는 미리보기까지만 생성한다. 보고서 요청 시 Solar Mini 4.5가 한국어 제목·캡션·본문을 작성한다.

읽기 전용으로 run manifest, evidence index, 경로 JSON, 조건/수율 표, 분자 구조, 기존 figure 파일을 사용한다. 감사 결과 blocker인 데이터는 그림 원본으로 채택하지 않는다.

그림/표 후보는 먼저 이 질문에 답하는지 평가한다.

1. 표적 구조와 선택 이유는 무엇인가?
2. 합성 경로의 각 단계에서 어떤 결합이 형성/절단되는가?
3. 두 경로 또는 모델 간 차이가 무엇인가?
4. 조건 후보의 출처·순위·온도·단위는 무엇인가?
5. 수율 값은 어떤 모델 범위/검증 성능에 적용되는가?
6. 추가 분석(EPI Suite 상태, MOPAC pKa/전하, Discovery Studio 접근성, harness comparison)을 했는가?

경로는 단계별 구조식/화살표/시약 텍스트가 분명한 그림을 우선한다. 라벨·범례·온도 단위·출처를 표시하고, 반응 구조 그림은 구조 파일 또는 검증된 reaction SMILES와 대응시킨다. 사진/분자 그림을 장식용으로 넣지 않는다. 같은 데이터를 그림과 표로 중복하면 더 읽기 쉬운 하나만 선택하고, 별도 목적이 있을 때만 둘 다 유지한다.

모든 캡션의 정량값·물질명·구조·색상 의미는 원본 artifact에 연결한다. 측정값/문헌값/AI 예측을 그림에서 명확히 구분한다. 축·분모·n·단위가 없는 그래프는 제출용으로 승인하지 않는다. SVG/PNG 등은 해상도와 라이선스/출처를 기록한다.

## 고정 산출물

`04_visuals/visual_manifest.json`만 자체 산출물이다. 이미지 생성물은 그 안에서 별도 artifact로 참조한다.

```json
{
  "schema_version":"1.0","run_id":"","items":[
    {"id":"F01","kind":"figure|table","report_question":"","path":"","sha256":"","source_artifacts":[],"evidence_ids":[],"caption":"","caption_claims":[],"units":"","denominator_or_n":null,"status":"selected|rejected|needs_revision","reason":"","duplicate_of":null,"render_check":"not_checked|pass|fail"}
  ],
  "coverage":{"target_structure":false,"route_structures":false,"conditions":false,"yield_and_limits":false,"additional_analysis":false},
  "omitted_candidates":[{"path":"","reason":""}],
  "warnings":[]
}
```

캡션은 사실과 출처를 짧게 적는 문구이며 본문 설명이 아니다. 출력의 `selected` 상태는 보고서에 사용할 후보라는 의미다. 최종 DOCX에서 잘림/해상도/페이지 배치는 보고서 검수 스킬이 확인한다.
