# 모델별 입력·실행·출력·해석

아래 여섯 절은 과제에서 지정한 경로·조건·수율 도구의 실행 계약이다. 실제 사용한 도구마다 해당 절을 적용한다. 확인 기준일은 2026-11-23이며 실행 시 선택한 커밋의 README와 설정을 다시 확인한다. 실행 기록에 저장소 URL, 브랜치·커밋, 모델·가중치 해시, 환경, 입력, 명령, 종료 상태를 남긴다.

출력 파일명은 아래의 프로젝트 저장 규약으로 명시한 예시를 사용할 수 있다. 저장소가 생성하는 원래 파일명·필드와 변환 후 파일을 함께 기록한다. 도구가 JSON·CSV 대신 메모리 값이나 HTTP 응답을 반환하면 그 원본을 저장하는 프로젝트 코드를 보존한다. 입력과 출력에는 동일한 target_id, route_id, step_id를 연결한다.

## 1. AiZynthFinder — 합성 경로

저장소와 실행 인터페이스를 확인한다. [MolecularAI/aizynthfinder](https://github.com/MolecularAI/aizynthfinder), [README](https://github.com/MolecularAI/aizynthfinder/blob/master/README.md)

- **입력 형식** — 목표 분자의 검증된 SMILES 목록과 설정 YAML. 설정에는 탐색 정책·가중치와 stock 파일을 연결한다. 목표의 입체화학과 구조 정규화 기록을 보존한다.
- **실행 방법** — 선택한 환경에서 stock·학습된 expansion policy를 준비하고 aizynthcli --config config_local.yml --smiles targets.smi로 실행한다. 탐색 시간·반복·깊이·종료 기준을 설정 파일에 기록한다. 출력 옵션과 직렬화 방식은 사용 커밋의 CLI 도움말로 확인한다.
- **출력 파일** — 실제 CLI가 생성한 경로·검색 통계·route/tree 파일과 로그를 보존한다. 후속 처리용 프로젝트 파일은 routes_aizynthfinder.json으로 저장할 수 있으며 원래 출력과의 변환을 코드로 남긴다.
- **해석 주의** — 기본 탐색은 반응 템플릿 정책과 재고 집합에 영향을 받는다. 경로 미발견의 탐색 한도·재고·정책 원인을 구분한다. 경로 점수와 단계 수를 수율로 해석하지 않는다. 조건·수율은 해당 단계에 별도 예측·출처가 확보된 항목만 연결한다.

## 2. SynthEx — 합성 경로

지정된 submission 브랜치와 그 실행 문서를 사용한다. [schwallergroup/synthex — submission](https://github.com/schwallergroup/synthex/tree/submission), [실행 지침](https://github.com/schwallergroup/synthex/blob/submission/instructions.md)

- **입력 형식** — 목표 SMILES, target ID, 실행 설정 YAML. ReactionJSON·RouteJSON의 원자 매핑과 경로 ID를 보존한다. 자연어 제약을 입력했다면 원문도 저장한다.
- **실행 방법** — submission의 고정 환경과 필요한 외부 자원을 준비한다. 해당 브랜치의 예시는 uv run --env-file .env synthex plan 'TARGET_SMILES' --target-id example-1 --config configs/synthex.manuscript.yml --output results/example-1이다. 실제 계획 워크플로의 LLM 설정·인증과 AiZynthFinder 후속 연결 자원을 기록한다. 제공되는 모의 응답 기반 offline demo와 실제 목표의 계획 실행을 실행 기록에서 구분한다.
- **출력 파일** — 실행 디렉터리의 manifest와 실제 생성된 전략·경로·검토·분석·후속 연결 체크포인트를 보존한다. instructions.md의 예시에는 manifest.json, strategies.json, routes.json, reviewed_routes.json, analyses.json, stitched_routes.json 등이 있다. 생성되지 않은 체크포인트는 상태에 기록한다.
- **해석 주의** — 사용한 계획 LLM, 단계별 검토·수정 횟수와 실패를 추적한다. 구조 편집의 유효성과 합성 타당성을 별도로 검토하고 모의 demo 결과를 실제 목표의 예측 결과로 쓰지 않는다. 보고서 원문과 수정본의 작성 주체에는 공통 Solar Mini 4.5 규칙을 적용한다.

## 3. ASKCOS context_recommender — 합성 조건

GitLab에 있는 지정 모듈과 원문 설명을 사용한다. [MLPDS/askcosv2/context_recommender](https://gitlab.com/mlpds_mit/askcosv2/context_recommender), [README](https://gitlab.com/mlpds_mit/askcosv2/context_recommender/-/blob/main/README.md)

**세팅** — context_recommender 저장소의 선택 커밋을 준비한다. README의 ASKCOS_REGISTRY 값을 설정하고 Dockerfile로 이미지 또는 singularity_cpu.def로 실행 환경을 만든다. scripts/download_trained_models.sh로 가중치를 준비한 뒤 scripts/serve_cpu_in_docker.sh 또는 scripts/serve_cpu_in_singularity.sh로 서비스를 시작한다. 포트·가중치 경로·API 버전·health 응답을 실행 기록에 남긴다.

- **입력 형식** — 단계별 reaction SMILES를 포함한 JSON 요청. 선택한 API 버전이 받는 reagents, n_conditions 등의 필드와 전처리를 기록한다.
- **실행 방법** — README의 환경·학습 모델 다운로드·서비스 기동 절차를 따른다. 서비스 health를 확인한 뒤 사용 버전의 조건 추천 API에 요청한다. README에는 v1의 /api/v1/condition_uncleaned와 /api/v1/condition_cleaned 예시가 있으며 실제 사용 endpoint와 요청 본문을 저장한다.
- **출력 파일** — 원본 요청과 HTTP JSON 응답을 저장한다. 프로젝트 저장 규약으로 askcos_request.json, askcos_response.json과 단계별 conditions_askcos.csv를 사용할 수 있다. 응답 배열의 각 위치·필드, 온도 단위와 정제 여부를 사용 버전의 코드에서 확인한다.
- **해석 주의** — 버전·endpoint에 따른 반환 필드와 순위를 보존한다. 모델이 제시하지 않은 시간·농도·수율을 채워 넣지 않는다. 제안된 성분들의 상호 반응성, 기질·생성물과의 양립성, 해당 반응군에 대한 적용 근거를 점검한다.

## 4. Parrot — 합성 조건

저장소의 추론 설정과 학습 자원을 확인한다. [wangxr0526/Parrot](https://github.com/wangxr0526/Parrot), [README](https://github.com/wangxr0526/Parrot/blob/master/README.md)

**세팅** — 저장소의 envs.yaml 또는 envs_cpu.yaml을 기준으로 선택한 장치의 독립 환경을 준비한다. preprocess_script/download_data.py와 README의 다운로드 경로를 확인해 선택한 체크포인트를 배치하고, 추론 YAML의 모델 경로와 실제 파일을 대응시킨다. CPU 실행은 --gpu -1 설정을 사용한다.

- **입력 형식** — reaction SMILES가 담긴 텍스트 파일과 추론 설정 YAML. 경로의 각 반응 단계와 입력 행을 대응시킨다.
- **실행 방법** — 사용할 학습 데이터·체크포인트를 준비하고 python inference.py --config_path CONFIG.yaml --input_path reactions.txt --output_path predicted_conditions.csv --num_workers WORKERS --inference_batch_size BATCH_SIZE --gpu CUDA_ID로 실행한다. README의 CPU 예시는 CUDA_ID=-1이다. 실제 자원에 맞는 설정을 기록한다.
- **출력 파일** — --output_path에 저장되는 예측 CSV, 추론 로그, 사용 설정과 체크포인트 식별자를 보존한다. 원본 예측과 채택된 단계별 조건의 대응을 남긴다.
- **해석 주의** — 촉매·용매·시약·온도 중 실제 출력된 항목만 사용한다. 상위 순위 조건의 점수를 실험 성공률로 바꾸지 않는다. 학습 반응군과 목표 단계의 차이, 성분 간 양립성, 결측과 실패를 검토한다.

## 5. Yield-BERT (rxn_yields) — 수율

주소의 github.c.om 표기는 github.com으로 정정했다. [rxn4chemistry/rxn_yields](https://github.com/rxn4chemistry/rxn_yields), [Buchwald–Hartwig 평가 예제](https://github.com/rxn4chemistry/rxn_yields/blob/master/nbs/03_results_evaluation_of_buchwald_hartwig_yields_prediction.ipynb)

**세팅** — rxn_yields와 rxnfp, RDKit, PyTorch의 호환 환경을 해당 커밋 문서에 따라 준비한다. 학습된 체크포인트의 경로·반응군·분할과 학습 때의 수율 평균·표준편차를 확보한다. SmilesClassificationModel의 num_labels=1, regression=True 설정과 실제 장치에 맞는 use_cuda 값을 기록한다. 체크포인트와 척도 복원값을 함께 로드해야 수율을 해석할 수 있다.

- **입력 형식** — 선택한 모델이 학습한 표현과 일치하는 reaction SMILES, 체크포인트, 학습 데이터에 대응하는 정규화 정보. 조건 포함 방식과 반응물·생성물 구성을 기록한다.
- **실행 방법** — 공식 평가 노트북과 학습 스크립트에 맞춰 모델을 로드한다. 평가 예제는 rxnfp.models의 SmilesClassificationModel을 회귀 설정으로 사용해 model.predict를 호출한다. 프로젝트 추론 코드로 입력·체크포인트를 지정하고 사용한 학습 평균·표준편차에 맞춰 출력 척도를 복원한다.
- **출력 파일** — 예측 원출력, 척도 복원값과 단계 ID를 저장한다. 프로젝트 저장 규약으로 yield_predictions_rxn_yields.csv와 inference_config.json을 사용할 수 있다. clipping 등 후처리를 사용했다면 원출력도 함께 보존한다.
- **해석 주의** — 사용 체크포인트의 학습 반응군·데이터 분할과 목표 단계의 유사성을 확인한다. 적용 근거가 부족한 외삽 예측은 제외 사유와 함께 기록한다. 예측 수율·문헌 수율·실측 수율을 구분하고 경로 점수로 대체하지 않는다.

## 6. DRFP + 회귀 — 수율

반응 표현과 연결할 회귀 모델을 함께 기록한다. [reymond-group/drfp](https://github.com/reymond-group/drfp), [README](https://github.com/reymond-group/drfp/blob/main/README.md)

**세팅** — drfp와 사용할 회귀 라이브러리(XGBoost 또는 scikit-learn의 Random Forest)를 준비한다. DRFP 차원·반경·기타 인코딩 설정, 학습 데이터 분할·수율 척도, 회귀 하이퍼파라미터·seed·학습 모델 파일을 함께 고정한다. 재사용할 체크포인트가 없으면 학습·검증을 수행한 뒤 단계별 추론에 사용한다.

- **입력 형식** — reaction SMILES와 DRFP 인코딩 설정, 수율 레이블이 있는 학습·평가 자료, 연결한 회귀 모델 또는 학습된 체크포인트.
- **실행 방법** — DrfpEncoder.encode로 반응지문을 만들거나 drfp reactions.txt reaction_fps.pkl -d 512와 같은 CLI를 사용한다. 예시의 차원은 실행 설정이며 실제 학습 때와 일치시킨다. 저장소 scripts의 수율 예측 예제는 XGBoost·Random Forest 회귀를 연결한다. 선택한 회귀 모델의 학습·추론 코드와 명령을 함께 보존한다.
- **출력 파일** — 반응지문 배열, 학습한 회귀 모델, 검증 지표와 단계별 예측을 저장한다. 프로젝트 저장 규약으로 reaction_fps.pkl, yield_regressor와 yield_predictions_drfp.csv를 사용할 수 있다. 예측을 만든 회귀 모델 파일과 인코더 설정을 연결한다.
- **해석 주의** — DRFP는 반응지문을 제공하며 수율은 연결한 회귀 모델이 예측한다. 지문 생성만 실행한 상태의 수율 예측 상태는 미실행으로 기록한다. 학습 반응군·분할·레이블 품질·외삽 범위를 확인하고 같은 데이터 분할에서 모델 성능을 비교한다.

## 출력 채택과 모델 한계

모델·target_id·route_id·step_id별로 실행 상태, 원출력 위치, 채택 여부, 제외 사유와 판단 근거를 기록한다. 실행 실패, 출력 누락, 입력 형식 오류, 학습 범위 밖의 적용, 조건의 화학적 부적합, 구조·입체화학 오류를 실제 로그·출력·문헌에 근거해 구분한다. 이유를 확인하지 못하면 미확인으로 표시한다.

보고서에는 최종 경로·조건·수율을 설명하는 자료와 연결해, 사용하지 못한 모델 출력과 제외 이유가 결론에 미친 영향을 정리한다. 학습 반응군 밖의 수율 예측, 성분끼리 반응할 우려가 있는 추천 조건은 점검 예시다. 해당 프로젝트에서 확인한 사실과 근거가 있을 때만 실제 제외 사유로 채택한다. 확인되지 않은 예시 절 번호나 실패 사례를 결과로 만들지 않는다.

채택된 결과는 공통 중복 금지 규칙에 따라 가장 명확한 자료 한 곳에 제시한다. 제외한 출력 원문은 재현 자료에 보존한다. 보고서의 문장과 수정본은 스킬 프롬프트·코드를 반영해 Solar Mini 4.5가 작성한다.

## 리도카인 실행 자료와 설정표

[설정표 코드](../../../scripts/solar-organic-synthesis-report/model_settings.py)가 각 모델의 기록을 확인하고 역할·모델·저장소·버전과 설정·실행 여부를 연결한다. 예시 프로젝트의 탐색 횟수, 체크포인트, 회귀 설정은 가져오지 않는다. 당시 수정 파일이 있는 리비전은 +dirty로 남긴다.

- AiZynthFinder는 USPTO 정책과 필터, ZINC 재고, 탐색 100회다. SynthEx의 독립 실행은 gemini-3.1-flash-lite, 전략 3개, 최대 4단계다. 세 번째 시간 초과를 기록한다. Solar Mini 4.5 MAX는 원고 작성과 별도 심사를 맡는다.
- ASKCOS는 반응별 v1·v2 FP·v2 Graph 각 5건을 저장했다. v1은 원온도 단위가 미기재이므로 원값만 보존한다. v2는 K에서 273.15를 뺀다. 역할이 비어 있으면 화학적 추론과 모델 출력을 구분한다. Parrot은 USPTO beam 15로 용매·시약·촉매 슬롯을 보존한다. 이번 파일에는 온도가 없다.
- [후보 처리](../../../scripts/solar-organic-synthesis-report/condition_candidates.py)는 세 모델의 1~3위를 원래 순서대로 비교한다. 동일 용매에 서로 다른 점수가 붙은 순위를 합치지 않는다. ASKCOS v1도 별도 원자료에 보존한다. 점수 척도를 모델 간에 비교하지 않는다.
- 교안의 Buchwald–Hartwig 예시는 아실 치환·알킬 치환·Ugi 수율에 적용할 수 없다. 저장된 Yield-BERT는 USPTO milligram checkpoint-30204-epoch-2로, 역변환 계수가 없어 원시값만 제시한다. DRFP는 특허 표본 16,000건에서 3건을 제외하고 생성물별로 나눠 학습 12,798건과 검증 3,199건을 사용했다. 반경 3, 2,048비트, ExtraTrees 80개, seed 42다. 표적별 실험 오차의 근거로 유사도 순위를 쓰지 않는다.
