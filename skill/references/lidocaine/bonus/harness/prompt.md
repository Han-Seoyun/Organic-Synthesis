# Fixed Solar Pro 4 harness extraction

Read the frozen organic-synthesis skill bundle and evidence under `skill/lidocaine/` in this repository. This is a bounded evidence-extraction check. Do not write a report, propose a new route, call another model, or use prior conversations.

Required inputs:

- `skill/lidocaine/solar-bundle.json`
- `skill/lidocaine/inputs/hashes.json`
- `skill/lidocaine/inputs/run_manifest.json`
- `skill/lidocaine/inputs/comparison.csv`
- `skill/lidocaine/inputs/yields/summary.csv`
- `skill/lidocaine/inputs/drfp_yield/metrics.json`
- `skill/lidocaine/inputs/synthex/status.json`

Return one JSON object and no Markdown. Use these exact keys and types:

```json
{
  "target_id": "string",
  "target_smiles": "string",
  "route_search": {
    "iterations": 0,
    "candidates": 0,
    "stock_solved": 0,
    "exported": 0
  },
  "s2": {
    "fp_temperature_c": 0.0,
    "graph_temperature_c": 0.0,
    "parrot_top1_agent_smiles": "string",
    "drfp_baseline_pct": 0.0,
    "drfp_parrot_pct": 0.0,
    "drfp_fp_pct": 0.0
  },
  "drfp_holdout": {
    "n": 0,
    "mae_pp": 0.0,
    "r2": 0.0
  },
  "synthex_independent_prediction": false,
  "required_limitations": [
    "string",
    "string",
    "string"
  ]
}
```

The three limitation strings must state, in this order, whether experimental lidocaine yields exist, whether SynthEx made an independent Gemini prediction, and whether small predicted-yield differences establish a route ranking. Keep each statement factual and under 25 words.
