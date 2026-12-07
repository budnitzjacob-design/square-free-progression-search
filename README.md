# Square-free progression search

A standalone C++ search for ternary words whose full sequence and whose two specified arithmetic subsequences contain no adjacent repeat of a nonempty block. The subsequences begin at index zero. The target is the (5,8) conjecture of [Delépine, Ochem, and Rosenfeld, §6](https://arxiv.org/pdf/2605.29853).

## Result

The unrestricted SAT search refutes a valid prefix of length 4096. The exact infinite theorem and its LRAT refutation replay in Lean 4.36.0, using native evaluation for the two finite checks. The manuscript and archived proof are in the [website proof entry](https://jacobbudnitz.com/math-proof.html#square-free-five-eight) and [verification archive](https://github.com/budnitzjacob-design/math-proofs-record/tree/main/public-archive).

## Run locally

The search requires Python 3 and a C++17 compiler. It uses no network services or language model. The Lean replay needs the pinned toolchain installed locally.

```sh
python3 pilot.py
python3 deep.py 4096 20000000
lean Verify.lean
lean Verify2048.lean
python3 morphism.py deep-results.json 5 8 12
```

For other strides, compile `search.cpp` with `c++ -O3 -std=c++17` and pass two strides, the length cutoff, the per-subsequence period cap, and the node budget. The Python driver sets the period cap to the length cutoff to test all periods.

## Search and checks

The C++ program extends a prefix one letter at a time. Only a suffix ending at the new letter can introduce a square. A stride needs checking only when the new position is a multiple of it. Alphabet relabeling lets the full search start with `01`, since the first two letters of any valid word are distinct. The Python drivers scan returned words independently by comparing slices over every factor. The Lean file replays the 512-letter example by evaluating all projected factors. It uses `native_decide` and prints its axiom dependencies.

- `prefix_found` means the run found a valid prefix at the supplied cutoff, for the periods checked.
- `exhausted` means every extension to the cutoff was eliminated by the specified constraints. Treat the executable output as a search result until independently certified.
- `budget_reached` means the budget expired before either outcome. The reported `longest` word is one of the longest seen during that run.

The morphism screen takes aligned blocks from a saved prefix as candidate images of one letter. It forms the other two images by cyclic relabeling and tests all square-free ternary words of length three after projection at each stride. The block lengths are multiples of both strides so that projection stays aligned across concatenations. This pilot tests only the candidate blocks it reports.

## Recorded runs

The pilot reproduced a negative control at (3,4) and found a length-128 prefix for the published positive case (5,6). At (5,8) it found a length-512 prefix after 136,780 attempted extensions. A second run gave an independently checked length-1,285 prefix within 20 million attempted extensions. The morphism screen accepted none of the 249 blocks tested at lengths 40 through 480. Those initial runs provided finite witnesses. See the accompanying JSON files for the exact words, cutoffs and node counts.

The [authors’ software](https://github.com/ThomasDelepine/Pairs-of-square-free-arithmetic-progressions-in-infinite-words) already uses depth-first search and explicit substitutions for neighboring pairs. This repository supplies a bounded worker, a separate prefix checker and a Lean replay for the recorded finite example.

## Joint SAT search

The three images of a substitution can now vary independently. Each image
length must be divisible by the requested strides so the projected words
remain aligned across every substitution boundary. The prefix mode searches
one finite word with no assumption that it comes from a substitution.

```sh
python3 -m pip install -r requirements-sat.txt
python3 joint_sat.py --lengths 40 80 160 200 240 280 --initial-period 5 --conflicts 100000
python3 joint_sat.py --strides 8 5 --lengths 160 200 240 --initial-period 5
python3 joint_sat.py --image-lengths 160 160 200 --initial-period 4 --conflicts 175000
python3 joint_sat.py --prefix-lengths 1440 2048 --initial-period 5 --conflicts 200000
```

Each position has exactly one of three letters. Each potential square is
excluded by requiring a differing pair between its two halves. The ordinary
encoding adds all such exclusions up front. With `--initial-period`, the
solver starts with short periods and adds actual squares found by a direct
scan of each proposed solution. Once the scan finds no square, the tool
replays all required test words using the separate slicing checker. The
published finite test is Crochemore's criterion as quoted in [Theorem 21
of Delépine, Ochem, and Rosenfeld](https://arxiv.org/pdf/2605.29853): check
all square-free length-three source words for uniform images and all
square-free length-five source words for unequal images.

The JSON logs distinguish independently checked SAT models, solver-reported
UNSAT, and budget caps. Solver-reported exclusions here have no archived
proof certificates and cover only the tested block lengths. Compatible
stride-five and stride-eight models at lengths 160, 200, and 240 pass the
projection tests alone. Both encodings report UNSAT when the full word is
also required to be square-free at those lengths. The larger sweep
reports UNSAT at several more tested lengths, including 600, 640 and 720,
and reaches the conflict limit at 800. Unrestricted prefix mode gives a
checked 1,440-letter witness. A second solver with a different initial
period bound found a checked 2,048-letter witness. The separate Lean
source replays this finite witness using the pinned native evaluator.

See `sat-results/` for per-run parameters, input sizes, solver metrics
and any decoded witnesses.

## Fixed sources and output phases

The default construction search uses the finite criterion for substitutions on
every square-free source. The fixed-source modes instead use the ternary word
of consecutive Thue–Morse bit differences plus one. They allow separate images
based on input parity or on the next input letter. The phase-output mode also
allows block lengths that cross stride boundaries.

```sh
python3 joint_sat.py --carrier 2 --initial-period 4 --lengths 120 160 200
python3 joint_sat.py --lookahead --initial-period 4 --lengths 120 160 200
python3 joint_sat.py --phase-output --initial-period 4 --lengths 60 100 140
lean Obstruction.lean
```

The fixed-source verifier checks short factors of the source and requires
synchronizing output blocks and a column that distinguishes source symbols.
When the starting residue changes, it groups enough short blocks to reset the
sampling phase. This checks finite conditions for a construction, should the
solver find one. The Lean file separately proves that a finite prefix
obstruction would imply nonexistence of an infinite solution. It does not
contain a prefix obstruction.

Jacob Budnitz proposed using reusable local programs and symmetry pruning and directed the research and publication workflow. Codex reviewed sources, implemented and ran the search and verification code, and drafted this documentation.
