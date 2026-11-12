"""The six runs of one pipeline job and the pairs the compare step reports.

Single source for pipeline.py (task names, devices, epochs) and compare.py.
Repeats share every setting with their baseline: their difference is run-to-run noise.
"""

RUNS = {
    "cpu-3ep": {"device": "cpu", "epochs": 3},
    "cpu-6ep": {"device": "cpu", "epochs": 6},
    "cpu-3ep-repeat": {"device": "cpu", "epochs": 3},
    "gpu-3ep": {"device": "cuda", "epochs": 3},
    "gpu-6ep": {"device": "cuda", "epochs": 6},
    "gpu-3ep-repeat": {"device": "cuda", "epochs": 3},
}

# (question, baseline run, compared run)
PAIRS = (
    ("noise", "cpu-3ep", "cpu-3ep-repeat"),
    ("noise", "gpu-3ep", "gpu-3ep-repeat"),
    ("epochs", "cpu-3ep", "cpu-6ep"),
    ("epochs", "gpu-3ep", "gpu-6ep"),
    ("device", "cpu-3ep", "gpu-3ep"),
    ("device", "cpu-6ep", "gpu-6ep"),
)
