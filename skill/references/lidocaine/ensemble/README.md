# 다중 콘포머 반응 접근축 분석

> 실행 위치는 `skill/scripts/lidocaine/ensemble/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

S1 중간체의 단일 화면에 의존하던 3차원 분석을 보완한다. `run.py`는 고정된
`inputs/steps.json`에서 구조를 읽고 ETKDGv3로 콘포머를 생성한 뒤 MMFF94로
최적화한다. 각 콘포머에서 친핵체가 접근하는 C–Cl 결합 반대축을 2.0–5.0 Å
범위로 표본화하고 주변 원자의 van der Waals 표면까지 최소 여유를 계산한다.
또한 반대축을 중심으로 40° 원뿔의 97개 방향을 검사해 2.5–5.0 Å 구간에서
0.30 Å 이상의 여유가 유지되는 방향 비율을 계산한다.

```powershell
python run.py
```

산출물은 `conformers.csv`, `summary.json`, `ensemble.png`이다. 무작위 시드,
원자 인덱스, 입력·출력 해시와 라이브러리 버전은 `summary.json`에 기록된다.
이 지표는 여러 콘포머에서 접근축의 기하학적 변동성을 비교한다. 전이상태,
용매, 친핵체와의 상호작용을 계산하지 않으므로 반응 장벽이나 수율로 사용하지
않는다.

설치된 MOPAC 실행 파일을 지정하면 독립 ETKDG 초기 구조 세 개의 PM7 반복과
EPI Suite 원자료 7물질 × 조건 모델 온도 14개의 순물질 상 상태 행렬도 재현한다.

```powershell
python extended.py --mopac "C:\path\to\mopac.exe"
```

추가 산출물은 `pm7_repeats.csv`, `pm7_raw/`, `epi_temperature_matrix.csv`,
`extended.png`이며
핵심 결과와 해시는 기존 `summary.json`에 합쳐진다.
