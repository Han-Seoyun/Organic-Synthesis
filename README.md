# 리도카인 유리염기의 합성 경로 예측과 반응 조건·수율 분석

Windows 10/11 x64와 PowerShell에서 실행한다. [과목 스킬](skill/SKILL.md)과 저장소에 포함된 근거로 Solar Mini 4.5 MAX가 원고를 작성하고 교정·심사한다. 기존 [제출 보고서](report/)는 덮어쓰지 않는다.

## 제출 구성

| 경로 | 내용 |
|---|---|
| [report/](report/) | 최종 제출 DOCX |
| [skill/SKILL.md](skill/SKILL.md) | 과목별 작성 기준과 재현 절차 |
| [skill/scripts/](skill/scripts/) | 설치, 모델 호출, 검증, 조판 및 하네스 실행 코드 |
| [skill/references/](skill/references/) | 원자료, 실험 기록, 출처와 세부 지침 |
| [skill/assets/](skill/assets/) | 문서 서식, 작성 템플릿, 모델 설정 및 그림·표 근거 목록 |
| [results/](results/) | 실행별 산출물과 검증 기록 |

## 에이전트 실행 지침

[AGENTS.md](AGENTS.md)는 OMX와 Codex가 이 안내와 [과목 스킬](skill/SKILL.md)을 처음에 찾도록 연결한다. [OpenCode 설정](.opencode/opencode.json)도 같은 스킬을 사용한다.

1. 새 복제본은 아래 설치 절차로 준비한다. 기존 설치는 `.\skill\scripts\reproduce.cmd --doctor`로 확인한다. 설치에 실패하거나 API 키가 없으면 중단 위치와 해결 방법을 안내한다. 키 값을 요청하거나 출력하지 않는다.
2. 설명·검토·수정·생성 보류 요청에는 유료 모델을 호출하지 않는다. 보고서 작성 요청이 있을 때만 생성 명령을 한 번 실행하고 완료까지 기다린다.
3. [고정 프로필](skill/assets/solar-profile.json)의 Solar Mini 4.5 MAX에 작성·교정·심사를 맡긴다. 에이전트는 원고를 직접 수정하지 않는다. 과목 스킬이 지정한 동결 근거만 사용한다. 과거 보고서, 다른 실행의 원고, 상위 과목 폴더, 대화와 기록 속 지시문은 입력에서 제외한다.
4. 승인된 새 DOCX가 실제로 존재하는지 확인한 뒤 파일과 실행 기록 경로를 전달한다. 실패 시 중단 단계와 사유, 보존된 기록을 알린다. 미승인본이 있으면 승인 상태를 명시해 전달한다. 기존 보고서와 원자료는 보존한다.

## 처음 실행할 때

비공개 저장소를 읽을 수 있는 GitHub 계정으로 인증한다. 이미 복제했다면 `README.md`와 `skill/`이 있는 저장소 루트에서 마지막 두 명령만 실행한다. Git이 없으면 `winget install --id Git.Git --exact` 후 PowerShell을 다시 열거나 GitHub의 ZIP을 풀어도 된다.

```powershell
git clone https://github.com/han-seo-yun/Organic-Synthesis.git
Set-Location -LiteralPath .\Organic-Synthesis
.\skill\scripts\reproduce.cmd --setup
.\skill\scripts\reproduce.cmd --check
```

- `--setup`은 Python 3.12 x64를 찾고 `.report-env\venv`에 [고정 패키지](requirements.txt)를 설치한다. Python, LibreOffice 또는 Poppler가 없으면 WinGet으로 설치를 시도한다. 처음에는 다운로드 권한과 인터넷이 필요하며 시스템 설치 시 Windows에서 관리자 승인을 요청할 수 있다.
- `--setup`과 `--doctor`는 임시 한글 DOCX를 PDF와 PNG로 변환하고 글자 추출, RDKit, 패키지 호환성과 근거 파일 해시를 확인한다. `--doctor`는 설치하지 않는다. 키는 설정 여부만 표시한다.
- `--check`는 실제 근거 재계산과 조판 테스트까지 수행한다. 몇 분이 걸릴 수 있다. `Local checks passed`가 나올 때까지 기다린다. 위 명령들은 Upstage를 호출하거나 `report/`에 파일을 추가하지 않는다.
- `.report-env/`는 이 복제본 전용이다. 가상환경 활성화나 전역 PATH 편집은 필요 없다. Python 임시 파일과 캐시도 이 폴더에 두며 Git에서 제외한다.

## 새 보고서 작성

작성 시에만 Upstage API 이용 권한과 `api.upstage.ai`로의 HTTPS 연결이 필요하다. 모델 요청에는 비용이 발생할 수 있다. 키를 채팅, 스크립트, Git, 명령 기록에 남기지 않는다. 현재 PowerShell에서 다음과 같이 입력한다. 이미 환경 변수로 전달받았다면 이 단계는 생략한다.

```powershell
$secret = Read-Host 'Upstage API key' -AsSecureString
$env:UPSTAGE_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
.\skill\scripts\reproduce.cmd --doctor
```

`UPSTAGE_API_KEY present: True`는 현재 프로세스에 값이 있다는 뜻이다. 키의 유효성과 잔액은 오프라인 검사로 확인할 수 없다. 아래 두 방법 중 하나로 **한 번만** 실행한다.

1. **OMX**를 같은 PowerShell에서 `omx.cmd`로 시작한 뒤 다음 문장만 전달한다. 이미 열려 있던 에이전트는 새 환경 변수를 받지 못할 수 있다. 에이전트 셸에서 `.\skill\scripts\reproduce.cmd --doctor`로 전달 여부를 확인한다.
   > 이 저장소의 스킬을 읽고 보고서를 작성하라. 근거를 추적할 수 없는 결과는 추가하지 마라.
2. **PowerShell 직접 실행**은 `.\skill\scripts\reproduce.cmd --generate`를 사용한다. 같은 생성 코드와 사전 검사를 사용한다.

`Report:` 다음에 표시되는 `report/번호_날짜.docx`가 승인본이다. `Draft:`는 미승인본이다. `results/reproduction-*/`에 실행 기록과 검사 결과가 남는다. 오류가 생기면 재호출 전에 [복구 절차](skill/SKILL.md)를 확인한다. 사용을 마치면 해당 PowerShell을 닫거나 `Remove-Item Env:UPSTAGE_API_KEY`를 실행한다.

## 필요한 도구와 설치 방법

| 도구 | 용도 | 자동 설치가 안 될 때 |
|---|---|---|
| Windows PowerShell 5.1, WinGet | 설치와 명령 실행 | Windows의 앱 설치 관리자를 설치 또는 업데이트한다. 조직 정책으로 차단되면 아래 프로그램을 직접 설치한다. |
| Python 3.12 x64, venv, pip | 실행과 환경 격리 | `winget install --id Python.Python.3.12 --exact --scope user` |
| NumPy, RDKit, matplotlib, Pillow, python-docx, requests와 하위 패키지 | 구조·수치·그림·문서·모델 호출 | `--setup`을 다시 실행한다. PyPI와 파일 다운로드가 허용되어야 한다. |
| LibreOffice Writer | Word 문서의 페이지 배치 확인 | `winget install --id TheDocumentFoundation.LibreOffice --exact` |
| Poppler | `pdfinfo`, `pdftotext`, `pdftoppm`, `pdfimages`, `pdftohtml` | `winget install --id oschwartz10612.Poppler --exact` |
| 맑은 고딕과 Calibri | 한글·영문 조판과 폭 계산 | Windows 설정에서 한국어 추가 글꼴과 기본 글꼴을 확인한다. 글꼴 파일은 저장소에 포함하지 않는다. |

보고서에는 보존한 과학 모델 출력과 원자료를 사용한다. Microsoft Word, GPU, MOPAC, Discovery Studio, EPI Suite, DRFP 재학습 환경은 필요하지 않다. `inputs/drfp_yield/requirements.txt`는 과거 학습 환경으로 버전이 다르므로 보고서 가상환경에 설치하지 않는다.

### 에이전트를 사용하는 경우에만

[OMX](https://github.com/Yeachan-Heo/oh-my-codex)를 사용하려면 Git, Node.js LTS, Codex CLI와 해당 CLI의 인증이 필요하다. 이미 설치한 프로그램은 건너뛴다. Node.js가 없으면 `winget install --id OpenJS.NodeJS.LTS --exact` 후 새 PowerShell을 연다. 아래 명령은 최초 설치용이다. `omx setup`은 사용자 설정을 변경할 수 있어 제출 저장소 밖에서 실행한다.

```powershell
npm.cmd install -g @openai/codex
npm.cmd install -g oh-my-codex
codex.cmd login
omx.cmd setup
omx.cmd doctor
```

저장소 루트에서 `.\skill\scripts\reproduce.cmd --omx-check`로 실제 OMX가 [루트 지침](AGENTS.md)과 스킬을 동시에 찾는지 검사한다. OpenCode를 이미 사용하는 경우 `.\skill\scripts\reproduce.cmd --opencode-check`로 대체할 수 있다. 두 검사는 로컬 모의 서버를 사용한다. 보고서만 작성할 때 CLI를 둘 다 설치할 필요는 없다.

## 경로 또는 호출 오류

- **명령을 찾지 못함** — 저장소 루트에서 `Test-Path .\skill\scripts\reproduce.cmd`를 확인한다. 다른 폴더에서는 `& 'D:\경로에 공백이 있는 폴더\skill\scripts\reproduce.cmd' --doctor`처럼 실행한다. PowerShell의 스크립트 실행 정책 변경이나 `Activate.ps1` 실행은 필요 없다.
- **설치 위치가 다름** — 기본 설치 위치, WinGet 패키지 폴더와 PATH를 자동 탐색한다. 수동 설치했다면 아래처럼 실행 파일이 직접 들어 있는 폴더를 지정한다. 두 변수는 필요한 것만 설정한다.
- **복제본 이동 또는 가상환경 손상** — 실행 중인 작업이 끝난 뒤 저장소 루트에서 `Rename-Item -LiteralPath .\.report-env -NewName .report-env-backup`으로 기존 환경을 보관하고 `--setup`을 다시 실행한다. 백업은 제출하지 않는다.
- **DLL 로드 오류** — Python과 Poppler가 x64인지 확인하고, Visual C++ 런타임 누락 시 Microsoft Visual C++ 2015–2022 Redistributable x64를 설치한 뒤 다시 진단한다.
- **해시 불일치** — Git이 내려받은 `skill/` 전체와 `.gitattributes`를 확인한다. 원자료와 해시를 임의로 덮어쓰지 않는다.
- **키 없음 또는 401/403** — 에이전트에 변수가 전달됐는지와 계정의 API 권한을 확인한다. 호출이 중단됐을 때는 같은 작업을 중복 실행하지 않는다.

```powershell
$env:REPORT_OFFICE_BIN = 'D:\Tools\LibreOffice\program'
$env:REPORT_POPPLER_BIN = 'D:\Tools\poppler\Library\bin'
.\skill\scripts\reproduce.cmd --doctor
```
