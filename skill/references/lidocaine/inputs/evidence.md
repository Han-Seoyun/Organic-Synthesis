# Lidocaine evidence packet

## Scope and target

This packet freezes the verified inputs for an English Solar Pro 4 report about lidocaine free base. The target is PubChem CID 3676, SMILES `CCN(CC)CC(=O)Nc1c(C)cccc1C`, formal charge 0. Salt forms and protonated structures are outside scope.

Lidocaine was selected because its synthesis supports comparison of several bond-forming strategies, including the conventional chloroacetamide sequence, a literature Ugi reaction, and five AiZynthFinder disconnections. Its two nitrogen environments and sterically encumbered 2,6-dimethyl anilide also support a chemically meaningful discussion of model limitations. This is a selection rationale, not a claim of clinical superiority.

## Evidence index

- `run_manifest.json` records the fixed target, model revisions, run status, search counts, route mapping, and original artifact hashes.
- `steps.json`, `routes.json`, `search.log`, and `forward_checks.json` preserve the seven forward reactions, five exported AiZynthFinder routes, search evidence, and forward-template checks.
- `S1.png`, `S2.png`, `U1.png`, and `A2.png` through `A5.png` are the structure diagrams mapped to those step IDs.
- `conditions/provenance.json` and `conditions/raw/` preserve ASKCOS v1/v2 and Parrot inputs and responses. `conditions/detail.json` and `conditions/top.json` connect the candidates to selected condition variants.
- `yields/summary.csv` is the step-by-condition yield table. `yields/raw/` contains the frozen DRFP and Yield-BERT inputs and raw outputs. `yields/run_manifest.json` records the yield sub-run.
- `drfp_yield/metrics.json` and `drfp_yield/evaluation.csv` contain the held-out evaluation metrics and 3,199 evaluation rows used to characterize DRFP uncertainty.
- `comparison.csv` is the compact cross-model table derived from the raw artifacts.
- `synthex/status.json` and `synthex/comparison.json` delimit what the local SynthEx check did and did not establish.
- `hashes.json` provides a SHA-256 digest for every other file in this packet using paths relative to this directory.

## Route and model diversity

AiZynthFinder completed 100 search iterations, returned 49 candidates, marked 23 as stock-solved, and exported five routes. The comparison set also includes the two-step conventional sequence S1 to S2 and a one-step Ugi literature comparison U1. S2 is identical to the first exported AiZynthFinder forward step. U1 is a literature-derived net reaction and does not model precursor preparation.

Reaction conditions were generated with ASKCOS v1, ASKCOS v2 fingerprint, ASKCOS v2 graph, and Parrot. The retained v2 files contain the top five recommendations for every step. Parrot retains the top 15 candidates per step. Yield artifacts cover the reaction-only baseline, the Parrot top-1 condition, and the selected ASKCOS v2 fingerprint condition. DRFP outputs are in percent. Yield-BERT values remain raw model outputs because the inverse scaling information needed to interpret them as percentages was unavailable.

## Sources and provenance

The conventional sequence is linked in the run evidence to [the continuous-flow lidocaine study](https://pmc.ncbi.nlm.nih.gov/articles/PMC6391944/). The Ugi comparison is linked to [the 2023 Reaction Chemistry & Engineering study](https://pubs.rsc.org/en/content/articlehtml/2023/re/d2re00454b). Model repository revisions and modification status are recorded in `run_manifest.json`. The applicable upstream repositories are listed by the course skill and must be cited from that skill when the report is produced.

## Required limitations and blockers

- No experimental lidocaine yield was measured in this project. Every value in `yields/summary.csv` is a model output.
- DRFP plus ExtraTrees achieved held-out MAE 20.51 percentage points and R2 0.078 on 3,199 general reaction examples. This is not a lidocaine-specific validation. Differences of only a few predicted percentage points cannot establish a route ranking.
- ASKCOS scores are candidate-ranking scores. They are not reaction success probabilities or yields. ASKCOS v2 temperature values were supplied in kelvin and converted to degrees Celsius in `comparison.csv`.
- A missing auxiliary agent is missing model output and must not be interpreted as a solvent-free reaction. Predicted agents, temperatures, and amounts require experimental review before use.
- Forward-template production of the target verifies graph consistency only. It does not prove feasibility, selectivity, safety, precursor availability, or laboratory success.
- SynthEx performed deterministic validation and rendering of supplied RouteJSON. It did not make an independent Gemini planning prediction. The report must describe this item as validation-only.
- The AiZynthFinder A2 representation combines three components in one reaction. A5 begins from a precursor that already contains much of the target scaffold. These differences must be considered when discussing route diversity and practical value.
- MOPAC, EPI Suite, Discovery Studio Visualizer, and multi-harness comparisons are not evidenced in this packet. They must be marked not performed unless separate verified artifacts are added.

This file is an evidence guide. It is not the final report and must not be cited as primary experimental evidence where the underlying artifacts or literature source are available.
