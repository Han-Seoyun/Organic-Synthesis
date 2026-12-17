# 리도카인 반응 화학 감사

> 실행 위치는 `skill/scripts/lidocaine/chemistry/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

동결된 `../inputs/steps.json`의 7개 반응을 RDKit으로 다시 읽어 원자수와 형식전하를 점검한다. 교안의 기준인 새 결합, 전자 이동, 형식전하, 조건 성분의 역할을 `summary.json`에 구조화했다.

```powershell
python analyze_reactions.py
python -m unittest -v test_chemistry.py
```

주요 판정은 다음과 같다.

- A5는 `N-deacetylation`이 아니라 두 amide 중 하나를 선택적으로 amine으로 바꾸는 `amide reduction` 후보이다.
- A2는 세 반응물을 한 반응식에 기록한 총괄 경로이며, U1은 네 성분 Ugi 반응이다.
- U1의 기존 Reaction SMILES는 리도카인만 생성물로 기록한다. 문헌 메커니즘에 따른 phthalide와 H2O를 함께 넣으면 원자수가 일치한다.
- `mechanism.png`는 Matplotlib 300 DPI, 맑은 고딕, 고정 크기로 생성된다. 문헌 경로의 아마이드 형성과 SN2 치환에서 전자쌍의 이동 방향을 제시한다.

`main_product_only`는 주생성물 중심 데이터 표현을 뜻한다. 반응 실패 판정이나 실험 수율 판정으로 사용하지 않는다.

`run_manifest.json`에는 입력 파일과 생성된 세 산출물의 SHA-256, 사용한 Python·RDKit·Matplotlib 버전을 기록한다. 입력이 달라지면 기존 결과를 재사용하지 않고 스크립트를 다시 실행한다.

## 결합 변화 재검사

python mapping.py로 AiZynthFinder의 기존 mapped_reaction_smiles를 정방향으로 읽는다. 두 구조가 원래 경로의 전구체 집합과 표적에 해당하는지 RDKit 정규화로 확인하고 결합 차수 변화를 mapped_bonds.json에 저장한다. 마지막 경로는 매핑 번호 2의 탄소를 보존하고 18번 산소만 주생성물에서 빠져야 한다. 구조 검사는 모델의 독립적 생성물 예측과 별도로 해석한다.
