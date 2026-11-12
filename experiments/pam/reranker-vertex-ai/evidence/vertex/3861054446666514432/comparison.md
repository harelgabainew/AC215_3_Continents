# Reranker comparison: `3861054446666514432` (full)

| Run | Device | Epochs | Seconds | Train loss | Top-1 before | Top-1 after | MRR@5 after | Weights SHA-256 |
|---|---|---|---|---|---|---|---|---|
| cpu-3ep | CPU | 3 | 2818.2 | 0.3459 | 0.8543 | 0.9121 | 0.9140 | `f42f103178e9` |
| cpu-6ep | CPU | 6 | 5656.7 | 0.2075 | 0.8543 | 0.9160 | 0.9160 | `f4b02c529785` |
| cpu-3ep-repeat | CPU | 3 | 3129.0 | 0.3459 | 0.8543 | 0.9121 | 0.9140 | `7069fae313be` |
| gpu-3ep | Tesla T4 | 3 | 97.1 | 0.3548 | 0.8543 | 0.9108 | 0.9134 | `abbb6b844e0a` |
| gpu-6ep | Tesla T4 | 6 | 156.1 | 0.2142 | 0.8543 | 0.9160 | 0.9160 | `350e146f8452` |
| gpu-3ep-repeat | Tesla T4 | 3 | 89.0 | 0.3548 | 0.8543 | 0.9108 | 0.9134 | `bd09d0634798` |

| Question | Baseline → compared | Same weights | Δ top-1 | Δ MRR@5 | Top-1 changed | Fixed | Broken |
|---|---|---|---|---|---|---|---|
| noise | cpu-3ep → cpu-3ep-repeat | no | +0.0000 | +0.0000 | 0/762 | 0 | 0 |
| noise | gpu-3ep → gpu-3ep-repeat | no | +0.0000 | +0.0000 | 0/762 | 0 | 0 |
| epochs | cpu-3ep → cpu-6ep | no | +0.0039 | +0.0020 | 18/762 | 3 | 0 |
| epochs | gpu-3ep → gpu-6ep | no | +0.0052 | +0.0026 | 15/762 | 4 | 0 |
| device | cpu-3ep → gpu-3ep | no | -0.0013 | -0.0007 | 15/762 | 0 | 1 |
| device | cpu-6ep → gpu-6ep | no | +0.0000 | +0.0000 | 10/762 | 0 | 0 |

Metrics are on reused development rows. Read epoch and device deltas against the noise rows.
