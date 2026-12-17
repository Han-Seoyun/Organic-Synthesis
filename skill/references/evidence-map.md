# 리도카인 보고서의 주장과 검증 경로

각 링크는 이번 재현의 입력이다. 동결 자료를 바탕으로 작성하고, 분석에 쓰인 숫자를 확인하려면 아래 파일로 돌아간다. 새 실행의 `tables/`에는 반응식, 조건 원응답 위치, 입력별 수율, 모델 설정과 파일별 SHA-256을 남긴다. 문헌 목록은 [검증된 서지 13건](lidocaine/references.json)만 사용한다.

## 원문과 자체 계산을 구별하는 방법

| 본문에서 확인할 주장 | 직접 근거 | 해석할 범위 |
|---|---|---|
| 표적 구조 | [1] [PubChem](https://pubchem.ncbi.nlm.nih.gov/compound/3676) · [정방향 입력](lidocaine/inputs/steps.json) | 유리염기의 두 질소와 형성 결합을 구분한다. |
| 전통 2단계 경로 | [2] [Fitzpatrick 등, 그림 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6391944/) | 기존 85%, 90%는 이 논문이 재인용한 전체 수율이다. |
| Ugi의 네 성분과 분리수율 | [3] [Cerra 등, Scheme 5](https://pubs.rsc.org/en/content/articlehtml/2023/re/d2re00454b) | 69%의 실험 조건과 계산 입력이 다르다. 두 단계 경로를 뒷받침하는 문헌으로 돌리지 않는다. |
| 모델의 방법과 실행 | [4]~[10] [저장소·실행 방법](solar-organic-synthesis-report/references/models.md) · [실행 기록](lidocaine/inputs/run_manifest.json) | 알고리즘 출처와 이번 학습·평가 결과를 다른 문장에 둔다. |
| O–H pKa | [11] [MOPAC PM6 방법](https://openmopac.net/Manual/pka.html) · [계산 기록](lidocaine/bonus/mopac/acid_base/summary.json) | PM6 방법과 수소결합 영향에만 인용한다. |
| 디에틸암모늄과 양성자화 리도카인 | [12] [OpenStax 표 24.1](https://openstax.org/books/organic-chemistry/pages/24-3-basicity-of-amines) · [13] [FDA 6쪽](https://www.accessdata.fda.gov/drugsatfda_docs/label/2012/021451s008lbl.pdf) | 각각 10.98과 7.86이다. 수용액의 산성도 경향으로 한정한다. |

## 표와 그림에서 원자료로

- **경로와 전자 이동** — [역합성 경로](lidocaine/inputs/routes.json), [재고 변경](lidocaine/stock/summary.json), [독립 생성](lidocaine/bonus/synthex/7f412cab4f722e71-comparison.json), [결합·전자쌍·형식전하](lidocaine/chemistry/summary.json). 추출 5개와 대안 5개 중 공통인 네 개는 세 성분 총괄식, 에스터 아마이드화, 브로민화물 치환, 아마이드 환원이다.
- **조건** — [원단위·변환과 대표 입력](lidocaine/inputs/comparison.csv), [후보](lidocaine/inputs/conditions/detail.json), [Parrot 원출력](lidocaine/inputs/conditions/raw/parrot.csv). `tables/all_candidates.csv`에는 v1까지 포함한 84개가 있다. 보고서 주 비교는 v2 FP·Graph와 Parrot의 63개다.
- **수율** — [입력 20행](lidocaine/inputs/yields/summary.csv), [검증셋](lidocaine/inputs/drfp_yield/evaluation.csv), [비교 검증셋](lidocaine/holdout/evaluation.csv), [생성물 군집 재표본추출](lidocaine/holdout/paired.json), [적용 범위](lidocaine/quant/summary.json). 생성물 기준으로 나눈 검증 3,199건의 평균 오차는 개별 반응의 오차 한계가 아니다. 부트스트랩은 생성물 군집 3,194개를 5,000회 복원추출했다(seed 3676). 재학습이나 새 분할의 변동은 포함하지 않는다.
- **상과 전하** — [순물질 근거](lidocaine/bonus/epi/summary.csv), [온도별 가상 교차표](lidocaine/ensemble/epi_temperature_matrix.csv), [치환 전후 PM7](lidocaine/bonus/mopac/results/reactive_center.csv), [중간체만의 3회 반복](lidocaine/ensemble/pm7_repeats.csv). 98개 조합에서 실제 주경로 16행을 추적한다. 순물질 상과 용액의 거동을 구분한다.
- **입체 접근** — [Discovery Studio 단일 구조](lidocaine/bonus/discovery/distance_analysis.md), [접근점 민감도](lidocaine/bonus/discovery/distance_sensitivity.csv), [RDKit 계산 정의](lidocaine/ensemble/README.md), [수렴 구조별 결과](lidocaine/ensemble/conformers.csv). 접근축의 여유 변화는 0.0001 Å보다 작다. 에너지 차이도 매우 작으므로 상관계수를 반응성 또는 장벽의 근거로 쓰지 않는다.
- **하네스** — [17항목 오답 목록](lidocaine/bonus/harness/w13/summary.json), [별도 정보 추출 실험](lidocaine/bonus/harness/live-20261215T072500481165Z/comparison.csv), [원고 문자열 비교](lidocaine/paper/summary.json). 최초 실패를 포함해 어떤 실험에서 나온 차이인지 밝힌다. 17항목에서 OpenCode와 Pi는 생성 여부 및 상태 판단, OpenCode와 Feynman은 Ugi O–H 수, Pi는 근접 원자 번호와 거리를 틀렸다.

## 실행 후 확인

`sources.json`은 이번 재현에서 확인한 파일과 해시다. `evidence.json`의 표·원자료 요약을 `manuscript.json`과 대조한다. `solar_run.jsonl`과 `audit.json`에서 작성자 및 판정을 확인한다. 문체 진단은 `style_notes.json`, 조판 결과는 `review.json`과 `layout_checks.json`에서 확인한다. 근거가 다르거나 빠지면 원고의 숫자를 임의로 정정하지 않는다.
