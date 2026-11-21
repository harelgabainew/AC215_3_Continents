# Local generation candidate decision

The initial installed general Qwen2.5 14B model passed a short capability probe.
The first full report trial hit the local grammar's large bounded-string expansion
limit; three failed receipts are retained in reports-01. Removing string-length
bounds from the provider grammar fixed transport; the full application validator
still enforces them. No validation rule was weakened.

The next 14B trial generated a real 1,195-token case in 275.96 seconds. It was
rejected because two narrative fields cited a mention ID as a source ID. Its
first response and partial repair attempt remain in the interrupted reports-02.
Local logs show large CPU-resident model/context buffers on this 8 GB GPU laptop.
This is a measured latency and validation observation, not a conclusion that the
model cannot summarize or that a smaller model is more accurate.

For the full prototype run, test the already installed
`qwen2.5-coder:7b-instruct` model (digest
`dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364`). Its smaller
weights/context can fit this GPU more readily. It is an instruction model tuned
for code; suitability for these reports must be established by the actual output
validation and semantic review. It is not a trained project component or a
production provider decision. No model is downloaded.

Prompt v2 clarifies expressed agreement versus evidential support and says
"not checked here" rather than implying universal unverifiability. Contextual
schema enums now constrain source/mention IDs, exact record ID and complete
target from the supplied data. The original strict output validator remains the
acceptance check; generated narrative reasoning still needs independent review.

All runs use the SAME saved evidence-01 records. No factual input, missing date,
held result or evaluation expectation is changed to improve report outcomes.
The smaller-model run is a separate candidate trial, not a controlled accuracy
comparison with the incomplete larger-model trial.
