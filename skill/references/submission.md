# 제출본 실행 경로

저장소를 복제한 뒤 [과목 스킬](../SKILL.md)을 직접 읽는다. 기본 하네스는 Oh-My-Codex다. Windows에서는 [설치 안내](../../README.md)에 따라 저장소 루트에서 `.\skill\scripts\reproduce.cmd --setup`을 먼저 실행한 뒤 다음 명령으로 과학적 근거·코드·조판 환경을 검사한다.

`.\skill\scripts\reproduce.cmd --check`

작성 요청이 있을 때만 과목 스킬의 생성 명령을 사용한다. 원자료와 [근거 대조표](evidence-map.md)는 `skill/references/`, 실행별 기록은 `results/`, 제출 보고서는 `report/`에 둔다. 종전 실행 기록에 남아 있는 옛 디렉터리명은 당시 경로다. 종전 실행의 스냅숏이나 초안을 새 원고에 사용하지 않는다.

## 복제 직후 자동 탐색

배포 시 일반 폴더 `skill/`, `report/`, `results/`와 함께 아래 파일들의 상대경로를 유지한다. 숨김 폴더도 Git에 추적해야 한다. 별도의 파일 복사는 필요 없다.

| 용도 | 제출본에서 사용하는 파일 |
|---|---|
| Oh-My-Codex | [최초 지침](../../AGENTS.md) → [과목 스킬](../SKILL.md), [자동 탐색 진입점](../../.agents/skills/lidocaine-final-report/SKILL.md) |
| OpenCode | [모델 설정](../../.opencode/opencode.json), [자동 탐색 진입점](../../.opencode/skills/lidocaine-final-report/SKILL.md) |
| 설치와 진단 | [실행 파일](../scripts/reproduce.cmd), [설치 버전](../../requirements.txt), [Windows 설정](../scripts/windows.ps1), [도구 탐색](../scripts/windows_tools.py) |
| Git | [줄바꿈과 원본 보존](../../.gitattributes), [로컬 상태 제외](../../.gitignore) |

OMX를 기본으로 사용한다. 기존 세션에서 GitHub 저장소를 복제한 경우 루트의 `AGENTS.md`와 `skill/SKILL.md`를 직접 확인한다. 인증 키와 로컬 세션 기록은 배포하지 않는다.
