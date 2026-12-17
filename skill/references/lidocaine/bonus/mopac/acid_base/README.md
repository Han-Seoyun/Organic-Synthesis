# U1 경로의 MOPAC 산·염기 분석

## 적용 대상

13주차 교안 4.3의 `CHARGES → PM6 pKa → 염기 비교` 순서를 리도카인 경로에 맞게 적용했다. 주 제출 경로의 S1 아마이드 형성과 S2 친핵성 치환에는 O–H 산을 염기가 먼저 제거하는 단계가 없다. 따라서 그 두 단계에 PM6 O–H pKa를 적용하지 않았다.

보존된 반응 가운데 O–H 산과 아민이 함께 있는 단계는 U1 Ugi 비교 경로다.

```text
2-(hydroxymethyl)benzoic acid + diethylamine + formaldehyde + isocyanide → lidocaine
```

산 `O=C(O)c1ccccc1CO`에는 카복실산 O–H와 벤질 알코올 O–H가 하나씩 있다. 디에틸아민은 별도로 추천된 염기가 아니라 U1의 반응물이며 양성자 수용체이기도 하다.

## 실행 결과

MOPAC 23.2.6에서 다음 형식전하를 확인했다.

| 구조 | MOPAC `CHARGES` 결과 |
|---|---:|
| 중성 U1 산 | 0, `NO CHARGES FOUND` |
| 카복실레이트 | −1 |
| 알콕사이드 | −1 |
| 디에틸아민 | 0, `NO CHARGES FOUND` |
| 디에틸암모늄 | +1 |
| 2,6-dimethylphenyl isocyanide | 전체 0, `NO CHARGES FOUND` |
| formaldehyde | 0, `NO CHARGES FOUND` |

같은 검사에서 S1의 2,6-dimethylaniline, chloroacetyl chloride, 중간체와 S2의 리도카인 유리염기는 모두 중성으로 확인했다. S1 조건 모델 v1 후보에 포함된 triethylamine은 중성, 그 짝산 triethylammonium은 +1이었다. Protonated lidocaine도 +1이었다. S1의 최종 선택 조건인 v2 FP에는 별도 염기가 없으므로 triethylamine 결과는 선택 조건의 필수 성분으로 해석하지 않는다. Protonated lidocaine 결과 역시 실제 분리 염 형태를 입증하지 않는다.

U1 isocyanide의 입력 SMILES에는 C−/N+ 내부 형식전하가 있지만 MOPAC `CHARGES` 출력은 전체가 중성이라는 `NO CHARGES FOUND`였다. 따라서 이 검사를 원자별 부분전하나 결합 극성 분석으로 확대하지 않는다.

중성 U1 산에 `PM6 pKa CHARGE=0`을 적용한 예측값은 다음과 같다.

| O–H 위치 | MOPAC 원자 번호 | PM6 pKa 예측 |
|---|---:|---:|
| 카복실산 O–H | 12 | 3.487 |
| 벤질 알코올 O–H | 19 | 12.336 |

카복실산 O–H가 두 위치 중 더 산성이라는 모델 내부 순서는 명확하다. 이 값은 MOPAC/COSMO의 계산 예측이며 실험값이 아니다.

## 해석 범위

- MOPAC `pKa` 키워드는 여기서 O–H 수소 두 개만 출력했다. 디에틸암모늄 N–H의 pKa는 이 실행으로 계산되지 않았다.
- 따라서 외부의 독립적인 짝산 pKa 근거 없이 이 결과만으로 산에서 디에틸아민으로의 양성자 이동 평형을 수치화하지 않는다.
- U1은 다성분 결합 반응이다. 산·염기 종분포가 아민의 친핵성에 영향을 줄 수 있지만, 단순한 사전 탈양성자화 단계로 다루지 않는다.
- 이 계산은 반응 속도, 수율, 선택성이나 실험 성공을 입증하지 않는다.
- S1·S2와 A2–A5에는 교안 방식으로 계산할 O–H 탈양성자화 단계가 확인되지 않았다. U1의 산·염기 결과를 그 단계들에 전용하지 않는다.

## 재현

기말고사 폴더에서 새 출력 디렉터리를 지정한다. 기존 `acid_base/`는 동결 결과이므로 덮어쓰지 않는다.

```powershell
python -B skill/scripts/lidocaine/bonus/mopac/acid_base.py `
  --mopac "C:\path\to\mopac.exe" `
  --out "results\lidocaine\mopac-acid-base-new"
```

원시 `.mop`, `.out`, `.arc`, 표준 출력과 오류, CSV, JSON 및 SHA-256 목록이 함께 저장된다. 입력 구조는 RDKit ETKDGv3와 MMFF94, 고정 seed `20261217`로 준비했다.

## 파일

- `summary.json`은 보고서 작성에 사용할 제한된 해석 계약이다.
- `formal_charges.csv`와 `u1_oh_pka.csv`는 표 형식 결과다.
- `raw/`는 MOPAC 원본 입출력이다.
- `manifest.json`은 생성 산출물의 해시, 실행 파일 해시와 버전을 기록한다. 이 설명 문서는 생성 후 작성되어 산출물 해시 목록에 포함되지 않는다.
