# Offline theorem replay

Install the toolchain in `lean-toolchain` once. Then run `sh replay.sh` after extracting this archive. No solver or network is needed for the replay.

The target is `SquareFreeProgressions.squareFreeFiveEight` in `Solved.lean`. The file checks the executable positional semantics and the archived LRAT refutation using Lean's native evaluator. It prints the exact theorem type and both generated native-evaluation axioms. The mathematical reduction and the soundness theorem for the LRAT checker are proved in Lean. The computation trusts the Lean native compiler and runtime.

`instance.json` supplies the pairs and square exclusions. `replay.lrat.txt` is an LRAT proof trimmed and shifted for Lean's checker. The original positional data are in `obstruction.json`. To regenerate the original DIMACS, run `python3 obstruction_cnf.py obstruction.json obstruction.cnf`. The CaDiCaL binary bundled with Lean can generate a fresh proof via `cadical --lrat --binary obstruction.cnf proof.lrat`. `PrepareReplay.lean` shows the trim and numbering conversion. The solver is outside the proof's trust requirements because Lean checks the resulting certificate.

The reading edition explains the encoding, scope, and priority assessment. The 4096 cutoff is an upper bound on the first impossible length. The proof does not determine that first length.
