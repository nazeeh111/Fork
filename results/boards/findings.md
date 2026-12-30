# Synthetic board stress study

Synthetic test fixtures only, scored against ngspice with independent nodal analysis.

Every row starts with the same pilot. The second stage allows at most two paid tests costing at most twelve credits. A test can directly purchase an operating-tone reading. All published figures include undecided and inconsistent cases. The point fit and coarse grid are uncertified pilot controls.

| Stage | Method | n | Violating | Decisions | Correct | Detected failures | False releases | False rejects | Missed failures | Queries | Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pilot | 5-interval grid | 48 | 30 | 35 | 20 | 2 | 15 | 0 | 28 | 0 | 0 |
| pilot | Single fit | 48 | 30 | 48 | 19 | 1 | 29 | 0 | 29 | 0 | 0 |
| pilot | No resonance | 48 | 30 | 36 | 18 | 0 | 18 | 0 | 30 | 0 | 0 |
| pilot | Full envelope | 48 | 30 | 12 | 8 | 0 | 4 | 0 | 30 | 0 | 0 |
| pilot | Unrestricted passive | 48 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | 0 | 0 |
| after | No resonance | 48 | 30 | 36 | 18 | 0 | 18 | 0 | 30 | 0 | 0 |
| after | Full envelope | 48 | 30 | 40 | 36 | 18 | 4 | 0 | 12 | 58 | 338 |
| after | Unrestricted passive | 48 | 30 | 48 | 48 | 30 | 0 | 0 | 0 | 87 | 513 |
| after | Fixed pair | 48 | 30 | 40 | 36 | 18 | 4 | 0 | 12 | 56 | 348 |
| after | Random order | 48 | 30 | 22 | 18 | 8 | 4 | 0 | 22 | 61 | 251 |
| after / nominal | No resonance | 32 | 14 | 24 | 18 | 0 | 6 | 0 | 14 | 0 | 0 |
| after / outside | No resonance | 16 | 16 | 12 | 0 | 0 | 12 | 0 | 16 | 0 | 0 |
| after / nominal | Full envelope | 32 | 14 | 32 | 32 | 14 | 0 | 0 | 0 | 43 | 253 |
| after / outside | Full envelope | 16 | 16 | 8 | 4 | 4 | 4 | 0 | 12 | 15 | 85 |
| after / nominal | Unrestricted passive | 32 | 14 | 32 | 32 | 14 | 0 | 0 | 0 | 62 | 370 |
| after / outside | Unrestricted passive | 16 | 16 | 16 | 16 | 16 | 0 | 0 | 0 | 25 | 143 |
| after / nominal | Fixed pair | 32 | 14 | 32 | 32 | 14 | 0 | 0 | 0 | 41 | 253 |
| after / outside | Fixed pair | 16 | 16 | 8 | 4 | 4 | 4 | 0 | 12 | 15 | 95 |
| after / nominal | Random order | 32 | 14 | 16 | 16 | 6 | 0 | 0 | 8 | 44 | 187 |
| after / outside | Random order | 16 | 16 | 6 | 2 | 2 | 4 | 0 | 14 | 17 | 64 |
| checked / outside | No resonance | 17 | 16 | 13 | 1 | 0 | 12 | 0 | 16 | 0 | 0 |
| checked / within | No resonance | 31 | 14 | 23 | 17 | 0 | 6 | 0 | 14 | 0 | 0 |
| checked / outside | Full envelope | 17 | 16 | 9 | 5 | 4 | 4 | 0 | 12 | 17 | 97 |
| checked / within | Full envelope | 31 | 14 | 31 | 31 | 14 | 0 | 0 | 0 | 41 | 241 |
| checked / outside | Unrestricted passive | 17 | 16 | 17 | 17 | 16 | 0 | 0 | 0 | 27 | 155 |
| checked / within | Unrestricted passive | 31 | 14 | 31 | 31 | 14 | 0 | 0 | 0 | 60 | 358 |
| checked / outside | Fixed pair | 17 | 16 | 9 | 5 | 4 | 4 | 0 | 12 | 17 | 107 |
| checked / within | Fixed pair | 31 | 14 | 31 | 31 | 14 | 0 | 0 | 0 | 39 | 241 |
| checked / outside | Random order | 17 | 16 | 6 | 2 | 2 | 4 | 0 | 14 | 19 | 67 |
| checked / within | Random order | 31 | 14 | 16 | 16 | 6 | 0 | 0 | 8 | 42 | 184 |

The nominal group originally counted 32 designs. The independent conversion of board-12 found a 73.3605 kHz pole above the 60 kHz limit. Only 31 nominal recipes were confirmed by in-range witnesses. The other 17 include that ladder and the 16 deliberately sharp or oversized modes. The planned grouping and the additional checked grouping are both shown. Only the independent replay of the equivalent ladder uses a wider pole range. The original proposals, evidence, thresholds and forecasts are unchanged. A recipe outside the envelope may still admit an in-range equivalent at the finite observations.

A false release here means a simulated breach despite a passing decision. For an approximation or a narrower envelope this is a miss under that model. Inspect the relevant receipt and its declared uncertainty set. Cost does not include the common pilot. The grid and point fit have no paid final stage.

These are deliberately constructed stress cases with one deterministic simulator per part recipe. The sweep is noise free and the tolerances are assumed. No general release rate or hardware savings follow from these numbers.
