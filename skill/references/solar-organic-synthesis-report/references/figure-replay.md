# Lidocaine free base | Korean Solar Mini 4.5 workflow

This fixed-target assignment takes precedence over generic new-target examples. Preparation stops after checking evidence, instructions and preview figures. Only start authorship on an explicit report request. Use a fresh Solar Mini 4.5 session for both Korean figure wording and Korean manuscript. Keep the exact model ID, settings, input hashes, prompts and unedited responses for each stage. If prose or labels need revision, change the skill prompt and repeat the affected Solar stage. Do not edit the output by hand.

## Offline replay from the submission root

Use Python 3.12.1 and the versions in [requirements.txt](../../lidocaine/requirements.txt). No synthesis model, API or previous report is required for this check.

```powershell
python -m pip install -r skill/references/lidocaine/requirements.txt
python skill/scripts/lidocaine/figures.py
python skill/scripts/solar-report/build_instructions.py --course organic-synthesis --output solar-bundle.json
```

Use an unused bundle filename. The bundle contains instructions only. Supply its instructions field alongside the evidence separately. Start at [evidence.md](../../lidocaine/inputs/evidence.md), then read run_manifest.json, steps.json, forward_checks.json, synthex/status.json, synthex/comparison.json, comparison.csv, yields/summary.csv and drfp_yield/metrics.json under skill/references/lidocaine/inputs. Consult the indexed raw data to resolve claims. The original run manifest describes the larger analysis archive. hashes.json defines the portable subset. Do not require excluded logs or rely on local paths in historical metadata. Identify evidence by relative path and step, variant or JSON key. Record claims, blocked interpretations and source IDs before drafting. Check the literature against its cited source before quoting specifics. Omit unsupported details.

## Figure contract

[figures.py](../../../scripts/lidocaine/figures.py) runs load → render twice. UTF-8 CSV, decimal point, fixed order S1, S2 (= A1), U1, A2 to A5. Never pool steps or sort by predicted yield. The first two rows are sequential. U1 and the other alternatives are separate comparisons.

| PNG and function | Input CSV and columns | Selection and display |
|---|---|---|
| route.png · structures | comparison.csv · step_id, reaction | S1, S2, U1. Check steps.json and display the corresponding frozen RDKit PNG for each forward reaction. U1 omits precursor preparation. 10 × 6.91 in. |
| alternatives.png · structures | comparison.csv · step_id, reaction | A2–A5 in search order. Same structure check, one image per row. 10 × 8.88 in. |
| conditions.png · conditions | comparison.csv · step_id, reaction, v2_fp_C, v2_graph_C, v2_fp_agents, v2_graph_agents, parrot_top1_agents. conditions/raw/parrot.csv · rxn_smiles, top-k, solvent1 | 10 × 5.4 in. Each ASKCOS v2 first recommendation excludes reactants from the agent list. Check K minus 273.15 rounded to two decimals. Match Parrot top-1 after RDKit canonicalization and sorting components on each side. Blue circles indicate FP, orange diamonds Graph. The connector shows disagreement, gold marks S2. ASKCOS FP·Graph와 Parrot의 용매를 각각 표시한다. |
| yields.png · yields, left | yields/summary.csv · step_id, condition_source, reaction, drfp_predicted_yield_pct. comparison.csv · step_id, drfp_baseline_pct, parrot_top1_drfp_pct, askcos_fp_selected_drfp_pct | 10 × 5.55 in overall. One value per step and variant, baseline / parrot_top1 / askcos_fp_selected. Check 20 values against raw DRFP JSON. YlGnBu fixed 55–70%, two decimals, grey N/A for U1 FP only. No temperature input. |
| yields.png · yields, right | drfp_yield/evaluation.csv · observed_pct, predicted_pct | All 3,199 rows, no filter or sampling. Both axes 0–100%, dashed orange identity line. Recompute mean absolute error in percentage points and R² = 1 − SSE/SST against metrics.json within 1e−10. Display two and three decimals respectively. |

Use Agg, white background, Malgun Gothic 11 pt with DejaVu Sans fallback for symbols, 18 pt bold Figure.suptitle at y=0.975 above 12 pt bold panel titles. Export 300 dpi PNG. Ink #16324A, blue #1266A3, orange #C45312, gold #FFF2CF, grid #DCE5EB. Keep units on axes, legends above temperature points and inside the scatter panel. Use DCM, EtOH, THF, 1,2-DCE, FP, pp and N/A consistently. Clarify ambiguous labels in the caption when needed. Missing auxiliary agent does not mean solvent-free.

Reject a failed input hash, unexpected row, inconsistent value, clipped title or different PNG hashes across the two runs. Save verification.json with environment, script, labels and hashes. Compare to archived verification.json in a separate output directory using --out. Across rendering environments inspect pixels and labels separately if bytes differ. Check final page size, atom labels, arrows, axes and captions visually.

## Length and visual priorities for Solar Mini 4.5

Use exactly 11 pt for all body text in the DOCX. Deliver one DOCX only. Temporary renderings are for layout checks only. The complete submission, including any cover, figures, tables, references and appendices, must fit within 20 pages. There is no minimum length. Stop once the required evidence, limitations and conclusion are clear.

Before drafting, allocate space by question. Favor concise visual explanations. Use reaction schemes for structures, a combined step table for exact conditions and yields, and comparison plots for meaningful differences. Select only the figures that add distinct evidence. Interpret each exhibit in one or two sentences without repeating its caption or listing its values again. Keep full logs in the repository.

On revision, compare the page, figure and table counts with the previous draft. Justify any increase by a missing requirement or improved legibility. Remove duplication before adding space. Preserve required evidence, structure readability, failures and citations. Never shrink body text to fit.

## Authoring stages for a later report request

1. Use solar_draft.py for labels4 and draft_figures.py for figures. The eight generated label groups follow assets/labels4.txt. Names and numbers of required figures follow conclusion_contract.json. Additional source figures use verified archived files.
2. Give Solar the verified figures, labels, evidence and combined instructions. Request original Korean captions below each numbered figure and a natural Korean academic report of at most 20 pages including references. Lead with the target structure and reason for selecting lidocaine. Compare the literature two-step sequence, net Ugi reaction and five exported AiZynthFinder steps without counting the final substitution twice. Attribute the full two-step independent match to SynthEx candidate 2 and the final substitution match to the first AiZynthFinder export. Distinguish 23 stock-list-complete candidates out of 49 from laboratory success. Separate initial RouteJSON validation from the later `origin: generated` SynthEx run. Use the fixed Ugi reaction SMILES rather than naming substituted starting materials from memory. Link every condition and predicted step yield to its source and reaction. Discuss S2 solvent and 57.18 °C model-temperature disagreement, v1 unit limitations, missing U1 FP agent, A2 grouping and A5 precursor complexity. Keep Yield-BERT raw values out of percentage plots. Compare general holdout error with small prediction differences without claiming statistical significance. Conclude which evidence supports further evaluation and which uncertainties remain. No experimental yield, unsupported overall yield, or unperformed bonus analysis. Cite all 13 verified sources in context. Use repository links from model_settings.
3. Require all figures in conclusion_contract.json and all ten named tables in course_tables.py. Validate numerical values, model ownership, execution chronology, captions and conclusion claims against current source files. Run one separate Solar Mini 4.5 MAX semantic audit on the same canonical data and manuscript. The audit returns findings only. Review the rendered DOCX, verify the author logs and compare independent runs by reaction, values, units, limitations, source links and conclusion. Record pending checks explicitly. Identical figure bytes alone do not establish Solar reproducibility.


## Updated evidence for the same target

Read [the supplementary evidence](../../lidocaine/bonus/README.md) after the original packet. This addition supersedes the earlier absence of MOPAC, EPI Suite and Discovery Studio results. Run python skill/scripts/lidocaine/bonus/plots.py to check the additional inputs. Compare PM7 site charges and dipoles, MPBPWIN pure-component transition temperatures against S1/S2 predictions, and Discovery Studio views of the S2 substrate. Cite the linked raw files and preserve the specified limitations. Supply separate Korean Solar label arrays for the two additional figures as described there. Read the independent SynthEx and live harness evidence in the supplement. It supersedes earlier absence statements for these two tasks. Use the two verified nonempty routes and explicitly mention the failed third strategy. Distinguish structured fact accuracy from keyword scoring and formatting. The frozen solar-bundle.json is historical. Use solar-bundle-live.json for subsequent authorship.

## Current print edition
All earlier step identifiers are internal joins. Replace them in every displayed label by the corresponding reaction name. The first figure is the verified target structure. Orange highlights the amide C–N bond and teal the tertiary amine C–N bond to the adjacent methylene. Use RDKit on the verified target SMILES and Matplotlib for the explanatory labels. Use the scripts in the course SKILL.md for the generated panels, archived figures and the manuscript. Do not output internal identifiers or a report status footer.
