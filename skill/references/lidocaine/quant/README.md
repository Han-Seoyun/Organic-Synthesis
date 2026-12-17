# 수율 모델 적용 범위와 문헌 수율 비교

> 실행 위치는 `skill/scripts/lidocaine/quant/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

`reproduce_quant.py`는 동봉된 DRFP 평가 원자료와 리도카인 수율 예측 원자료만 읽어 다음 결과를 재현한다.

- 평가 3,199건의 MAE, RMSE, R² 및 median baseline MAE
- 고정 seed 20261216을 사용한 MAE bootstrap 95% 구간
- 최대 학습 Tanimoto 구간별 표본 수와 MAE
- 리도카인 반응별 최대 학습 Tanimoto와 해당 구간 오차
- Ugi 문헌 분리수율 및 전통 flow 합성 문헌 수율과의 서술적 비교

```powershell
python skill/scripts/lidocaine/quant/reproduce_quant.py
```

출력은 `summary.json`, `domain.png`, `literature_yield.png`이다. 차트 입력은 `domain.csv`와 `literature_yield.csv`, 재현 규칙은 `figure_manifest.json`에 저장한다. 그림은 Matplotlib, 맑은 고딕, 300 DPI로 생성한다.

```powershell
python -B -m unittest discover -s skill/scripts/lidocaine/quant
```

문헌 수율은 모델 입력과 동일한 조건의 외부 검증값이 아니다. Ugi 모델 입력은 조건과 phthalide 부산물을 생략한 주생성물 중심 표현이다. 전통 경로의 문헌값은 최적화된 flow 공정의 단계 또는 전체 수율이며 DRFP 값은 개별 단계의 점 추정치다.

## 문헌

- Cerra B, Blondeau C, Cannalire R, Giustiniano M, Tali Shandiz S, Gioiello A. *Isocyanide chemistry enabled by continuous flow technology*. Reaction Chemistry & Engineering. 2023;8:656–660. DOI 10.1039/D2RE00454B. Scheme 5 reports isolated lidocaine yield 69%.
- Fitzpatrick DE et al. *Across-the-World Automated Optimization and Continuous-Flow Synthesis of Pharmaceutical Agents Operating Through a Cloud-Based Server*. Angewandte Chemie International Edition. 2018. DOI 10.1002/anie.201809080. 이 논문이 선행 연구의 전통 flow 전체 수율 85%와 90%를 재인용한다. 이 패킷에서는 원 논문을 별도로 검증하지 않았으므로 두 값을 재인용으로 표시한다. 출처가 확정되지 않은 1단계 분리수율은 정량 비교에서 제외한다.
