# MOPAC PM7 supplementary analysis

> 실행 위치는 `skill/scripts/lidocaine/bonus/mopac/`이다. 아래에 `skill/`로 시작하는 명령은 기말고사 폴더에서 실행한다. 재계산은 복사본에서 수행한다.

This folder contains a reproducible semiempirical analysis of lidocaine free base and the S1 chloroacetamide intermediate. It is supporting evidence for a later Solar Pro 4 report, not a report itself.

Run `powershell -ExecutionPolicy Bypass -File run.ps1`. The script downloads the official MOPAC 23.2.6 Windows archive, verifies its published SHA-256, builds fixed-seed RDKit starting conformers, and runs neutral closed-shell `PM7 PRECISE GNORM=0.5` geometry optimizations. Raw MOPAC inputs, standard streams, `.out` and `.arc` files are retained. Optimized SDF files contain atom-level `MOPAC_PM7_MULLIKEN_CHARGE` properties. Atom indexes in `atom_roles.json` are one-based to match MOPAC output.

Interpretation limits:

- PM7 is a semiempirical gas-phase calculation on one starting conformer. It is not a conformational ensemble, solvent calculation, transition-state calculation, pKa calculation, or experimental validation.
- Heat of formation values from molecules with different formulas must not be subtracted as a reaction energy. The S1 intermediate and lidocaine are compared only through analogous local descriptors and charges.
- Mulliken charges are model- and basis-dependent qualitative descriptors. They do not establish reaction rate or selectivity.
- The `alpha_C-terminus` descriptor is C–Cl in S1 and C–N in lidocaine. It describes different bonds before and after substitution and must be labelled accordingly.
- Optimized structures support visualization and local geometry discussion. Discovery Studio accessibility analysis remains a separate workflow.

Software source: [openmopac/mopac](https://github.com/openmopac/mopac), release 23.2.6. The official project requests citation of DOI `10.21105/joss.08025` for scientific use.

## Verified result snapshot

Both jobs ended normally. Final gradient norms were 0.41683 for lidocaine and 0.47310 for S1, below the requested 0.5 cutoff. The amide groups remained close to planar: the optimized O=C–N–aryl dihedrals were -4.32° and 8.85°, respectively. PM7 Mulliken charges at the carbonyl carbon were +0.578 for lidocaine and +0.565 for S1. The corresponding alpha-carbon charges were -0.197 and -0.292. In S1 the leaving chlorine carried -0.116, while the tertiary nitrogen in lidocaine carried -0.451. These values support a limited local electronic comparison and do not constitute a reaction mechanism or activation-energy calculation.

Two independent executions produced byte-identical `molecule_summary.csv`, `reactive_center.csv`, and both optimized SDF files. Raw MOPAC `.out` files include execution timestamps, so their byte hashes are expected to change across runs.
