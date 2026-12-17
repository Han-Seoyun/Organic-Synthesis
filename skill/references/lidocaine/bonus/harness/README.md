# Solar Pro 4 harness comparison packet

## 현재 실행 구분

- OpenCode 기본 재현은 루트의 프로젝트 설정과 `skill/SKILL.md`를 사용한다. `python -B skill/scripts/check_opencode.py`로 프로젝트 인식과 스킬 호출을 별도로 확인한다.
- 기존 하네스 비교는 동일 입력을 비교하는 분리된 실험이다. `python -B skill/scripts/lidocaine/bonus/harness/compare.py --only opencode`는 로컬 전송만 검사한다. `--only`를 빼면 세 CLI를 모두 검사한다. 이 실험의 임시 설정은 프로젝트의 자동 탐색 검사에 사용하지 않는다.
- 명시적인 유료 비교 요청에만 `--live`를 사용한다. 새 실험은 세 하네스의 중계 요청에 공통으로 MAX를 지정하고, 응답 모델명·추론 사용·정상 종료를 확인한다. 기존 보존 결과의 설정은 당시 기록에 따른다. 정보 추출 점수와 원고 비교, 스킬 호출 검증은 서로 다른 결과다.

## Historical comparison

> 실행 위치는 `skill/scripts/lidocaine/bonus/harness/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

Pi 1.10.0, Feynman 0.5.84 and OpenCode 2.3.2 passed the local request and JSON extraction test. See availability.json for the observed model ID, user input digest, system prompt lengths and native tool counts. Local test times include CLI startup and exclude inference. See the separate live comparison below.

`prompt.md` is the identical bounded task for every harness. It reads the same frozen skill bundle and evidence, then returns structured facts rather than a report. `expected.json` is derived directly from those artifacts. Before scoring, `score.py` checks both fixed top-level hashes, all 58 evidence hashes, and re-derives the 16 factual fields from the source JSON and CSV files. It then requires the exact output schema, compares numeric fields at absolute tolerance 1e-9, and checks three short required limitations. It does not reward prose style, so the comparison measures evidence extraction and instruction following.

The fixed input hashes at preparation time are:

- `skill/references/lidocaine/inputs/hashes.json` SHA-256 `628deaca830a047137a2ef3567940b7cd7762f3a6952bd9c1201fe70bd41a6c3`
- `skill/references/lidocaine/solar-bundle.json` SHA-256 `e700ed4b713f45065113adfd99e18c26fb37df05f5cca7ef6d9b60dc8cf65cfc`

## Run from this directory in PowerShell

Install the pinned CLI versions if missing with `npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0 @companion-ai/feynman@0.5.84 @opencode/cli@2.3.2`. This Windows runner uses npm command shims, Node 24, Python 3.12 and temporary per-run provider profiles. It uses an existing Git Bash or MSYS2 installation when found.

- `.\save_keys.ps1` prompts without echo and stores entries in Windows user and current process environment variables. Blank inputs preserve saved values. Windows user environment variables are plaintext. No key belongs in a project file.
- `.\run_harnesses.ps1` runs all three installed CLIs with a local mock response. It does not spend Solar credits.
- `.\run_harnesses.ps1 -Live` requests one potentially billable Solar response per harness. Add `-Only pi`, `-Only opencode` or `-Only feynman` for a single test. Only UPSTAGE_API_KEY is needed for this comparison. Gemini is separate.
- See [Upstage's API guide](https://console.upstage.ai/docs/capabilities/generate/chat). All three runs use Solar Pro 4 snapshot solar-pro4-260806, the supported alternate ID for solar-pro-4-260806. The local loopback relay checks the complete user message, allows a single model request, and retains the native system prompt. Only the system and user messages go to Upstage, with tools disabled and an output limit of 4,096 tokens. The API key stays in the parent runner. Native tool counts are diagnostic. This test isolates instruction following and evidence extraction, without measuring tool use or full report generation.

New comparison outputs are grouped under results/lidocaine/harness/<UTC timestamp>/ in the project root. Inspect each .meta.json, returned model, usage, .events.jsonl, extracted JSON and scores.json. A nonzero exit indicates transport failure or a scoring discrepancy. Review limitations manually because keyword scoring can miss synonyms or accept contradictory sentences. Keep event files private and review them before sharing. The fixture expected.json never enters the user message.

## Live comparison on 15 December 2026

The original packet predates the separate Flash prediction. Preserve its hashes and the original false value for independent generation when scoring this test. Do not use that historical value to describe later work.

[Raw responses and metadata](live-20261215T072500481165Z) · [Comparison CSV](live-20261215T072500481165Z/comparison.csv) · [Figure](live-20261215T072500481165Z/comparison.png)

All three responses report the same Solar Pro 4 snapshot and input digest. Each CLI was tested once. The relay disabled upstream tool use. Native system prompts and launch overhead differed. Pi returned S1 values in the S2 FP temperature, Graph temperature and Parrot agent fields. All remaining structured facts matched. OpenCode returned the requested JSON directly. Feynman wrapped it in a Markdown code block, which the parser stripped. The original rubric scores are retained separately. Its English keyword tests miss Korean statements and English paraphrases. All three outputs convey the three limitations in context, although the Korean wording about measured yields should be scoped to this project. Treat the 16 factual fields, three free-text checks and output formatting separately. A single extraction test does not measure full report reproducibility or establish a general winner.

Run `python -B verify_live.py` in the script directory to reproduce the comparison offline. It checks the original packet digest, all archived inputs and the returned model, then recomputes each match against expected.json. The chart uses comparison.csv columns harness, facts_correct, total_tokens and elapsed_s in OpenCode, Pi, Feynman order without averaging. Time includes CLI startup and network latency. The three panels use fixed ranges 0–16, 0–50,000 and 0–15 seconds. Blue marks observations and orange marks a factual shortfall. Matplotlib Agg, DejaVu Sans, 11 × 3.7 inches and 300 dpi. This is a preview for later Solar labeling.
