---
name: lidocaine-final-report
description: 리도카인 유기합성학 기말보고서의 독립 재현, Solar Mini 4.5 MAX DOCX 생성, 가산점 근거 확인 또는 생성 전 검사에 사용한다.
---

# 리도카인 기말보고서 OpenCode 진입점

[공통 지침](../../../skill/SKILL.md)을 읽고 따른다. 이 파일의 위치에서 세 단계 위가 프로젝트 루트다. 공통 지침 내부의 상대경로 기준은 루트의 `skill/`이다.

- Windows 새 복제본에서는 [설치 안내](../../../README.md)에 따라 `.\skill\scripts\reproduce.cmd --setup`을 먼저 실행한다.
- 현재 요청이 검사라면 루트에서 `.\skill\scripts\reproduce.cmd --check`만 실행한다. 설명·검토·생성 보류 요청으로 보고서를 만들지 않는다.
- 근거표만 별도로 요청받으면 `.\skill\scripts\reproduce.cmd --export-evidence`를 실행한다. `results/evidence-*/tables/` 아래 CSV·JSON만 추가한다.
- 사용자가 새 보고서 생성을 명시한 경우에만 루트에서 `.\skill\scripts\reproduce.cmd --generate`를 한 번 실행한다. 기존 실행이 진행 중이면 중복 호출하지 않는다.
- OpenCode는 실행과 결과 전달을 맡는다. 원고·그림 문구·독립 심사는 동봉 코드가 Upstage Solar Mini 4.5 MAX에 요청한다. 이전 채팅·기존 DOCX·상위 실행 기록을 원고로 입력하지 않는다. 키를 조회하거나 대화에 출력하지 않는다.
- 실패하면 중단 단계와 기록 위치를 알린다. 조판 검사를 통과한 새 파일만 결과로 전달한다.
