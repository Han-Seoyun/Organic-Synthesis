# EPI Suite MPBPWIN analysis

> 실행 위치는 `skill/scripts/lidocaine/bonus/epi/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

This directory is a reproducible property calculation packet, not a report. Run `python run.py` to submit seven public CAS numbers to the official EPI Suite beta web API and reproduce `summary.csv` plus the raw JSON responses. The request fixes `modules=physicalProperties`; every response reports MPBPWIN v1.44. Transient server errors are retried and results are staged, validated and promoted together, so a failed call does not replace a complete prior run with partial output.

The analytes are lidocaine free base, the isolated S1 chloroacetamide intermediate, the two S1 substrates, the S2 amine, dichloromethane and ethanol. CAS lookup is used so the response can include EPI's experimental evidence when available. `selectedValue` is retained together with `valueType`, allowing evidence values and model estimates to be distinguished.

## Interpretation boundary

`phase_25c_pure` compares 25 °C with the selected pure-compound melting and boiling points. It does not describe a solution, salt, mixture, concentration, pressure-dependent phase equilibrium, reaction conversion or thermal decomposition. In a reaction mixture a substrate can be dissolved even when its pure-compound phase is solid. Boiling-point comparisons identify volatility concerns, not automatic reaction failure.

For the retained condition candidates, ASKCOS v2 fingerprint proposed dichloromethane at 3.28 °C for S1 and ethanol at 60.61 °C for S2. Those temperatures remain below the selected boiling point of their corresponding solvent in `summary.csv`. The Graph candidate for S2 proposed dichloromethane at 3.43 °C. These comparisons use model-ranked conditions and must not be presented as experimentally validated operating windows.

`condition_assessment.csv` applies those three candidate temperatures to pure-component phase ranges. Its main practical signals are that the S1 intermediate is a predicted pure solid under both S2 candidates, and lidocaine's evidence melting point is above both S2 candidate temperatures. This makes dissolution, mixing and possible product crystallization worth checking experimentally. Under the 60.61 °C fingerprint candidate, pure diethylamine is above its evidence normal boiling point of 55.5 °C, creating a material volatility and containment concern. Ethanol remains below its 78.2 °C evidence boiling point by 17.59 °C. These are screening flags. Solution composition, pressure and reflux can change the observed state and loss rate.

The downloadable MPBPNT.exe installation was detected, but it exposes an interactive Windows batch dialog and no verified command-line interface. Passing `/?` opened the program and did not produce CLI help. The calculation therefore uses EPA's official beta web service, whose `/api` document identifies an unauthenticated EPI Suite API. EPA currently directs users to the beta web program because the downloadable 4.11 program has technical difficulties. The local executable was not automated through screen clicks.

Important limits follow. EPI estimates can have substantial error. The lidocaine CAS response selects an experimental melting point but an estimated boiling point and vapor pressure. The raw responses are authoritative for which value was selected. The exact API response can change if the service or embedded evidence database is updated, so `manifest.json` records the API version and hashes this run.
