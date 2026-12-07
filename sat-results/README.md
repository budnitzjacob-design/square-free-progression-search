# SAT run settings

All runs used Python 3.12, python-sat 1.9.dev26, and CaDiCaL 1.9.5 unless stated below. Full encodings enumerate squares up front. Lazy encodings start at the listed period limit and add violated constraints. Each finite witness was checked by direct slicing.

| File | Projection strides | Encoding and conflict budget per case |
|---|---|---|
| full-small | 8, 5, 1 | Full, 50000 |
| full-medium | 8, 5, 1 | Full, 100000 |
| projected-spectrum | 1 | Full, 20000 |
| projections | 8, 5 | Full, 30000 |
| lazy-holdout | 8, 5, 1 | Lazy, period 5, 100000 |
| extended | 8, 5, 1 | Lazy, period 5, 250000 |
| nonuniform | 8, 5, 1 | Lazy, period 4, 175000 |
| scale | 1 for length 13, otherwise 8, 5, 1 | Lazy, period 5, 20000 for the control and 300000 otherwise |
| prefix | 1, 3, 4 at length 25; 1, 5, 6 at length 128; 1, 5, 8 otherwise | Lazy, period 5; budgets 5000, 20000, 125000, 200000 respectively |
| prefix-second-solver | 8, 5, 1 | Glucose 4.2, lazy, period 8, 600000 |

UNSAT rows record solver decisions for the supplied finite constraints. The files contain no UNSAT certificates. The 2048-letter SAT witness also has a separate offline Lean replay using the native evaluator.

The fixed-carrier runs use the same solver and lazy period four:

| File | Search | Conflict budget |
|---|---|---|
| carrier-aligned | Aligned blocks on the Thue–Morse difference source | 160000 |
| carrier-parity | Separate aligned images at even and odd input indices | 140000 |
| carrier-lookahead | Separate aligned images for adjacent source letters | 160000 |

The published-morphism audit used the actual Table 1 images at authors' repository revision `453745c1eb2f4a3cba7670b90fe11cc044d0689f`. It uses no SAT solver. Its span statistics are clipped to the sampled windows.
