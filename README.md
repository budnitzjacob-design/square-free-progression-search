# Square-free progression search

A standalone C++ search for ternary words whose full sequence and whose two specified arithmetic subsequences contain no adjacent repeat of a nonempty block. The subsequences begin at index zero. The target is the open (5,8) case of [Delépine, Ochem, and Rosenfeld, §6](https://arxiv.org/pdf/2605.29853).

## Run locally

The search requires Python 3 and a C++17 compiler. It uses no network services or language model. The Lean replay needs the pinned toolchain installed locally.

```sh
python3 pilot.py
python3 deep.py 4096 20000000
lean Verify.lean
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

The pilot reproduced a negative control at (3,4) and found a length-128 prefix for the published positive case (5,6). At (5,8) it found a length-512 prefix after 136,780 attempted extensions. A second run gave an independently checked length-1,285 prefix within 20 million attempted extensions. The morphism screen accepted none of the 249 blocks tested at lengths 40 through 480. The infinite (5,8) question remains open in this work. See the accompanying JSON files for the exact words, cutoffs and node counts.

The [authors’ software](https://github.com/ThomasDelepine/Pairs-of-square-free-arithmetic-progressions-in-infinite-words) already uses depth-first search and explicit substitutions for neighboring pairs. This repository supplies a bounded worker, a separate prefix checker and a Lean replay for the recorded finite example.

Jacob Budnitz proposed using reusable local programs and symmetry pruning and directed the research and publication workflow. Codex reviewed sources, implemented and ran the search and verification code, and drafted this documentation.
